"""MCP server for docharvest — exposes tools for LLMs to download, search, and manage documentation.

Transport: stdio (for Claude Desktop, Cursor, Windsurf, etc.)

Tools (in registration order):
    download_docs        – Download a documentation site (via the capture facade)
    search_docs          – Full-text search across downloaded docs
    list_domains         – List all downloaded documentation domains
    find_docs            – Find documentation domains matching a query
    read_doc             – Read a page or topic excerpt with token bounding
    get_doc              – Get doc content (length + preview) for a domain
    diff_versions        – Diff two versions of a domain
    list_versions        – List all available versions
    export_docs          – Export in markdown / JSONL / RAG format
    get_changelog        – Auto-generate changelog from version diffs
    query_doc_graph      – Query the semantic concept graph of a domain
    get_related_concepts – Retrieve concepts related to a given concept

``download_docs`` delegates the entire capture lifecycle (provider detection,
snapshotting, page-tree + book + manifest writing, library storage) to
``docharvest.api.capture``. This module owns no download logic: it maps
tool parameters onto ``CaptureOptions`` and reports ``CaptureResult`` fields.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import re
import threading
from pathlib import Path
from typing import Any, Callable, Optional

from docharvest import __version__
from docharvest.identity import canonical_domain
from docharvest.io_utils import frontmatter_value, parse_frontmatter

try:
    from mcp.server.fastmcp import FastMCP
except (ImportError, ModuleNotFoundError):
    try:
        from mcp.server.mcpserver import MCPServer as FastMCP
    except (ImportError, ModuleNotFoundError):
        try:
            from mcp.server.fastmcp.server import FastMCP
        except (ImportError, ModuleNotFoundError):
            FastMCP = None  # type: ignore[assignment,misc]

# ── Capture facade (the ONLY entry into the engine) ──────────────────
#
# Imported lazily-tolerantly so this module stays importable if the facade
# is missing (broken install); download_docs then reports the problem
# instead of crashing the whole server at import time.

try:
    from docharvest.api import CaptureOptions, capture as _default_capture
except ImportError:  # pragma: no cover - api.py ships with the v7 shell
    CaptureOptions = None  # type: ignore[assignment,misc]
    _default_capture = None  # type: ignore[assignment]

# ── Shared singletons (lazy-initialized on first use) ────────────────
#
# Avoid touching the filesystem or SQLite at import time; tests may
# monkeypatch ``_storage``, ``_versioning``, or ``_search`` (including to
# ``None`` to simulate unavailable backends).

from docharvest.storage import domain_to_path_name  # noqa: E402

_UNSET: Any = object()
_init_lock = threading.Lock()
_storage: Any = _UNSET
_default_storage: Any = None
_versioning: Any = _UNSET
_search: Any = _UNSET


def _get_storage() -> Any:
    global _storage, _default_storage
    if _storage is not _UNSET:
        return _storage
    with _init_lock:
        if _storage is _UNSET:
            from docharvest.storage import StorageManager

            _default_storage = StorageManager()
            _storage = _default_storage
        return _storage


def _get_versioning() -> Any:
    global _versioning
    if _versioning is not _UNSET:
        return _versioning
    storage = _get_storage()
    if storage is None:
        return None
    with _init_lock:
        if _versioning is not _UNSET:
            return _versioning
        from docharvest.storage import VersionManager

        vm = VersionManager(storage)
        if storage is _default_storage:
            _versioning = vm
        return vm


def _get_search() -> Any:
    global _search
    if _search is not _UNSET:
        return _search
    with _init_lock:
        if _search is _UNSET:
            try:
                from docharvest.search import SearchIndex

                _search = SearchIndex()
            except Exception:
                _search = None
        return _search

# ── Logger ───────────────────────────────────────────────────────────

logger = logging.getLogger("docharvest.mcp")

# ── MCP server instance ─────────────────────────────────────────────

_INSTRUCTIONS = (
    "Download documentation sites (GitBook, Docusaurus, ReadTheDocs, "
    "Mintlify, or generic), search across downloaded docs, manage "
    "versions, and export in multiple formats."
)

# ``version`` is a keyword parameter on the mcp 2.x MCPServer and the second
# positional parameter on the FastMCP 1.x fallback. Sending it only when the
# resolved class accepts it keeps both generations working and stops the
# server advertising an empty ``serverInfo.version``.
_FASTMCP_PARAMS = (
    inspect.signature(FastMCP.__init__).parameters if FastMCP is not None else {}
)
_MCP_KWARGS: dict = {"instructions": _INSTRUCTIONS}
if "version" in _FASTMCP_PARAMS:
    _MCP_KWARGS["version"] = __version__

mcp = FastMCP("docharvest", **_MCP_KWARGS)


# ── Helpers ──────────────────────────────────────────────────────────


def _domain_from_url(url: str) -> str:
    """Extract the canonical domain from *url*."""
    return canonical_domain(url)


def _run_capture(url: str, options_kwargs: dict) -> Any:
    """Single seam between MCP tools and the capture facade.

    Builds ``CaptureOptions`` from already-validated keyword arguments and
    invokes ``capture`` with a logging progress callback. Returns a
    ``CaptureResult`` (contract in docs/superpowers/plans/ §2). Tests replace
    this function (monkeypatch ``docharvest.mcp.server._run_capture``)
    to inject a fake facade; nothing else in this module talks to the engine.
    """
    if _default_capture is None or CaptureOptions is None:
        raise RuntimeError(
            "Capture facade not available: docharvest.api could not be "
            "imported. Reinstall the package: pip install --force-reinstall docharvest"
        )

    options = CaptureOptions(**options_kwargs)

    def _log_progress(event: object) -> None:
        logger.debug("capture %s: %s", url, event)

    return _default_capture(url, options, progress=_log_progress)


def _path_or_none(p: Optional[Path]) -> Optional[str]:
    return str(p) if p is not None else None


# ── Topic extraction (ISSUE-2: exact-heading match wins) ─────────────


def _normalize_topic_text(text: str) -> str:
    """Normalize a heading or topic for comparison.

    Lower-cases, strips leading markdown heading markers (``#``), and
    collapses all whitespace runs to single spaces so a topic matches the
    heading it names regardless of casing, markers, or spacing.
    """
    normalized = (text or "").strip().lower()
    normalized = re.sub(r"^#{1,6}\s*", "", normalized)
    return " ".join(normalized.split())


def _extract_topic_bounded(content: str, topic: Optional[str], max_tokens: int = 4000) -> str:
    """Extract a topic's context from *content*, best heading match first.

    Wraps :func:`docharvest.splitter.extract_topic_context` with a
    three-tier ranking. Sections are selected in this order:

    1. normalized heading **equals** the normalized topic,
    2. normalized heading **contains** the normalized topic,
    3. section **body** merely contains the phrase.

    Tiers 1–2 are what keep a specific section ahead of an incidental
    mention: asking for ``OAuth`` used to return a changelog bullet ("* OAuth
    broker redirect improvements") that appears earlier in the book than the
    ``## OAuth Model`` section itself, because body-containment ranked by
    document order alone. Without the ranking, a section whose body lists the
    topic crowds out the section that actually documents it.

    The section split, token budgeting, and no-match fallback (return the
    whole bounded document) are identical to the splitter's behaviour.

    Args:
        content: Raw markdown text.
        topic: Optional topic or section title to filter by.
        max_tokens: Approximate token budget (1 token ≈ 4 characters).

    Returns:
        Bounded, clean markdown string.
    """
    from docharvest.splitter import _split_markdown_sections, extract_topic_context

    if not content:
        return ""
    if not topic or not topic.strip():
        return extract_topic_context(content, topic=None, max_tokens=max_tokens)

    # Split into sections respecting code fences
    sections = _split_markdown_sections(content)

    topic_norm = _normalize_topic_text(topic)
    # Containment keeps the splitter's raw-substring semantics; only the
    # heading comparisons are normalized.
    topic_lower = topic.strip().lower()

    exact: list[str] = []
    heading: list[str] = []
    contains: list[str] = []
    for sec in sections:
        first_line = sec.split("\n", 1)[0]
        heading_norm = _normalize_topic_text(first_line)
        if heading_norm == topic_norm:
            exact.append(sec)
        elif topic_norm and topic_norm in heading_norm:
            heading.append(sec)
        elif topic_lower in sec.lower():
            contains.append(sec)

    if not exact and not heading and not contains:
        # No match at all: preserve the splitter's fallback of returning the
        # whole (bounded) document.
        return extract_topic_context(content, topic=None, max_tokens=max_tokens)

    # Inside the heading tier, a heading that names the topic as a whole word
    # and little else ("## OAuth Model") is a better answer than a long
    # sentence that happens to embed it ("# update.sh runs … for the OAuth +
    # 2FA columns"). Sort is stable, so equally-ranked sections keep document
    # order and the previous behaviour for short quotes/titles.
    def _focus(sec: str) -> tuple[int, int]:
        first_line = sec.split("\n", 1)[0]
        heading_norm = _normalize_topic_text(first_line)
        whole_word = re.search(rf"(?<![0-9a-z]){re.escape(topic_norm)}(?![0-9a-z])", heading_norm)
        return (0 if whole_word else 1, len(heading_norm))

    heading.sort(key=_focus)

    # Ranked by tier; sections start with '#' and contain no interior '\n#'
    # (the split consumed those), so re-joining with '\n' restores the exact
    # boundaries the splitter re-splits on.
    ranked = exact + heading + contains
    return extract_topic_context("\n".join(ranked), topic=None, max_tokens=max_tokens)


def _bound_search_results(results: list[dict], max_tokens: int) -> list[dict]:
    """Keep search snippets within one approximate response-token budget."""
    if max_tokens <= 0:
        raise ValueError("max_tokens must be greater than zero")

    remaining_chars = max_tokens * 4
    bounded: list[dict] = []
    for result in results:
        if remaining_chars <= 0:
            break
        item = dict(result)
        snippet = str(item.get("snippet") or "")
        if len(snippet) > remaining_chars:
            item["snippet"] = snippet[:remaining_chars]
            remaining_chars = 0
        else:
            remaining_chars -= len(snippet)
        bounded.append(item)
    return bounded


# ── Tools ────────────────────────────────────────────────────────────


@mcp.tool()
async def download_docs(
    url: str,
    max_pages: Optional[int] = None,
    workers: int = 8,
    path_scope: Optional[list[str]] = None,
    exclude_paths: Optional[list[str]] = None,
    site_versions: Optional[list[str]] = None,
    output_mode: str = "both",
    full_refresh: bool = False,
) -> dict:
    """Download documentation from a URL.

    Auto-detects the platform (GitBook, Docusaurus, ReadTheDocs, Mintlify,
    or generic), crawls the pages, writes the output contract (page tree +
    book file + llms.txt and llms-full.txt manifests, with YAML frontmatter),
    stores it in the Library, and indexes it for search.

    Args:
        url: Documentation site root URL (e.g. https://docs.example.com).
        max_pages: Maximum pages to crawl. Omit for unlimited (0 is invalid).
        workers: Parallel fetch workers (default 8).
        path_scope: URL path prefixes to include (e.g. ["/api/"]). Empty = whole site.
        exclude_paths: Path patterns to skip even inside the path scope.
        site_versions: Site versions to capture (e.g. ["v1", "v2"]).
                       Omit to capture all detected versions.
        output_mode: Where output goes — "both" (Library + project-local),
                     "library", or "local".

    Returns:
        Summary dict with provider, pages captured, skipped count, warnings,
        site versions found, and the paths written (library/local/book/manifest).
    """
    try:
        options_kwargs: dict = {
            "workers": workers,
            "max_pages": max_pages,
            "path_scope": tuple(path_scope or ()),
            "exclude_paths": tuple(exclude_paths or ()),
            "site_versions": tuple(site_versions) if site_versions is not None else None,
            "output_mode": output_mode,
            "full_refresh": full_refresh,
        }

        # The capture facade is synchronous (requests + ThreadPoolExecutor).
        # Running it inline would block this server's event loop for the whole
        # crawl, stalling every other MCP request — including the client's own
        # startup tools/list — until the download finished.
        result = await asyncio.to_thread(_run_capture, url, options_kwargs)

        domain = _domain_from_url(url)
        capture_warnings = list(result.warnings)
        # The facade already indexed this capture (and reports failures via
        # `result.warnings`); a second re-index here duplicated the work.

        return {
            "url": result.source_url,
            "domain": domain,
            "provider": result.provider,
            "site_versions_found": list(result.site_versions_found),
            "pages_captured": result.pages_captured,
            "partial": getattr(result, "partial", False),
            "discovered": getattr(result, "discovered", None),
            "pages_failed": getattr(result, "pages_failed", 0),
            "failed_urls": [{"url": url, "reason": reason} for url, reason in getattr(result, "failed_urls", ())],
            "pages_revalidated": getattr(result, "pages_revalidated", 0),
            "pages_retained": getattr(result, "pages_retained", 0),
            "removed_urls": list(getattr(result, "removed_urls", ())),
            "report_path": _path_or_none(getattr(result, "report_path", None)),
            "partial_path": _path_or_none(getattr(result, "partial_path", None)),
            "skipped": result.skipped,
            "warnings": capture_warnings,
            "output_mode": output_mode,
            "library_path": _path_or_none(result.library_path),
            "local_path": _path_or_none(result.local_path),
            "book_file": _path_or_none(result.book_file),
            "manifest_file": _path_or_none(result.manifest_file),
            "version_id": result.version_id,
        }
    except Exception as exc:
        logger.exception("download_docs failed")
        return {"error": str(exc)}


@mcp.tool()
async def search_docs(
    query: str,
    domain: Optional[str] = None,
    limit: int = 10,
    max_tokens: int = 2000,
) -> list[dict]:
    """Full-text search across downloaded documentation.

    Uses SQLite FTS5 with BM25 ranking when the search index is available.
    Supports AND, OR, NOT, and prefix* syntax; tokens containing punctuation
    (e.g. version numbers like 2.0.0.9) are escaped and matched as literal
    phrases instead of raising an FTS5 syntax error.

    Args:
        query: Search query (e.g. "authentication" or "api rate limit").
        domain: Optional domain to restrict search (e.g. "docs.example.com").
        limit: Maximum results to return (default 10, max 50).
        max_tokens: Approximate total token budget for returned snippets (default 2000).
    Returns:
        List of matching sections with title, url, snippet, domain, and rank.
    """
    search_idx = _get_search()
    if search_idx is None:
        # FTS5 ships in Python's stdlib sqlite3 on all supported platforms;
        # reaching this means the installed package itself is broken/incomplete.
        return [
            {
                "error": (
                    "Search index not available. The search module failed to "
                    "import — reinstall the package: "
                    "pip install --force-reinstall docharvest "
                    "(no extra needed; FTS5 is stdlib SQLite)"
                )
            }
        ]
    return await asyncio.to_thread(_search_docs_blocking, query, domain, limit, max_tokens)


def _search_docs_blocking(
    query: str, domain: Optional[str], limit: int, max_tokens: int
) -> list[dict]:
    try:
        search_idx = _get_search()
        results = search_idx.search(query, domain=domain, limit=min(limit, 50))
        return _bound_search_results(results, max_tokens)
    except Exception as exc:
        return [{"error": str(exc)}]


@mcp.tool()
async def list_domains() -> list[dict]:
    """List all downloaded documentation domains.

    Returns metadata for each domain including name, url, pages, size,
    provider, last scraped timestamp, and available versions.

    Domains whose storage no longer exists on disk (e.g. the library was
    moved or partially deleted while the search index kept their rows) are
    omitted so agents never surface phantom docsets.
    """
    return await asyncio.to_thread(_list_domains_blocking)


def _list_domains_blocking() -> list[dict]:
    try:
        storage = _get_storage()
        domains = storage.list_domains()
        return [d for d in domains if storage.domain_exists(d.get("domain", ""))]
    except Exception as exc:
        return [{"error": str(exc)}]


@mcp.tool()
async def find_docs(query: str, limit: int = 10) -> list[dict]:
    """Find documentation libraries or domains matching a query.

    Resolves library/framework names (e.g. "react", "nextjs", "zustand")
    to indexed domains stored in the local library.

    Args:
        query: Name, keyword, or domain to find (e.g. "zustand" or "tailwind").
        limit: Maximum results to return (default 10).

    Returns:
        List of matching domain metadata dicts (domain, title, pages, last_crawled).
    """
    return await asyncio.to_thread(_find_docs_blocking, query, limit)


def _find_docs_blocking(query: str, limit: int) -> list[dict]:
    try:
        domains = _get_storage().list_domains()
        q = query.strip().lower()
        matches = []
        for d in domains:
            # Search only the descriptive fields an agent would match on —
            # never the raw dict dump (which drags in version arrays,
            # timestamps, and incidental strings from other keys).
            haystack = " ".join(
                str(d.get(key, "")).lower()
                for key in ("domain", "url", "title", "provider")
                if d.get(key)
            )
            if q in haystack:
                matches.append(d)
        return matches[:limit]
    except Exception as exc:
        return [{"error": str(exc)}]


@mcp.tool()
async def read_doc(
    domain: str,
    path: Optional[str] = None,
    topic: Optional[str] = None,
    max_tokens: int = 4000,
    version: Optional[str] = None,
) -> dict:
    """Read documentation content for an agent with AST-safe token bounding.

    Retrieves either a specific page file (via `path`), or extracts a topic
    section from the documentation without breaking code blocks or tables.

    Args:
        domain: Domain name (e.g. "react.dev" or "docs.example.com").
        path: Optional specific page path within pages/ (e.g. "hooks/useState.md").
        topic: Optional topic or section title to extract (e.g. "Quickstart" or "useState").
        max_tokens: Maximum token budget to return (default 4000).
        version: Optional version tag (e.g. "v1.0.0").

    Returns:
        Dict with domain, path/topic, token_estimate, content, and found status.
    """
    return await asyncio.to_thread(
        _read_doc_blocking, domain, path, topic, max_tokens, version
    )


def _security_flags(url: str, content: str) -> list[dict]:
    """Additive screening summary for a returned document body."""
    try:
        from docharvest.security import scan_text

        return [
            {
                "class": finding.cls,
                "kind": finding.kind,
                "confidence": finding.confidence,
                "line": finding.line,
            }
            for finding in scan_text(url, content)
        ]
    except Exception:
        return []


def _read_doc_blocking(
    domain: str,
    path: Optional[str],
    topic: Optional[str],
    max_tokens: int,
    version: Optional[str],
) -> dict:
    domain = canonical_domain(domain)
    try:
        storage = _get_storage()
        versioning = _get_versioning()
        # 1. If path is provided, attempt to load that specific page.
        if path:
            clean_p = path.replace("\\", "/")
            page_content: Optional[str] = None
            page_source: Optional[str] = None
            if version:
                # Honor the requested version: the version snapshot holds the
                # whole book, so locate this page's section inside it instead
                # of silently returning the live page tree.
                if versioning is None:
                    return {
                        "domain": domain,
                        "path": path,
                        "version": version,
                        "found": False,
                        "error": f"Versioning unavailable for domain '{domain}'",
                    }
                version_book = versioning.get_version_content(domain, version)
                if version_book is None:
                    return {
                        "domain": domain,
                        "path": path,
                        "version": version,
                        "found": False,
                        "error": f"Version {version!r} not found for domain '{domain}'",
                    }
                page_content = _page_section_in_book(version_book, clean_p, domain)
                page_source = version_book
            else:
                page_content = storage.load_page(domain, clean_p)
                if page_content is None and not clean_p.endswith(".md"):
                    page_content = storage.load_page(domain, f"{clean_p}.md")

            if page_content is None:
                # A requested page that does not exist must be found: False —
                # never fall through to returning the whole book for a
                # missing path.
                return {
                    "domain": domain,
                    "path": path,
                    "version": version,
                    "found": False,
                    "error": f"Page {path!r} not found for domain '{domain}'",
                }

            bounded = _extract_topic_bounded(page_content, topic, max_tokens)
            payload = {
                "domain": domain,
                "path": path,
                "topic": topic,
                "found": True,
                "token_estimate": len(bounded) // 4,
                "content": bounded,
            }
            if version:
                payload["version"] = version
            flags = _security_flags(f"https://{domain}/{clean_p}", bounded)
            if flags:
                payload["security_flags"] = flags
            return payload

        # 2. Load the combined book or versioned content
        if version:
            raw_content = versioning.get_version_content(domain, version)
        else:
            raw_content = storage.load_doc(domain)

        if raw_content is None:
            return {
                "domain": domain,
                "found": False,
                "error": f"Documentation not found for domain '{domain}'",
            }

        bounded = _extract_topic_bounded(raw_content, topic, max_tokens)
        payload = {
            "domain": domain,
            "path": path,
            "topic": topic,
            "found": True,
            "token_estimate": len(bounded) // 4,
            "content": bounded,
        }
        flags = _security_flags(domain, bounded)
        if flags:
            payload["security_flags"] = flags
        return payload
    except Exception as exc:
        return {
            "domain": domain,
            "found": False,
            "error": str(exc),
        }


def _page_section_in_book(
    book: str, clean_p: str, domain: str
) -> Optional[str]:
    """Locate a page's section inside a combined book for *clean_p*.

    The version snapshot is the whole book, so a page read must extract the
    full page block (including any ``##``/``###`` subsections) up to the
    next page boundary (next heading at the same or higher level, or its
    preceding ``---`` divider). The page's own title is looked up from the
    live page file (frontmatter ``title`` or first ``#`` heading), with a
    path-stem fallback so ``api/auth.md`` still finds ``# Auth``. Returns
    ``None`` when the page cannot be located in the given book.
    """
    from docharvest.splitter import iter_markdown_sections

    headings: list[str] = []
    title = _page_title_from_live(domain, clean_p)
    if title:
        headings.append(title)
    stem = Path(clean_p).stem or ""
    if stem:
        headings.append(stem.replace("-", " ").replace("_", " "))

    if not headings:
        return None

    wanted = {_normalize_topic_text(h) for h in headings if h.strip()}
    sections = iter_markdown_sections(book)
    if not sections:
        return None

    start_idx: Optional[int] = None
    for idx, sec in enumerate(sections):
        if sec.level == 1 and _normalize_topic_text(sec.heading) in wanted:
            start_idx = idx
            break
    if start_idx is None:
        for idx, sec in enumerate(sections):
            if sec.level >= 1 and _normalize_topic_text(sec.heading) in wanted:
                start_idx = idx
                break
    if start_idx is None:
        return None

    start_level = sections[start_idx].level
    parts = [sections[start_idx].raw]
    for sec in sections[start_idx + 1 :]:
        if sec.level <= start_level:
            break
        parts.append(sec.raw)

    block = "".join(parts)
    block = re.sub(r"(?:\r?\n)+---\s*$", "", block)
    return block.rstrip()


def _page_title_from_live(domain: str, clean_p: str) -> Optional[str]:
    """Read the page's title (frontmatter ``title`` or first ``#`` heading)."""
    storage = _get_storage()
    raw = storage.load_page(domain, clean_p)
    if raw is None and not clean_p.endswith(".md"):
        raw = storage.load_page(domain, f"{clean_p}.md")
    if raw is None:
        return None
    fm, body = parse_frontmatter(raw)
    m = re.search(r"^#\s+(.+)$", body, re.MULTILINE)
    if m:
        return m.group(1).strip()
    title = frontmatter_value(fm, "title")
    return title or None



@mcp.tool()
async def get_doc(
    domain: str,
    version: Optional[str] = None,
) -> dict:
    """Get documentation content for a domain.

    Args:
        domain: Domain name (e.g. "docs.example.com").
        version: Optional version string (e.g. "1.0.0" or "v1.0.1").
                 If omitted, returns the latest version.

    Returns:
        Dict with domain, version, content length, and a 2 000-char preview.
    """
    return await asyncio.to_thread(_get_doc_blocking, domain, version)


def _get_doc_blocking(domain: str, version: Optional[str]) -> dict:
    domain = canonical_domain(domain)
    try:
        storage = _get_storage()
        if version:
            content = _get_versioning().get_version_content(domain, version)
            v = version
        else:
            content = storage.load_doc(domain)
            meta = storage.get_metadata(domain)
            v = meta.get("latest_version", "latest") if meta else "latest"

        if content is None:
            msg = f"No content found for {domain}"
            if version:
                msg += f" version {version}"
            return {"error": msg}

        return {
            "domain": domain,
            "version": v,
            "length": len(content),
            "preview": content[:2000],
        }
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
async def diff_versions(
    domain: str,
    v1: str,
    v2: str,
) -> dict:
    """Show the unified diff between two versions of downloaded documentation.

    Args:
        domain: Domain name.
        v1: First (older) version (e.g. "1.0.0").
        v2: Second (newer) version (e.g. "1.0.1").

    Returns:
        Dict with diff text, added lines count, and removed lines count.
    """
    return await asyncio.to_thread(_diff_versions_blocking, domain, v1, v2)


def _diff_versions_blocking(domain: str, v1: str, v2: str) -> dict:
    domain = canonical_domain(domain)
    try:
        diff_text = _get_versioning().diff(domain, v1, v2)
        added = sum(
            1 for l in diff_text.split("\n") if l.startswith("+") and not l.startswith("+++")
        )
        removed = sum(
            1 for l in diff_text.split("\n") if l.startswith("-") and not l.startswith("---")
        )
        return {
            "domain": domain,
            "v1": v1,
            "v2": v2,
            "diff": diff_text,
            "added_lines": added,
            "removed_lines": removed,
        }
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
async def list_versions(domain: str) -> list[dict]:
    """List all available versions for a domain.

    Args:
        domain: Domain name.

    Returns:
        List of version dicts with version, timestamp, pages, size, and is_latest.
    """
    return await asyncio.to_thread(_list_versions_blocking, domain)


def _list_versions_blocking(domain: str) -> list[dict]:
    domain = canonical_domain(domain)
    try:
        versions = _get_versioning().get_versions(domain)
        if not versions:
            meta = _get_storage().get_metadata(domain)
            if meta:
                versions = meta.get("versions", [])
        return versions
    except Exception as exc:
        return [{"error": str(exc)}]


@mcp.tool()
async def export_docs(
    domain: str,
    format: str = "markdown",
) -> dict:
    """Export downloaded documentation in different formats.

    Args:
        domain: Domain name.
        format: Export format — "markdown", "jsonl", or "rag".

    Returns:
        Dict with export path (if applicable), format, and content preview.
    """
    return await asyncio.to_thread(_export_docs_blocking, domain, format)


def _export_docs_blocking(domain: str, format: str) -> dict:
    domain = canonical_domain(domain)
    try:
        storage = _get_storage()
        content = storage.load_doc(domain)
        if content is None:
            return {"error": f"No content found for {domain}"}

        if format == "jsonl":
            export_path = storage.domain_dir(domain) / f"{domain_to_path_name(domain)}_export.jsonl"
            from docharvest.utils.export import StoragePageSource, export_to_jsonl

            # export_to_jsonl needs a get_pages() provider; wrap the raw
            # StorageManager (same adapter the CLI uses) so the file is
            # actually written instead of silently logging an error.
            count = export_to_jsonl(domain, StoragePageSource(storage, domain), str(export_path))
            if count == 0:
                # Legacy libraries (captured before granular page storage)
                # have an empty pages/ tree. Never leave a 0-byte export
                # behind or report silent success — tell the user to
                # re-capture instead.
                try:
                    export_path.unlink(missing_ok=True)
                except OSError:
                    pass
                return {
                    "error": (
                        f"No page data for '{domain}'. The page tree is empty "
                        "(captured before granular storage). Re-capture the domain "
                        "to populate pages/, then export."
                    )
                }
            preview = ""
            try:
                with open(export_path, encoding="utf-8") as fh:
                    preview = fh.read()[:1000]
            except OSError:
                pass
            return {
                "path": str(export_path),
                "format": "jsonl",
                "preview": preview,
            }

        if format == "pdf":
            from docharvest.utils.export import export_to_pdf

            md_path = storage.latest_path(domain)
            if not md_path.exists():
                return {"error": f"No markdown source found for {domain} to render PDF"}
            dest = storage.domain_dir(domain) / f"{domain_to_path_name(domain)}-docs.pdf"
            actual = export_to_pdf(md_path, dest)
            return {
                "path": str(actual),
                "format": "pdf",
                "length": len(content),
            }

        if format == "rag":
            from docharvest.utils.export import wrap_with_rag_metadata

            rag_content = wrap_with_rag_metadata(
                content,
                domain,
                url=domain,
                headings=[],
                chunk_num=1,
                total_chunks=1,
            )
            return {
                "format": "rag",
                "content": rag_content[:2000],
                "length": len(rag_content),
            }

        if format == "markdown" or format == "md":
            return {
                "path": str(storage.latest_path(domain)),
                "format": "markdown",
                "length": len(content),
                "preview": content[:2000],
            }

        # Reject unsupported formats explicitly rather than silently falling
        # back to markdown: an agent asking for "PDF" (capitalized) or a typo
        # must hear that the format is not supported, not receive markdown
        # labeled with the requested name.
        return {
            "error": (
                f"Unsupported export format {format!r}. "
                "Supported formats: markdown, jsonl, rag, pdf."
            )
        }
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
async def get_changelog(domain: str) -> dict:
    """Auto-generate a changelog from all version diffs of a domain.

    Iterates over consecutive version pairs (newest first) and counts
    added / removed lines to produce a concise change summary.

    Args:
        domain: Domain name.

    Returns:
        Dict with domain and a list of changelog entries, each containing
        version, timestamp, added_lines, removed_lines, and diff text.
    """
    return await asyncio.to_thread(_get_changelog_blocking, domain)


def _get_changelog_blocking(domain: str) -> dict:
    domain = canonical_domain(domain)
    try:
        versioning = _get_versioning()
        entries = versioning.changelog(domain)
        versions = versioning.get_versions(domain)
        if isinstance(versions, (list, tuple)):
            total_versions = len(versions)
        else:
            total_versions = len(entries) + 1 if entries else 0
        return {
            "domain": domain,
            "entries": entries,
            "total_versions": total_versions,
        }
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
async def query_doc_graph(
    domain: str,
    query: str,
    limit: int = 10,
) -> dict:
    """Query semantic entity & concept graph for a documentation domain.

    Navigates non-linear relationships between pages, sections, API endpoints,
    and code symbols to find connected concepts with minimal token overhead.

    Args:
        domain: Domain name (e.g. "docs.example.com").
        query: Concept, keyword, or endpoint to search in graph.
        limit: Maximum results to return (default 10).

    Returns:
        Dict with domain, matches count, and node results with 1-hop connected neighbors.
    """
    return await asyncio.to_thread(_query_doc_graph_blocking, domain, query, limit)


def _query_doc_graph_blocking(domain: str, query: str, limit: int) -> dict:
    try:
        from docharvest.search.graph import load_graph_cached

        domain = canonical_domain(domain)
        domain_dir = _get_storage().domain_dir(domain)
        pages_dir = domain_dir / "pages"
        graph = load_graph_cached(domain, pages_dir)
        return graph.query(query, limit=limit)
    except Exception as exc:
        return {"error": str(exc)}


@mcp.tool()
async def get_related_concepts(
    domain: str,
    concept: str,
) -> dict:
    """Retrieve semantic associations and connected entities for a concept.

    Args:
        domain: Domain name.
        concept: Concept keyword or symbol name.

    Returns:
        Dict with primary matches and related graph nodes.
    """
    return await asyncio.to_thread(_get_related_concepts_blocking, domain, concept)


def _get_related_concepts_blocking(domain: str, concept: str) -> dict:
    try:
        from docharvest.search.graph import load_graph_cached

        domain = canonical_domain(domain)
        domain_dir = _get_storage().domain_dir(domain)
        pages_dir = domain_dir / "pages"
        graph = load_graph_cached(domain, pages_dir)
        return graph.get_related_concepts(concept)
    except Exception as exc:
        return {"error": str(exc)}


# ── MCP v2 Resources ─────────────────────────────────────────────────

if hasattr(mcp, "resource"):
    @mcp.resource("docs://{domain}/book")
    async def get_book_resource(domain: str) -> str:
        """Read the full unified markdown handbook for a documentation domain."""
        return await asyncio.to_thread(_get_book_resource_blocking, domain)

    @mcp.resource("docs://{domain}/manifest")
    async def get_manifest_resource(domain: str) -> str:
        """Read the llms.txt discovery manifest for a documentation domain."""
        return await asyncio.to_thread(_get_manifest_resource_blocking, domain)


def _get_book_resource_blocking(domain: str) -> str:
    domain = canonical_domain(domain)
    content = _get_storage().load_doc(domain)
    if content is None:
        return f"No documentation found for domain: {domain}"
    return content


def _get_manifest_resource_blocking(domain: str) -> str:
    domain = canonical_domain(domain)
    manifest_path = _get_storage().domain_dir(domain) / "llms.txt"
    if manifest_path.exists():
        try:
            return manifest_path.read_text(encoding="utf-8")
        except Exception as exc:
            return f"Error reading manifest: {exc}"
    return f"No llms.txt manifest found for domain: {domain}"


# ── MCP v2 Prompts ───────────────────────────────────────────────────

if hasattr(mcp, "prompt"):
    @mcp.prompt()
    def search_docset(domain: str, query: str) -> str:
        """Prompt to guide an agent in searching and synthesizing documentation."""
        return (
            f"Search the local documentation for '{domain}' with query '{query}'. "
            f"Use `search_docs` or `query_doc_graph` to find relevant sections, "
            f"quote key code examples, and summarize the steps concisely."
        )

    @mcp.prompt()
    def summarize_library() -> str:
        """Prompt to inspect all harvested documentation in local library."""
        return (
            "Inspect the local documentation library using `list_domains`. "
            "Provide an overview of indexed docsets, page counts, and last captured dates."
        )


# ── Entry point ──────────────────────────────────────────────────────


def main(profile: str = "full") -> None:
    """Run the MCP server over stdio with a named tool profile.

    Tools are registered **conditionally**: only the profile's enabled tools
    are attached to a fresh server instance at startup. The shared module-level
    ``mcp`` keeps the full, documented 12-tool surface (registry + SKILL.md
    advertise it); profile filtering never mutates its private tool manager.
    """
    from docharvest.tool_profiles import get_profile

    selected = get_profile(profile)
    if FastMCP is None:
        raise RuntimeError("MCP SDK is not installed")

    profile_server = FastMCP("docharvest", **_MCP_KWARGS)
    module_globals = globals()
    for name in selected.enabled_tools:
        fn = module_globals.get(name)
        if callable(fn) and not name.startswith("_"):
            # tool() returns the function itself; registering on the fresh
            # instance is idempotent per-instance and never touches the
            # module-level tool manager.
            profile_server.tool()(fn)
    if hasattr(profile_server, "resource"):
        book_fn = module_globals.get("get_book_resource")
        if callable(book_fn):
            profile_server.resource("docs://{domain}/book")(book_fn)
        manifest_fn = module_globals.get("get_manifest_resource")
        if callable(manifest_fn):
            profile_server.resource("docs://{domain}/manifest")(manifest_fn)
    if hasattr(profile_server, "prompt"):
        for prompt_name in ("search_docset", "summarize_library"):
            prompt_fn = module_globals.get(prompt_name)
            if callable(prompt_fn):
                profile_server.prompt()(prompt_fn)
    profile_server.run(transport="stdio")

if __name__ == "__main__":
    main()
