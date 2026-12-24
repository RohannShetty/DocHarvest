"""Conditional refresh for verified stored pages.

Facade-managed captures default to safe conditional refresh; page fetches carry validators from
the previous capture (``If-None-Match`` / ``If-Modified-Since``). A ``304 Not
Modified`` is resolved against the domain's stored page tree, so the provider
pipeline emits the same Markdown without a body transfer.

The cache is a *hint*, never a source of truth: validators are only sent for a
URL that also has a stored page to fall back on, and the server remains the
authority on whether a page changed.

Cache layout (reversible by deleting the directory)::

    <library>/cache/<domain>/revalidate.json
    {"<url>": {"etag", "last_modified", "content_hash"}}

Only validators live here. The body of a revalidated page is read from
``docs/<domain>/pages/`` (frontmatter carries ``source_url``), so the cache
cannot duplicate page bytes or drift from the stored corpus.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import threading
import time
from pathlib import Path
from typing import Any, Iterable

import requests

from .identity import canonical_domain
from .io_utils import atomic_write_text, frontmatter_value, parse_frontmatter
from .paths import library_root
from .storage.manager import domain_to_path_name

CACHE_DIR_NAME = "cache"
CACHE_FILE_NAME = "revalidate.json"
ENV_CHANGED_ONLY = "DOCHARVEST_CHANGED_ONLY"


def changed_only_enabled() -> bool:
    return (os.environ.get(ENV_CHANGED_ONLY) or "").strip() == "1"


def _cache_dir(domain: str, base_dir=None) -> Path:
    return (
        (Path(base_dir) if base_dir is not None else library_root(create=True))
        / CACHE_DIR_NAME
        / domain_to_path_name(canonical_domain(domain))
    )


def cache_path(domain: str, base_dir=None) -> Path:
    return _cache_dir(domain, base_dir) / CACHE_FILE_NAME


def load_cache(domain: str, base_dir=None) -> dict[str, dict[str, Any]]:
    """Load the per-domain validator cache; any problem degrades to empty."""
    path = cache_path(domain, base_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {url: entry for url, entry in data.items() if isinstance(entry, dict)}


def save_cache(domain: str, entries: dict[str, dict[str, Any]], base_dir=None) -> None:
    """Persist the validator cache atomically; failure is non-fatal."""
    try:
        payload = json.dumps(entries, ensure_ascii=False)
        atomic_write_text(cache_path(domain, base_dir), payload)
    except Exception:  # noqa: BLE001 - cache is best-effort
        pass


def delete_cache(domain: str) -> None:
    """Remove a domain's validator cache (called on library delete)."""
    shutil.rmtree(_cache_dir(domain), ignore_errors=True)


def rename_cache(old_domain: str, new_domain: str) -> None:
    """Move the cache directory when a domain is renamed (best-effort)."""
    old_dir = _cache_dir(old_domain)
    new_dir = _cache_dir(new_domain)
    if not old_dir.is_dir():
        return
    try:
        new_dir.parent.mkdir(parents=True, exist_ok=True)
        if new_dir.exists():
            shutil.rmtree(new_dir, ignore_errors=True)
        os.replace(old_dir, new_dir)
    except OSError:
        pass


def _stored_pages_dir(domain: str, base_dir=None) -> Path:
    return (
        (Path(base_dir) if base_dir is not None else library_root(create=True))
        / "docs"
        / domain_to_path_name(canonical_domain(domain))
        / "pages"
    )


def _build_page_index(domain: str, base_dir=None) -> dict[str, str]:
    """Map each stored page's ``source_url`` to its pages/-relative path.

    Built once per capture so a 304 can resolve its body without touching the
    network. Malformed/missing frontmatter simply omits that page.
    """
    pages_dir = _stored_pages_dir(domain, base_dir)
    if not pages_dir.is_dir():
        return {}
    index: dict[str, str] = {}
    for page_file in pages_dir.rglob("*.md"):
        if not page_file.is_file():
            continue
        try:
            head = page_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        frontmatter, _ = parse_frontmatter(head)
        url = frontmatter_value(frontmatter, "source_url")
        if not url:
            continue
        rel = page_file.relative_to(pages_dir).as_posix()
        index.setdefault(url, rel)
    return index


