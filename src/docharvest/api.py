"""Capture facade — the ONLY entry point for CLI, TUI, and MCP (plan §2).

``capture(url, options) -> CaptureResult`` orchestrates the whole capture
lifecycle around the engine:

1. Validate options.
2. Take the per-domain lockfile.
3. **Snapshot BEFORE download starts** (single snapshot point).
4. Call ``engine.stream_download`` with the v7 signature
   ``(url, path_scope=…, exclude_paths=…, timeout=…, max_pages=…)``.
5. Normalise whatever the engine returns into :class:`CapturedPage` records.
6. Filter by detected site versions when requested.
7. Write the output contract (page tree + book + ``llms.txt`` +
   ``llms-full.txt``) to the project-local folder and/or the Library.
8. Refresh library metadata and the search index.

Detection happens ONCE inside this call tree and is reported in the result —
the facade never runs a second detection pass.

Progress is reported as :class:`ProgressEvent` dataclasses with kinds
``discovered | downloaded | failed | written``.

For testing, the engine and storage seams are module-level loaders that can
be monkeypatched:

- ``docharvest.api._load_stream_download``
- ``docharvest.api._default_storage``
"""

from __future__ import annotations

import re
import json
import inspect
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal
from urllib.parse import urlparse

from .identity import canonical_domain, normalize_url
from .io_utils import atomic_write_text, parse_frontmatter, frontmatter_value
from .output_contract import (
    CapturedPage,
    PublishOutcome,
    derive_site_title,
    content_hash,
    publish,
    utc_now_iso,
)
from .security import screen_pages
from .storage.manager import LockHeldError, StorageManager, domain_to_path_name, parse_semver
from .storage.versioning import VersionManager
from .utils.config import CAPTURE_DEFAULTS

__all__ = [
    "CaptureError",
    "CaptureOptions",
    "CaptureResult",
    "BatchItemResult",
    "CaptureBatchResult",
    "ProgressEvent",
    "LATEST_ONLY",
    "capture",
    "capture_many",
]


class CaptureError(RuntimeError):
    """Raised when a capture cannot start (bad options, lock held, …)."""


#: Sentinel for ``site_versions`` meaning "only the newest detected version".
LATEST_ONLY = "@latest"


# ── Contract types ──────────────────────────────────────────────────────


@dataclass(frozen=True)
class CaptureOptions:
    """Everything a capture needs besides the URL."""

    # Numeric/behavioural defaults come from the single shared schema in
    # utils/config.CAPTURE_DEFAULTS (also consumed by config.py and the GUI
    # bridge), so every surface walks in lockstep.
    workers: int = CAPTURE_DEFAULTS["workers"]        # parallel fetches
    max_pages: int | None = None          # None = unlimited (0 is INVALID)
    path_scope: tuple[str, ...] = ()      # URL path prefixes to include
    exclude_paths: tuple[str, ...] = ()   # path patterns to skip inside scope
    site_versions: tuple[str, ...] | None = None  # None=all; subset filters
    output_mode: Literal["both", "library", "local"] = CAPTURE_DEFAULTS["output_mode"]  # type: ignore[assignment]
    local_dir: Path | None = None         # default ./<domain>-docs/
    snapshot: bool = True                 # snapshot previous before overwrite
    timeout: float = CAPTURE_DEFAULTS["timeout"]
    cancel_check: Callable[[], bool] | None = None
    render: bool = False                  # render client-side JS with headless browser
    min_content_chars: int = CAPTURE_DEFAULTS["min_content_chars"]
    full_refresh: bool = False            # skip conditional revalidation


@dataclass(frozen=True)
class ProgressEvent:
    """One progress update from inside a running capture."""

    kind: str                       # discovered | downloaded | failed | written
    url: str | None = None
    title: str | None = None
    count: int | None = None
    size_kb: float | None = None
    message: str | None = None


@dataclass(frozen=True)
class CaptureResult:
    """Outcome of one capture run."""

    source_url: str
    provider: str                  # gitbook|mintlify|docusaurus|readthedocs|mkdocs|generic
    site_versions_found: tuple[str, ...]
    pages_captured: int
    skipped: int                   # filtered/excluded/duplicate count
    warnings: tuple[str, ...]      # non-fatal issues surfaced to user/diagnostics
    library_path: Path | None
    local_path: Path | None
    book_file: Path | None
    manifest_file: Path | None     # llms.txt
    version_id: str | None         # snapshot id created, if snapshotting
    discovered: int | None = None
    pages_failed: int = 0
    failed_urls: tuple[tuple[str, str], ...] = ()
    pages_revalidated: int = 0
    pages_retained: int = 0
    removed_urls: tuple[str, ...] = ()
    partial: bool = False
    report_path: Path | None = None
    partial_path: Path | None = None


