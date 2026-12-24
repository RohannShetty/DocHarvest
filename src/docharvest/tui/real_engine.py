"""Real engine adapter — the ONLY place the TUI touches backend modules.

Every backend import happens lazily inside a method body, so importing
this module (or constructing the app) never pulls requests/bs4/api until
the TUI actually launches with no injected engine.
"""

from __future__ import annotations

import difflib
from pathlib import Path

from .engine_protocol import (
    CaptureOptions,
    CaptureResult,
    Detection,
    DiffReport,
    LibraryEntry,
    PageChange,
    ProgressCallback,
    ProgressEvent,
    SearchHit,
    SnapshotInfo,
)


def create_real_engine():
    """Build the production engine (called once, at app launch)."""
    return RealEngine()


def _api():
    """Import the pinned facade; raise a clear error if Lane B hasn't landed."""
    try:
        from docharvest import api  # noqa: PLC0415 — lazy by design
    except ImportError as exc:  # pragma: no cover - depends on Lane B landing
        raise RuntimeError(
            "The capture facade (docharvest.api) is not available yet. "
            "This package ships api.capture as the single entry point; update "
            "the package or run the TUI through an injected engine."
        ) from exc
    return api


def _storage_manager():
    from docharvest.storage.manager import StorageManager

    return StorageManager()


def _search_index():
    from docharvest.search.index import SearchIndex

    return SearchIndex()


def _split_pages(markdown: str) -> list[tuple[str, str]]:
    """Split a book file into (title, body) chunks at #/## headings.

    Uses the shared code-fence-aware splitter, so a ``#`` comment inside a
    fenced code block never starts a page.
    """
    if not markdown:
        return []
    from docharvest.splitter import iter_markdown_sections

    pages: list[tuple[str, str]] = []
    for section in iter_markdown_sections(markdown):
        if section.level == 0:
            pages.append(("(front matter)", section.raw.strip()))
        elif section.level in (1, 2):
            pages.append((section.heading, section.body))
    return pages or [("(untitled)", markdown)]


def _excerpt(text: str, limit: int = 240) -> str:
    text = text.strip().replace("\n", " ")
    return text[:limit] + "…" if len(text) > limit else text


def _index_pages(pages: list[tuple[str, str]]) -> dict[str, str]:
    """Key pages by heading while disambiguating duplicate headings."""
    indexed: dict[str, str] = {}
    counts: dict[str, int] = {}
    for title, body in pages:
        n = counts.get(title, 0) + 1
        counts[title] = n
        key = title if n == 1 else f"{title} ({n})"
        while key in indexed:
            n += 1
            counts[title] = n
            key = f"{title} ({n})"
        indexed[key] = body
    return indexed


