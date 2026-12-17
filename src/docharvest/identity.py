"""Canonical URL and domain identity primitives (stdlib-only leaf module).

Zero imports from ``docharvest.*`` so any layer (providers, storage, search,
API facade, CLI/TUI/GUI/MCP) can share one definition without import cycles.
"""

from __future__ import annotations

import re
from urllib.parse import urldefrag, urlparse, urlunparse

__all__ = [
    "canonical_domain",
    "content_probe_url",
    "is_md_url",
    "normalize_url",
    "same_domain",
    "strip_www_prefix",
]


def normalize_url(url: str) -> str:
    """Canonical dedup key for page URLs.

    Strips the fragment, collapses consecutive path slashes, removes the
    trailing slash and any ``.md`` suffix. The query string is kept as the
    5th ``urlunparse`` element so distinct pages like ``/docs/api?page=2``
    preserve ``?page=2`` and never collapse into one.
    """
    url, _ = urldefrag(url)
    p = urlparse(url)
    path = re.sub(r"/+", "/", p.path)
    path = path.rstrip("/") or "/"
    if path.endswith(".md"):
        path = path[:-3] or "/"
    return urlunparse((p.scheme, p.netloc, path, "", p.query, ""))


def strip_www_prefix(host: str) -> str:
    """Remove a single leading ``www.`` from *host* (idempotent, prefix-only)."""
    return (host or "").removeprefix("www.")


def canonical_domain(raw: str) -> str:
    """Normalize any domain input or URL into a canonical domain string.

    Strips scheme, path, query, leading ``www.`` prefix, and trailing slashes,
    lowercases the hostname, normalizes default ports (``:80``, ``:443``), and
    preserves custom ports.
    """
    text = str(raw or "").strip()
    if not text:
        return ""
    if "://" in text:
        p = urlparse(text)
        netloc = p.netloc or p.path.split("/")[0]
    else:
        netloc = text.split("/")[0]
    netloc = strip_www_prefix(netloc.lower())
    if netloc.endswith(":80"):
        netloc = netloc[:-3]
    elif netloc.endswith(":443"):
        netloc = netloc[:-4]
    return netloc


def content_probe_url(url: str) -> str:
    """Path-only form of *url* for ``<url>.md`` content probes.

    Query strings are part of page identity but not of the content export
    path, so probes never carry them.
    """
    p = urlparse(normalize_url(url))
    return urlunparse((p.scheme, p.netloc, p.path, "", "", ""))


def is_md_url(url: str) -> bool:
    """Return ``True`` if the URL path ends in ``.md`` (case-insensitive)."""
    return urlparse(url).path.lower().endswith(".md")


def same_domain(url: str, base_url: str) -> bool:
    """Return ``True`` if *url* has the exact same ``netloc`` as *base_url*."""
    return urlparse(url).netloc == urlparse(base_url).netloc