@dataclass(frozen=True)
class BatchItemResult:
    """Outcome of one URL inside :func:`capture_many`."""

    url: str
    ok: bool
    result: CaptureResult | None = None   # may contain a diagnostic zero-page result
    error: str | None = None              # populated when ok=False


@dataclass(frozen=True)
class CaptureBatchResult:
    """Aggregate outcome of a sequential multi-URL capture."""

    items: tuple[BatchItemResult, ...]
    succeeded: int
    failed: int
    cancelled: bool
    partial: int = 0


# ── Seams (monkeypatch targets for tests) ───────────────────────────────


def _load_stream_download():
    """Resolve the engine entry point lazily so tests can inject a fake."""
    from .engine import stream_download

    return stream_download


def _default_storage() -> StorageManager:
    """Resolve the library storage manager (monkeypatch target)."""
    return StorageManager()


def _configured_min_content_chars() -> int:
    """Return the configured minimum Markdown length, or the built-in default."""
    from .utils.config import DEFAULTS, load_full_config

    raw = load_full_config().values.get("min_content_chars", DEFAULTS["min_content_chars"])
    try:
        if isinstance(raw, bool):
            raise ValueError("boolean is not a character count")
        value = int(raw)
        if value < 0:
            raise ValueError("character count cannot be negative")
        return value
    except (TypeError, ValueError):
        return int(CAPTURE_DEFAULTS["min_content_chars"])


# ── Validation ──────────────────────────────────────────────────────────


def _validate_url(url: str) -> str:
    if not isinstance(url, str) or not url.strip():
        raise CaptureError("A source URL is required.")
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise CaptureError(
            f"Not a documentation URL: {url!r}. Expected http(s)://…"
        )
    return url.strip()


def _validate_options(options: CaptureOptions) -> None:
    if options.max_pages is not None:
        if not isinstance(options.max_pages, int) or options.max_pages <= 0:
            raise CaptureError(
                "max_pages must be a positive integer or None "
                f"(got {options.max_pages!r}; 0 is invalid — use None for unlimited)."
            )
    if not isinstance(options.workers, int) or options.workers < 1:
        raise CaptureError(f"workers must be >= 1 (got {options.workers!r}).")
    if options.timeout <= 0:
        raise CaptureError(f"timeout must be > 0 (got {options.timeout!r}).")
    if options.output_mode not in ("both", "library", "local"):
        raise CaptureError(
            f"output_mode must be 'both', 'library' or 'local' "
            f"(got {options.output_mode!r})."
        )


# ── Site-version helpers ────────────────────────────────────────────────

_VERSION_SEG_RE = re.compile(r"^v\d+(?:\.\d+)*$", re.IGNORECASE)
_LOCALE_SEG_RE = re.compile(r"^[a-z]{2}(?:-[a-z]{2})?$", re.IGNORECASE)


def _version_prefix_of(url: str) -> str:
    """Return the site-version prefix a URL belongs to ('' when none).

    Recognised shapes: ``/v1/``, ``/v2.3/`` and two-segment locale releases
    like ``/en/latest/`` or ``/de/stable/``.
    """
    segments = [s for s in urlparse(url).path.split("/") if s]
    for i, seg in enumerate(segments[:4]):
        if _VERSION_SEG_RE.match(seg):
            return seg.lower()
        if (
            _LOCALE_SEG_RE.match(seg)
            and i + 1 < len(segments)
            and segments[i + 1].lower() in ("latest", "stable")
        ):
            return f"{seg.lower()}/{segments[i + 1].lower()}"
    return ""


def detect_site_versions(urls) -> tuple[str, ...]:
    """Detect which site versions exist across *urls* (sorted)."""
    found = {_version_prefix_of(u) for u in urls}
    found.discard("")
    return tuple(sorted(found))


def _natural_version_key(version: str):
    nums = re.findall(r"\d+", version)
    return tuple(int(n) for n in nums) or (0,)