def _load_stored_markdown(pages_dir: Path, relpath: str) -> str | None:
    target = (pages_dir / relpath).resolve()
    try:
        target.relative_to(pages_dir.resolve())
    except ValueError:
        return None
    try:
        raw = target.read_bytes().decode("utf-8")
    except (OSError, UnicodeError):
        return None
    _, body = parse_frontmatter(raw)
    # write_page_tree stores ``frontmatter + "\n" + content.rstrip() + "\n"``;
    # strip exactly the framing newlines so the body round-trips byte-for-byte.
    return body.removeprefix("\n").removesuffix("\n")


def _synthetic_200(url: str, body: str) -> requests.Response:
    response = requests.Response()
    response.status_code = 200
    response.url = url
    response.encoding = "utf-8"
    response.headers["Content-Type"] = "text/markdown; charset=utf-8"
    response._content = body.encode("utf-8")
    return response


class ConditionalSession:
    """A ``requests.Session`` proxy that revalidates known page URLs.

    Only URLs in *record_urls* are stored; other traffic (sitemaps, probes)
    passes through untouched. A 304 is turned into a synthetic 200 carrying
    the stored page Markdown (resolved through *domain*'s ``pages/`` tree),
    and :meth:`revalidated_markdown` exposes that body so the engine can skip
    provider extraction entirely.
    """

    def __init__(
        self,
        session,
        entries: dict[str, dict[str, Any]],
        record_urls: Iterable[str],
        domain: str = "",
        base_dir=None,
    ):
        self._session = session
        self.cache = entries
        self._record = set(record_urls)
        self.domain = canonical_domain(domain) if domain else ""
        self._pages_dir = _stored_pages_dir(self.domain, base_dir) if self.domain else Path()
        self._page_index = _build_page_index(self.domain, base_dir) if self.domain else {}
        self._revalidated: dict[str, str] = {}
        # One response per URL per capture: a pre-warm GET and the provider's
        # later GET must not hit the network twice.
        self._responses: dict[str, requests.Response] = {}
        self._lock = threading.Lock()
        self.revalidated = 0  # 304s served from the stored page tree
        self.fetched = 0      # 200s recorded

    def get(self, url: str, **kwargs):
        with self._lock:
            cached = self._responses.pop(url, None)
        if cached is not None:
            return cached

        # Validators may only be sent when a stored page can answer the 304.
        relpath = self._page_index.get(url)
        with self._lock:
            entry = self.cache.get(url) if relpath is not None else None
        # The cache and exact persisted Markdown must agree before validators
        # can be sent. Old raw-HTML hash caches and corrupted/edited pages
        # automatically fall back to a fresh fetch.
        stored = _load_stored_markdown(self._pages_dir, relpath) if entry and relpath else None
        if stored is None or hashlib.sha256(stored.encode("utf-8")).hexdigest() != entry.get("content_hash"):
            entry = None
        headers = dict(kwargs.pop("headers", {}) or {})
        if entry:
            if entry.get("etag"):
                headers["If-None-Match"] = entry["etag"]
            if entry.get("last_modified"):
                headers["If-Modified-Since"] = entry["last_modified"]
        response = self._session.get(url, headers=headers, **kwargs)

        if response.status_code == 304 and entry and relpath is not None:
            markdown = stored
            if markdown is not None:
                synthetic = _synthetic_200(url, markdown)
                with self._lock:
                    self.revalidated += 1
                    self._revalidated[url] = markdown
                    if url in self._record:
                        self._responses[url] = synthetic
                return synthetic

        if response.status_code == 304:
            # Unexpected 304: make an explicit unconditional attempt rather
            # than fabricate content. A second 304 is reported as a failure.
            headers = {k: v for k, v in headers.items() if k.lower() not in ("if-none-match", "if-modified-since")}
            response = self._session.get(url, headers=headers, **kwargs)

        if response.status_code == 200 and url in self._record and getattr(response, "url", url) in (None, "", url):
            body = response.text
            validator = {
                "etag": response.headers.get("ETag"),
                "last_modified": response.headers.get("Last-Modified"),
                "content_hash": hashlib.sha256(body.encode("utf-8")).hexdigest(),
            }
            with self._lock:
                self.cache[url] = validator
                self.fetched += 1
                # A changed body invalidates any earlier 304 mapping for this URL.
                self._revalidated.pop(url, None)
                self._responses[url] = response
        elif url in self._record:
            with self._lock:
                self._responses[url] = response

        return response

    def revalidated_markdown(self, url: str) -> str | None:
        """Markdown served from the stored page tree for a 304, if any."""
        with self._lock:
            md = self._revalidated.get(url)
            if md is not None:
                self._responses.pop(url, None)
            return md

    def __getattr__(self, name):
        return getattr(self._session, name)