class RealEngine:
    """Production EngineProtocol over api.capture + storage + search."""

    def capture(
        self,
        url: str,
        options: CaptureOptions,
        *,
        progress: ProgressCallback | None = None,
    ) -> CaptureResult:
        api = _api()
        real_options = api.CaptureOptions(
            workers=options.workers,
            max_pages=options.max_pages,
            path_scope=tuple(options.path_scope),
            exclude_paths=tuple(options.exclude_paths),
            site_versions=options.site_versions,
            output_mode=options.output_mode,
            local_dir=options.local_dir,
            snapshot=options.snapshot,
            timeout=options.timeout,
            render=options.render,
            cancel_check=options.cancel_check,
            full_refresh=options.full_refresh,
        )
        state = {"done": 0, "total": 0}

        def emit(event) -> None:
            if progress is None:
                return
            kind = str(getattr(event, "kind", ""))
            # The real facade's ProgressEvent carries count/size_kb/title but
            # no running totals; synthesize done/total for the progress bar.
            if kind == "discovered":
                state["total"] = int(getattr(event, "count", 0) or 0)
            elif kind in ("downloaded", "failed"):
                state["done"] += 1
            progress(
                ProgressEvent(
                    kind=kind,
                    url=str(getattr(event, "url", "") or ""),
                    message=str(getattr(event, "message", "") or ""),
                    done=state["done"],
                    total=state["total"],
                )
            )

        result = api.capture(url, real_options, progress=emit)
        return CaptureResult(
            source_url=result.source_url,
            provider=result.provider,
            site_versions_found=tuple(result.site_versions_found),
            pages_captured=result.pages_captured,
            skipped=result.skipped,
            warnings=tuple(result.warnings),
            library_path=result.library_path,
            local_path=result.local_path,
            book_file=result.book_file,
            manifest_file=result.manifest_file,
            version_id=result.version_id,
            discovered=result.discovered,
            pages_failed=result.pages_failed,
            failed_urls=result.failed_urls,
            pages_revalidated=result.pages_revalidated,
            pages_retained=result.pages_retained,
            removed_urls=result.removed_urls,
            partial=result.partial,
            report_path=result.report_path,
            partial_path=result.partial_path,
        )

    def detect(self, url: str) -> Detection:
        """Pre-flight probe. Reuses the provider registry's detector so the
        Wizard can show a live hint; capture() remains the authority."""
        try:
            import requests  # noqa: PLC0415

            from docharvest.providers import detect_provider
        except Exception:  # noqa: BLE001 — detection is best-effort UI sugar
            return Detection(provider="generic")
        try:
            from docharvest.utils.crawl_policy import guarded_session
            with requests.Session() as transport:
                session = guarded_session(url, transport)
                session.check(url)
                provider = detect_provider(url, session)
                reason = session.reason(url)
                if reason:
                    return Detection(provider="unavailable", evidence=reason)
                return Detection(provider=getattr(provider, "name", "") or "generic")
        except Exception as exc:  # noqa: BLE001 — network hiccups must not crash the TUI
            return Detection(provider="unavailable", evidence=str(exc))

    def list_library(self) -> list[LibraryEntry]:
        storage = _storage_manager()
        entries: list[LibraryEntry] = []
        for meta in storage.list_domains():
            versions = meta.get("versions") or []
            entries.append(
                LibraryEntry(
                    domain=meta.get("domain", ""),
                    title=meta.get("title") or meta.get("domain", ""),
                    url=meta.get("url", ""),
                    provider=meta.get("provider", ""),
                    pages=int(meta.get("total_pages", 0) or 0),
                    size_bytes=int(meta.get("total_size_kb", 0) or 0) * 1024,
                    last_crawled=meta.get("last_scraped", ""),
                    local_path=storage.domain_dir(meta.get("domain", "")),
                    snapshot_count=len(versions),
                )
            )
        entries.sort(key=lambda e: e.last_crawled, reverse=True)
        return entries

    def delete_domain(self, domain: str) -> bool:
        removed = _storage_manager().delete_domain(domain)
        try:
            _search_index().delete_domain(domain)
        except Exception:  # noqa: BLE001 — index cleanup is best-effort
            pass
        return removed

    def search(
        self, query: str, domain: str | None = None, limit: int = 20
    ) -> list[SearchHit]:
        rows = _search_index().search(query, domain=domain, limit=limit)
        return [
            SearchHit(
                title=row["title"],
                snippet=row["snippet"],
                url=row["url"],
                domain=row["domain"],
                section_heading=row.get("section_heading", ""),
                rank=float(row.get("rank", 0.0)),
            )
            for row in rows
        ]

    def list_snapshots(self, domain: str) -> list[SnapshotInfo]:
        meta = _storage_manager().get_metadata(domain)
        if not meta:
            return []
        snapshots = [
            SnapshotInfo(
                version_id=v.get("version", "?"),
                created_at=v.get("timestamp", ""),
                pages=int(v.get("pages", 0) or 0),
                size_bytes=int(v.get("size_kb", 0) or 0) * 1024,
            )
            for v in reversed(meta.get("versions") or [])
        ]
        return snapshots

    def diff_snapshots(self, domain: str, old_version: str, new_version: str) -> DiffReport:
        storage = _storage_manager()
        old_text = storage.load_doc_version(domain, old_version) or ""
        new_text = storage.load_doc_version(domain, new_version) or ""
        old_pages = _index_pages(_split_pages(old_text))
        new_pages = _index_pages(_split_pages(new_text))

        changes: list[PageChange] = []
        unchanged = 0
        for title, old_body in old_pages.items():
            if title not in new_pages:
                changes.append(
                    PageChange(page=title, status="removed", lines_removed=len(old_body.splitlines()))
                )
                continue
            new_body = new_pages[title]
            if old_body == new_body:
                unchanged += 1
                continue
            diff = list(
                difflib.unified_diff(
                    old_body.splitlines(), new_body.splitlines(), lineterm="", n=1
                )
            )
            added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
            removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
            changes.append(
                PageChange(
                    page=title,
                    status="changed",
                    lines_added=added,
                    lines_removed=removed,
                    old_excerpt=_excerpt(old_body),
                    new_excerpt=_excerpt(new_body),
                )
            )
        for title, new_body in new_pages.items():
            if title not in old_pages:
                changes.append(
                    PageChange(
                        page=title,
                        status="added",
                        lines_added=len(new_body.splitlines()),
                        new_excerpt=_excerpt(new_body),
                    )
                )

        order = {"changed": 0, "added": 1, "removed": 2}
        changes.sort(key=lambda c: (order.get(c.status, 3), c.page))
        return DiffReport(
            domain=domain,
            old_version=old_version,
            new_version=new_version,
            changes=tuple(changes),
            unchanged_pages=unchanged,
        )