def _apply_site_version_filter(
    pages: list[CapturedPage],
    selected: tuple[str, ...] | None,
    warnings: list[str],
) -> list[CapturedPage]:
    """Filter pages down to the selected site versions.

    An empty result after filtering stays empty — never an unfiltered
    fallback (a warning explains why instead).
    """
    if selected is None:
        return pages

    wanted = {v.lower().strip("/") for v in selected}
    if LATEST_ONLY in wanted:
        found = sorted(
            {p.site_version for p in pages if p.site_version},
            key=_natural_version_key,
        )
        if not found:
            warnings.append(
                "--latest-only was set but no site versions were detected; "
                "nothing matches."
            )
            return []
        wanted = {found[-1]}

    tagged_any = any(p.site_version for p in pages)
    if not tagged_any:
        warnings.append(
            "Site versions were requested but the site exposes none; "
            "nothing matches."
        )
        return []

    kept = [p for p in pages if p.site_version.lower() in wanted]
    if not kept:
        warnings.append(
            f"None of the requested site versions ({', '.join(sorted(wanted))}) "
            f"matched what was captured "
            f"(found: {', '.join(sorted({p.site_version for p in pages if p.site_version})) or 'none'})."
        )
    return kept


# ── Engine-result normalisation ─────────────────────────────────────────


def _coerce_page(item, fallback_url: str) -> CapturedPage | None:
    """Coerce one engine page record (dict or object) into a CapturedPage."""
    if isinstance(item, CapturedPage):
        return item
    if isinstance(item, dict):
        content = item.get("content") or ""
        url = item.get("url") or fallback_url
        title = item.get("title") or ""
        version = item.get("site_version") or ""
    else:
        content = getattr(item, "content", "") or ""
        url = getattr(item, "url", None) or fallback_url
        title = getattr(item, "title", "") or ""
        version = getattr(item, "site_version", "") or ""
    if not content.strip():
        return None
    if not title:
        m = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        title = m.group(1).strip() if m else url.rstrip("/").split("/")[-1] or "Home"
    return CapturedPage(url=url, title=title, content=content,
                        site_version=str(version))


def _parse_pages_from_text(text: str, fallback_url: str) -> list[dict]:
    """Parse combined markdown text that may contain one or multiple pages.

    Pages created by engine.stream_download follow the pattern:
    Source: <url>

    # Title
    <content>

    ---

    Source: <url>
    ...
    """
    if not text or not text.strip():
        return []

    # Normalize line endings to LF
    normalized = text.replace("\r\n", "\n").replace("\r", "\n")

    # Split by page delimiter with Source: header
    parts = re.split(r"(?:^|\n\n)---\n\n(?=Source:\s*https?://)", normalized.strip())
    if not parts or (len(parts) == 1 and not parts[0].startswith("Source:")):
        return [{"url": fallback_url, "title": "", "content": normalized}]

    parsed_items: list[dict] = []
    source_pattern = re.compile(r"^Source:\s*(https?://[^\s\n]+)\s*\n\n?", re.MULTILINE)
    for part in parts:
        part = part.strip()
        if not part:
            continue
        m = source_pattern.match(part)
        if m:
            page_url = m.group(1).strip()
            content = part[m.end():].strip()
        else:
            page_url = fallback_url
            content = part

        title = ""
        title_m = re.search(r"^#\s+(.+)$", content, re.MULTILINE)
        if title_m:
            title = title_m.group(1).strip()

        parsed_items.append({"url": page_url, "title": title, "content": content})

    return parsed_items or [{"url": fallback_url, "title": "", "content": normalized}]


def normalize_engine_result(raw, source_url: str):
    """Normalise the engine's return value into ``(pages, provider, discovered, failed)``.

    Accepted shapes (Lane A's final return type may be any of these):

    - ``str`` — combined markdown blob → parsed into individual pages via Source headers.
    - ``list`` of dicts/objects with ``url``/``content`` keys.
    - ``dict`` mapping ``url → markdown``.
    - ``dict`` with a ``"pages"`` key plus optional ``provider`` /
      ``discovered`` / ``failed`` metadata.
    """
    provider = None
    discovered = None
    failed = None
    items = raw

    if isinstance(raw, str):
        items = _parse_pages_from_text(raw, source_url)
    elif isinstance(raw, dict):
        if "pages" in raw:
            items = raw.get("pages") or []
            provider = raw.get("provider")
            discovered = raw.get("discovered")
            failed = raw.get("failed")
        else:
            items = [
                {"url": u, "title": "", "content": c} for u, c in raw.items()
            ]

    pages: list[CapturedPage] = []
    seen_urls: set[str] = set()
    for item in items or []:
        page = _coerce_page(item, source_url)
        if page is None:
            continue
        if page.url in seen_urls:
            continue
        seen_urls.add(page.url)
        pages.append(page)

    # Tag each page with its site-version prefix when the engine didn't.
    # CapturedPage is frozen, so rebuild the ones that need a tag.
    pages = [
        p if p.site_version else
        CapturedPage(p.url, p.title, p.content, _version_prefix_of(p.url))
        for p in pages
    ]

    return pages, provider, discovered, failed


def _verified_tree(root: Path) -> dict[str, CapturedPage]:
    """Read prior exact page bodies only when their provenance hash verifies."""
    pages: dict[str, CapturedPage] = {}
    if not root.is_dir():
        return pages
    for file in sorted(root.rglob("*.md")):
        try:
            if not file.is_file() or file.is_symlink():
                continue
            file.resolve().relative_to(root.resolve())
            fm, body = parse_frontmatter(file.read_bytes().decode("utf-8"))
            body = body.removeprefix("\n").removesuffix("\n")
            url = frontmatter_value(fm, "source_url")
            expected = frontmatter_value(fm, "content_hash")
            if not url or not expected or content_hash(body) != expected:
                continue
            pages[normalize_url(url)] = CapturedPage(
                url, frontmatter_value(fm, "title"), body,
                frontmatter_value(fm, "site_version"),
                captured_at=frontmatter_value(fm, "crawl_date"),
            )
        except (OSError, ValueError, UnicodeError):
            continue
    return pages


# ── The facade ──────────────────────────────────────────────────────────


def capture(
    url: str,
    options: CaptureOptions,
    *,
    progress: Callable[[ProgressEvent], None] | None = None,
) -> CaptureResult:
    """Capture a documentation site and write the full output contract."""
    url = _validate_url(url)
    _validate_options(options)
    emit = progress or (lambda event: None)

    # Canonical domain: strips scheme/path/www/trailing slash, lowercases, and
    # normalizes default ports — the exact form storage and search use.
    domain = canonical_domain(url) or "unknown"
    # Domain as it may safely appear in a file or directory name: identical for
    # ordinary hostnames, rewritten only for names Windows cannot store
    # (e.g. a bare "host:port" dev server).
    path_name = domain_to_path_name(domain)

    warnings: list[str] = []
    storage = _default_storage()
    versioning = VersionManager(storage)

    # ── Per-domain lockfile ─────────────────────────────────────────
    lock = storage.domain_lock(domain)
    try:
        lock.acquire()
    except LockHeldError as exc:
        raise CaptureError(str(exc)) from exc

    try:
        # Resolve output routing up front so local-only captures never snapshot
        # or mutate the library.
        effective_output_mode = options.output_mode
        local_dir = options.local_dir
        if local_dir is None:
            cwd = Path.cwd()
            cwd_str = str(cwd).lower()
            is_system_dir = (
                "system32" in cwd_str
                or "syswow64" in cwd_str
                or cwd_str.startswith("c:\\windows")
            )
            if is_system_dir and effective_output_mode in ("both", "local"):
                if effective_output_mode == "both":
                    effective_output_mode = "library"
                    warnings.append(
                        f"Current working directory ({cwd}) is a system directory; local dump skipped, saved to Library."
                    )
                else:
                    local_dir = Path.home() / "Downloads" / f"{path_name}-docs"
                    warnings.append(
                        f"Current working directory ({cwd}) is a system directory; local dump redirected to {local_dir}."
                    )
            elif not is_system_dir:
                local_dir = cwd / f"{path_name}-docs"

        prior_library = (_verified_tree(storage.pages_dir(domain))
                         if effective_output_mode in ("library", "both") else {})
        prior_local = (_verified_tree(Path(local_dir) / "pages")
                       if effective_output_mode in ("local", "both") and local_dir is not None else {})

        # ── Single snapshot point BEFORE download starts ────────────
        version_id: str | None = None
        if (
            options.snapshot
            and effective_output_mode in ("both", "library")
            and storage.domain_exists(domain)
        ):
            try:
                version_id = versioning.snapshot(domain)
            except Exception as exc:  # noqa: BLE001 — snapshot is best-effort
                warnings.append(f"Snapshot of previous capture failed: {exc}")

        # ── Download via the engine ─────────────────────────────────
        engine_counts: dict = {"discovered": None, "failed": 0, "error": None, "failed_urls": []}

        def on_engine_event(data: dict) -> None:
            phase = data.get("phase")
            if phase == "discovery" and data.get("status") == "done":
                engine_counts["discovered"] = data.get("discovered", 0)
                emit(ProgressEvent(kind="discovered",
                                   count=data.get("discovered", 0)))
            elif phase == "downloaded":
                emit(ProgressEvent(kind="downloaded",
                                   url=data.get("url"),
                                   title=data.get("title"),
                                   size_kb=data.get("size_kb")))
            elif phase == "error":
                engine_counts["failed"] += 1
                if data.get("url"):
                    engine_counts["failed_urls"].append((str(data["url"]), str(data.get("error") or "Download failed")))
                emit(ProgressEvent(kind="failed",
                                   url=data.get("url"),
                                   message=data.get("error")))
            elif phase == "warning":
                warnings.append(str(data.get("message") or "Capture warning"))
            elif phase == "done" and data.get("error"):
                engine_counts["error"] = data.get("error")

        if options.cancel_check and options.cancel_check():
            raise CaptureError("Capture aborted by user")

        # Resolve the minimum-content threshold once and hand it to BOTH the
        # engine (thin-page rejection) and the facade's own post-filter, so the
        # engine no longer hardcodes "< 60".
        min_content_chars = options.min_content_chars
        if min_content_chars == CAPTURE_DEFAULTS["min_content_chars"]:
            min_content_chars = _configured_min_content_chars()

        stream_download = _load_stream_download()
        kwargs = dict(
            path_scope=list(options.path_scope), exclude_paths=list(options.exclude_paths),
            timeout=options.timeout, max_pages=options.max_pages, workers=options.workers,
            progress_callback=on_engine_event, cancel_check=options.cancel_check,
            render=options.render, min_content_chars=min_content_chars,
            incremental=(effective_output_mode in ("both", "library") and not options.full_refresh),
            collect_validators=effective_output_mode in ("both", "library"),
            previous_pages=tuple(page.url for page in {**prior_local, **prior_library}.values()),
            library_base=storage.base,
        )
        # Old extension/fake engines with explicit signatures still receive
        # their supported parameters, without catching internal TypeErrors and
        # accidentally running a crawl a second time.
        try:
            params = inspect.signature(stream_download).parameters
            if not any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
                kwargs = {key: value for key, value in kwargs.items() if key in params}
        except (ValueError, TypeError):
            pass
        try:
            raw = stream_download(url, **kwargs)
        except TypeError as exc:
            raise CaptureError(f"Engine rejected the v7 stream_download signature or call: {exc}") from exc
        if options.cancel_check and options.cancel_check():
            raise CaptureError("Capture aborted by user")

        pages, provider_name, discovered_hint, failed_hint = \
            normalize_engine_result(raw, url)
        normalized_page_count = len(pages)
        result_meta = raw if isinstance(raw, dict) else {}
        pages_failed = int(failed_hint if failed_hint is not None else engine_counts["failed"])
        failure_rows = result_meta.get("failed_urls", engine_counts["failed_urls"])
        failed_urls = tuple((str(row[0]), str(row[1])) for row in failure_rows if isinstance(row, (list, tuple)) and len(row) == 2)
        removed_urls = tuple(str(u) for u in result_meta.get("removed_urls", ()))
        revalidated = int(result_meta.get("revalidated", 0))
        limited = bool(result_meta.get("limited", False))
        partial = bool(pages_failed or limited)
        if pages_failed:
            warnings.append(f"{pages_failed} page(s) failed; successful pages are retained separately from failures.")
        if limited:
            warnings.append("Capture stopped at the configured page limit; this is not a complete site capture.")
        discovered = discovered_hint if discovered_hint is not None else engine_counts["discovered"]

        short_count = 0
        if min_content_chars:
            short_count = sum(
                1 for p in pages if len(p.content.strip()) < min_content_chars
            )
            if short_count:
                partial = True
                pages = [
                    p for p in pages if len(p.content.strip()) >= min_content_chars
                ]
                warnings.append(
                    f"Skipped {short_count} page(s) below the configured minimum "
                    f"content length of {min_content_chars} characters."
                )

        if not provider_name:
            try:
                import requests
                from .providers import detect_provider
                from .utils.crawl_policy import guarded_session
                with requests.Session() as transport:
                    sess = guarded_session(url, transport)
                    sess.check(url)
                    p = detect_provider(url, sess)
                    provider_name = getattr(p, "name", "")
            except Exception:
                pass

        provider = (provider_name or "generic").lower()
        site_versions_found = detect_site_versions([p.url for p in pages])
        before_filter = len(pages)
        pages = _apply_site_version_filter(pages, options.site_versions, warnings)
        skipped = short_count + max(0, before_filter - len(pages))

        if not pages:
            # The capture already has a definitive reason when all normalized
            # pages fell below the configured threshold. Avoid a second network
            # probe, which cannot change that outcome and can turn a local
            # capture into an unnecessary timeout.
            if short_count:
                pass
            else:
                engine_error = (
                    raw.get("error") if isinstance(raw, dict) else None
                ) or engine_counts["error"]
                if engine_error:
                    err_lower = str(engine_error).lower()
                    if any(k in err_lower for k in ("anti-bot", "challenge", "blocked")):
                        warnings.append(
                            "Anti-bot or challenge interstitial detected (e.g. Cloudflare/DataDome). "
                            "The target site blocked static HTTP requests."
                        )
                    elif "spa" in err_lower or "client-rendered" in err_lower:
                        if options.render:
                            warnings.append(
                                "No content was captured for this source despite headless rendering (--render) being enabled. "
                                "The target page did not render content within the timeout, or Playwright/Chromium failed to launch."
                            )
                        else:
                            warnings.append(
                                "No content was captured for this source. This documentation site appears to be "
                                "client-rendered JavaScript (SPA) — try --render to execute JavaScript with a headless browser."
                            )
                    elif engine_error == "No content downloaded":
                        warnings.append("No content was captured for this source.")
                    else:
                        warnings.append(str(engine_error))
                elif discovered == 0:
                    # An explicit empty discovery is already an engine result.
                    # A separate request can see a different response and
                    # misclassify the completed capture as blocked.
                    warnings.append("No content was captured for this source.")
                else:
                    # Legacy engines may not report a discovery result.
                    is_spa = False
                    is_blocked = False
                    try:
                        import requests
                        from .providers.base import decode_response, looks_like_challenge_or_blocked, looks_like_spa_shell
                        from .utils.crawl_policy import guarded_session
                        with requests.Session() as transport:
                            probe_sess = guarded_session(url, transport)
                            probe_resp = probe_sess.get(url, timeout=10)
                        probe_html = decode_response(probe_resp)
                        if looks_like_challenge_or_blocked(probe_html, probe_resp.status_code):
                            is_blocked = True
                        elif looks_like_spa_shell(probe_html):
                            is_spa = True
                    except Exception:
                        pass

                    if is_blocked:
                        warnings.append(
                            "Anti-bot or challenge interstitial detected (e.g. Cloudflare/DataDome). "
                            "The target site blocked static HTTP requests."
                        )
                    elif is_spa:
                        if options.render:
                            warnings.append(
                                "No content was captured for this source despite headless rendering (--render) being enabled. "
                                "The target page did not render content within the timeout, or Playwright/Chromium failed to launch."
                            )
                        else:
                            warnings.append(
                                "No content was captured for this source. This documentation site appears to be "
                                "client-rendered JavaScript (SPA) — try --render to execute JavaScript with a headless browser."
                            )
                    else:
                        warnings.append("No content was captured for this source.")

            emit(ProgressEvent(kind="written", count=0,
                               message="nothing written"))
            return CaptureResult(
                source_url=url, provider=provider,
                site_versions_found=site_versions_found,
                pages_captured=0, skipped=skipped, warnings=tuple(warnings),
                library_path=None, local_path=None, book_file=None,
                manifest_file=None, version_id=version_id,
                discovered=discovered, pages_failed=pages_failed,
                failed_urls=failed_urls, pages_revalidated=revalidated,
                pages_retained=len(prior_library or prior_local),
                removed_urls=removed_urls, partial=True,
            )

        # Check for suspiciously thin captures
        avg_len = sum(len(p.content.strip()) for p in pages) / len(pages)
        if avg_len < 100:
            warnings.append(
                f"Captured content is suspiciously thin (average page size: {avg_len:.0f} chars). "
                "If this documentation site is client-rendered, try --render to execute JavaScript."
            )

        # ── Untrusted-content screening ─────────────────────────────
        # Flag-first: findings surface as warnings and in the manifest; the
        # content is only rewritten when credential redaction is opted in.
        screening = screen_pages(pages)
        pages = screening.pages
        warnings.extend(screening.warnings)

        # ── Output routing ──────────────────────────────────────────
        current_pages = pages
        current_norms = {normalize_url(page.url) for page in current_pages}
        removed_norms = {normalize_url(u) for u in removed_urls}
        # Never discard a previously verified page merely because inventory
        # discovery was incomplete or a scoped/partial refresh omitted it.
        # Only explicit HTTP 404/410 observations in the engine mark removal.
        # Local and library output retain their own prior material rather than
        # leaking one destination's unrelated saved pages into the other.
        def combine(prior):
            retained = [page for key, page in prior.items()
                        if key not in current_norms and key not in removed_norms]
            return [*current_pages, *retained], retained

        library_pages, library_retained = combine(prior_library)
        local_pages, local_retained = combine(prior_local)
        retained_urls = sorted({p.url for p in library_retained + local_retained})
        if retained_urls:
            warnings.append(f"Retained {len(retained_urls)} previously verified page(s) not refreshed in this capture.")
        if removed_urls:
            warnings.append(f"Observed HTTP 404/410 for {len(removed_urls)} previously captured page(s); prior snapshots remain available.")

        report = {
            "source_url": url,
            "status": "partial" if partial else "complete",
            "discovered": discovered,
            "captured": len(current_pages),
            "failed": pages_failed,
            "failed_urls": [{"url": u, "reason": reason} for u, reason in failed_urls],
            "retained_urls": retained_urls,
            "removed_urls": list(removed_urls),
            "revalidated": revalidated,
            "limited": limited,
        }
        library_dir = storage.domain_dir(domain)
        outcomes = []
        partial_path = None
        report_folders = []
        run_id = uuid.uuid4().hex
        for mode, target_pages, folder in (
            ("local", local_pages, local_dir),
            ("library", library_pages, library_dir),
        ):
            if effective_output_mode not in (mode, "both") or folder is None:
                continue
            folder = Path(folder)
            existing_book = folder / ("docs.md" if mode == "library" else "book.md")
            isolated = partial and existing_book.is_file()
            if isolated:
                # Do not replace an existing verified active capture, metadata,
                # search index or cache on a partial refresh. Preserve the new
                # successful pages and a self-contained partial report.
                folder = folder / "partials" / run_id
                partial_path = partial_path or folder
                warnings.append(f"Previous {mode} capture was preserved; partial artifacts saved to {folder}.")
            report_folders.append(folder)
            # Screen retained as well as fresh pages; preserve the actual
            # crawl_date of retained entries when rewriting the page tree.
            findings = screen_pages(target_pages)
            warnings.extend(w for w in findings.warnings if w not in warnings)
            outcomes.append((mode, isolated, publish(
                findings.pages, domain=domain, source_url=url, provider=provider,
                output_mode=mode, local_dir=Path(folder) if mode == "local" else None,
                library_dir=Path(folder) if mode == "library" else None,
                security_findings=findings.manifest_findings() or None,
                write_library_book=isolated,
                capture_report=report,
            )))
        outcome = PublishOutcome()
        for mode, isolated, item in outcomes:
            outcome.local_path = outcome.local_path or item.local_path
            # An isolated partial is not an active library publication.
            if not isolated:
                outcome.library_path = outcome.library_path or item.library_path
            outcome.book_file = outcome.book_file or item.book_file
            outcome.manifest_file = outcome.manifest_file or item.manifest_file
            outcome.full_manifest_file = outcome.full_manifest_file or item.full_manifest_file
            outcome.page_files.extend(item.page_files)
            outcome.bytes_written += item.bytes_written
            outcome.library_bytes_written += item.library_bytes_written
            if (mode == "library" and not isolated) or not outcome.book_text:
                outcome.book_text = item.book_text

        # ── Library metadata + search index (library mode only) ────
        book_text = outcome.book_text or (
            outcome.book_file.read_text(encoding="utf-8")
            if outcome.book_file and outcome.book_file.exists()
            else ""
        )
        lib_bytes = (
            outcome.library_bytes_written
            if outcome.library_bytes_written > 0
            else outcome.bytes_written
        )
        total_kb = round(lib_bytes / 1024, 1)
        site_title = derive_site_title(library_pages if outcome.library_path else local_pages, domain)
        if outcome.library_path is not None:
            published_library = False
            try:
                storage.save_doc(
                    domain=domain,
                    content=book_text,
                    url=url,
                    title=site_title,
                    pages=len(library_pages),
                    provider=provider,
                    new_pages=len(current_pages),
                    size_kb=total_kb,
                )
                published_library = True
            except Exception as exc:  # noqa: BLE001 — metadata is best-effort
                warnings.append(f"Library metadata update failed: {exc}")
                try:
                    latest_path = storage.latest_path(domain)
                    if not latest_path.exists():
                        atomic_write_text(latest_path, book_text)
                except Exception:  # noqa: BLE001
                    pass

            if published_library:
                # Commit only validators for pages actually materialized and
                # hash-verified in the new library. Stale failed or deleted
                # entries are invalidated so retry is never suppressed.
                try:
                    from .revalidate import load_cache, save_cache
                    entries = load_cache(domain, base_dir=storage.base)
                    actual = _verified_tree(storage.pages_dir(domain))
                    for failed_url, _ in failed_urls:
                        entries.pop(failed_url, None)
                    for removed_url in removed_urls:
                        entries.pop(removed_url, None)
                    for current in current_pages:
                        entries.pop(current.url, None)
                    for u, entry in result_meta.get("validator_updates", {}).items():
                        saved = actual.get(normalize_url(u))
                        if saved and normalize_url(u) in current_norms:
                            entries[u] = {**entry, "content_hash": content_hash(saved.content)}
                    save_cache(domain, entries, base_dir=storage.base)
                except Exception as exc:
                    warnings.append(f"Incremental refresh cache update failed: {exc}")

            try:
                from .search import SearchIndex

                # A missing page tree must not cost the whole index pass: fall
                # back to the book content rather than skipping indexing.
                try:
                    pages_dir = storage.pages_dir(domain)
                except Exception:  # noqa: BLE001 — book-only libraries are valid
                    pages_dir = None
                SearchIndex(base_dir=storage.base).index_domain(
                    domain, book_text, url, pages_dir=pages_dir
                )
            except Exception as exc:  # noqa: BLE001 — indexing is best-effort
                warnings.append(f"Search indexing failed: {exc}")

        report_path = None
        for folder in report_folders:
            if folder is not None:
                try:
                    saved_report = atomic_write_text(Path(folder) / "capture-report.json", json.dumps(report, indent=2) + "\n")
                    report_path = report_path or saved_report
                except Exception as exc:
                    warnings.append(f"Capture report write failed: {exc}")

        emit(ProgressEvent(kind="written", count=len(current_pages),
                           message=str(outcome.local_path or outcome.library_path)))

        if discovered is not None:
            unaccounted = max(0, int(discovered) - normalized_page_count
                              - pages_failed - len(removed_urls))
            skipped += unaccounted

        return CaptureResult(
            source_url=url,
            provider=provider,
            site_versions_found=site_versions_found,
            pages_captured=len(pages),
            skipped=skipped,
            warnings=tuple(warnings),
            library_path=outcome.library_path,
            local_path=outcome.local_path,
            book_file=outcome.book_file,
            manifest_file=outcome.manifest_file,
            version_id=version_id,
            discovered=discovered,
            pages_failed=pages_failed,
            failed_urls=failed_urls,
            pages_revalidated=revalidated,
            pages_retained=len(retained_urls),
            removed_urls=removed_urls,
            partial=partial,
            report_path=report_path,
            partial_path=partial_path,
        )
    finally:
        lock.release()


def capture_many(
    urls,
    options: CaptureOptions,
    *,
    progress=None,
) -> CaptureBatchResult:
    """Capture *urls* sequentially with the same options.

    Sequential by design: two crawls must never run against the library at
    once (the per-domain lock would refuse the second anyway). A failure on
    one URL is recorded and the batch continues; a cancellation stops the
    batch and marks it as cancelled.
    """
    items: list[BatchItemResult] = []
    cancelled = False

    for url in urls:
        if options.cancel_check and options.cancel_check():
            cancelled = True
            break
        try:
            result = capture(url, options, progress=progress)
        except (CaptureError, RuntimeError) as exc:
            # The facade raises CaptureError; a mid-crawl cancel surfaces as
            # RuntimeError("Capture aborted by user") from the engine.
            if "aborted by user" in str(exc) or (
                options.cancel_check and options.cancel_check()
            ):
                cancelled = True
                break
            if isinstance(exc, CaptureError):
                items.append(BatchItemResult(url=url, ok=False, error=str(exc)))
                continue
            raise
        if result.pages_captured:
            items.append(BatchItemResult(url=url, ok=True, result=result))
        else:
            items.append(BatchItemResult(url=url, ok=False, result=result,
                                         error="; ".join(result.warnings) or "No pages captured"))

    succeeded = sum(1 for item in items if item.ok)
    failed = sum(1 for item in items if not item.ok)
    return CaptureBatchResult(
        items=tuple(items),
        succeeded=succeeded,
        failed=failed,
        cancelled=cancelled,
        partial=sum(1 for item in items if item.ok and item.result and item.result.partial),
    )
