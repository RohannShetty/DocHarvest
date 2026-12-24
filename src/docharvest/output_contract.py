"""Output contract writer for docharvest v7.

Turns a list of captured pages into deterministic, provenance-preserving
Markdown artifacts:

1. **Page tree** — per-page ``.md`` files mirroring the site's URL paths,
   each with YAML frontmatter (source_url / title / crawl_date /
   content_hash / site_version).
2. **Book file** — one combined ``book.md`` with a table of contents, in
   deterministic page order.
3. **Manifest** — ``llms.txt`` index at the output root.
4. **Full manifest** — ``llms-full.txt`` with every page body and hash.
5. **Frontmatter** — on every page file.

Output routing (plan §1): a capture goes to BOTH the project-local
``./<domain>-docs/`` folder AND the Library at
``~/.docharvest/docs/<domain>/``, unless ``output_mode`` opts out.

All writes are atomic (temp file + rename) via
:func:`docharvest.io_utils.atomic_write_text`.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse

from .io_utils import atomic_write_text

__all__ = [
    "CapturedPage",
    "PublishOutcome",
    "content_hash",
    "render_frontmatter",
    "page_relpath",
    "sort_pages",
    "write_page_tree",
    "assemble_book",
    "build_manifest",
    "build_full_manifest",
    "publish",
]


# ── Data model ──────────────────────────────────────────────────────────


@dataclass(frozen=True)
class CapturedPage:
    """One unit of documentation content, ready to be written to disk."""

    url: str
    title: str
    content: str                 # Markdown body WITHOUT frontmatter
    site_version: str = ""       # e.g. "v2", "" when the site has no versions
    captured_at: str = ""        # retain original timestamp for unrefreshed pages


@dataclass
class PublishOutcome:
    """Where the output contract artifacts were written."""

    local_path: Path | None = None
    library_path: Path | None = None
    book_file: Path | None = None
    manifest_file: Path | None = None
    full_manifest_file: Path | None = None
    page_files: list[Path] = field(default_factory=list)
    bytes_written: int = 0
    library_bytes_written: int = 0
    book_text: str = field(default="", repr=False)


# ── Helpers ─────────────────────────────────────────────────────────────


def utc_now_iso() -> str:
    """Current UTC time as an ISO-8601 string with Z suffix."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def content_hash(text: str) -> str:
    """SHA-256 hex digest of *text* (UTF-8)."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _yaml(value: str) -> str:
    """Render a Python string as a double-quoted YAML scalar."""
    escaped = (
        str(value)
        .replace("\\", "\\\\")
        .replace('"', '\\"')
        .replace("\n", " ")
        .replace("\r", " ")
    )
    return f'"{escaped}"'


def render_frontmatter(page: CapturedPage, crawl_date: str) -> str:
    """Render the YAML frontmatter block for one page.

    Fields (pinned): source_url, title, crawl_date, content_hash,
    site_version.
    """
    lines = [
        "---",
        f"source_url: {_yaml(page.url)}",
        f"title: {_yaml(page.title)}",
        f"crawl_date: {_yaml(page.captured_at or crawl_date)}",
        f"content_hash: {_yaml(content_hash(page.content.rstrip()))}",
        f"site_version: {_yaml(page.site_version)}",
        "---",
        "",
    ]
    return "\n".join(lines)


_WINDOWS_RESERVED = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)

_SEGMENT_RE = re.compile(r"[^A-Za-z0-9._-]+")
_EXT_STRIP_RE = re.compile(r"\.(md|html?|php|aspx?)$", re.IGNORECASE)


def _sanitize_segment(segment: str) -> str:
    cleaned = _SEGMENT_RE.sub("-", segment.strip())
    cleaned = cleaned.strip(".-")
    if not cleaned:
        return "page"
    if cleaned.upper() in _WINDOWS_RESERVED:
        cleaned = f"_{cleaned}"
    return cleaned[:80]


def page_relpath(url: str) -> str:
    """Map a page URL to its relative path inside the page tree.

    ``https://docs.example.com/api/v2/auth`` → ``api/v2/auth.md``
    ``https://docs.example.com/``            → ``index.md``
    ``https://docs.example.com/docs?page=2`` → ``docs__q_page_2.md``

    Query strings are deterministically encoded into the filename; every
    path segment is sanitised to a safe filename component; ``..`` segments
    are dropped so a hostile URL can never escape the output directory.
    """
    parsed = urlparse(url)
    path = parsed.path
    raw_segments = [s for s in path.split("/") if s]
    segments: list[str] = []
    for seg in raw_segments:
        if seg in ("..", "."):
            continue  # traversal guard
        seg = _EXT_STRIP_RE.sub("", seg)
        segments.append(_sanitize_segment(seg))

    base_name = segments[-1] if segments else "index"
    prefix = segments[:-1]

    if parsed.query:
        parsed_q = sorted(parse_qsl(parsed.query, keep_blank_values=True))
        if parsed_q:
            q_parts = [f"{k}_{v}" if v else k for k, v in parsed_q]
            q_raw = "_".join(q_parts)
            q_slug = _sanitize_segment(q_raw)
            if not q_slug or len(q_slug) > 32:
                q_slug = hashlib.sha256(urlencode(parsed_q).encode("utf-8")).hexdigest()[:8]
            base_name = f"{base_name}__q_{q_slug}"

    all_segments = prefix + [base_name]
    return "/".join(all_segments) + ".md"


def sort_pages(pages: list[CapturedPage]) -> list[CapturedPage]:
    """Deterministic page order: site version (natural), then URL path."""

    def key(p: CapturedPage):
        version = p.site_version or ""
        numbers = tuple(int(n) for n in re.findall(r"\d+", version))
        return ((0,) if not version else (1,) + numbers,
                version, urlparse(p.url).path.lower())

    return sorted(pages, key=key)


def dedupe_pages(pages: list[CapturedPage]) -> list[CapturedPage]:
    """Drop duplicate URLs, keeping the first occurrence of each."""
    seen: set[str] = set()
    unique: list[CapturedPage] = []
    for p in pages:
        if p.url in seen:
            continue
        seen.add(p.url)
        unique.append(p)
    return unique


def derive_site_title(pages: list[CapturedPage], domain: str) -> str:
    """Pick a human title for the site: first non-empty page title, else domain."""
    for p in sort_pages(pages):
        if p.title and p.title.strip():
            return p.title.strip()
    return domain


def _resolve_page_relpaths(
    pages: list[CapturedPage],
) -> tuple[list[CapturedPage], dict[str, str]]:
    """Order/dedupe *pages* and assign deterministic collision-free relpaths."""
    ordered = sort_pages(dedupe_pages(pages))
    used: set[str] = set()
    relpaths: dict[str, str] = {}
    for page in ordered:
        rel = page_relpath(page.url)
        stem, dot, ext = rel.rpartition(".")
        candidate = rel
        n = 2
        # Publish the same unique layout on case-sensitive and case-insensitive
        # filesystems. Keep the original filename spelling in links and on disk.
        while candidate.replace("\\", "/").casefold() in used:
            candidate = f"{stem}-{n}{dot}{ext}"
            n += 1
        norm = candidate.replace("\\", "/")
        used.add(norm.casefold())
        relpaths[page.url] = norm
    return ordered, relpaths


# ── Writers ─────────────────────────────────────────────────────────────


def write_page_tree(
    root: Path,
    pages: list[CapturedPage],
    *,
    crawl_date: str,
    relpaths: dict[str, str] | None = None,
) -> tuple[list[Path], int]:
    """Write every page under ``root/pages/<relpath>.md`` with frontmatter.

    Pages are processed in deterministic (:func:`sort_pages`) order and
    filename collisions are resolved with ``-2``, ``-3`` … suffixes. Stale
    ``.md`` files from prior captures that are not in the written set are
    pruned.

    Returns:
        ``(written_paths, bytes_written)``
    """
    pages_dir = root / "pages"
    if relpaths is None:
        ordered, relpaths = _resolve_page_relpaths(pages)
    else:
        ordered = sort_pages(dedupe_pages(pages))

    written: list[Path] = []
    total_bytes = 0

    for page in ordered:
        candidate = relpaths.get(page.url) or page_relpath(page.url)
        text = render_frontmatter(page, crawl_date) + "\n" + page.content.rstrip() + "\n"
        dest = pages_dir / candidate
        atomic_write_text(dest, text)
        written.append(dest)
        total_bytes += len(text.encode("utf-8"))

    if pages_dir.is_dir():
        written_resolved = {p.resolve() for p in written}
        for existing in list(pages_dir.rglob("*.md")):
            if existing.is_file() and existing.resolve() not in written_resolved:
                existing.unlink(missing_ok=True)
        for subdir in sorted(
            (d for d in pages_dir.rglob("*") if d.is_dir()),
            key=lambda d: len(d.parts),
            reverse=True,
        ):
            try:
                if not any(subdir.iterdir()):
                    subdir.rmdir()
            except OSError:
                pass

    return written, total_bytes


def assemble_book(
    pages: list[CapturedPage],
    *,
    site_title: str,
    source_url: str,
    crawl_date: str,
    relpaths: dict[str, str] | None = None,
) -> str:
    """Assemble the single-file book: header + TOC + all pages.

    Page order is deterministic (:func:`sort_pages`), so two captures of
    identical content produce byte-identical books.
    """
    if relpaths is None:
        ordered, relpaths = _resolve_page_relpaths(pages)
    else:
        ordered = sort_pages(dedupe_pages(pages))
    lines: list[str] = [f"# {site_title}", "", f"> Source: {source_url}", f"> Captured: {crawl_date}", ""]

    lines.append("## Table of Contents")
    lines.append("")
    for i, page in enumerate(ordered, 1):
        title = page.title or page.url
        rel = relpaths.get(page.url) or page_relpath(page.url)
        lines.append(f"{i}. [{title}](pages/{rel})")
    lines.append("")

    for page in ordered:
        title = page.title or page.url
        lines.append("---")
        lines.append("")
        lines.append(f"# {title}")
        lines.append("")
        body = page.content.strip()
        # Demote the page's own leading H1 so it doesn't fight the section heading.
        body = re.sub(r"^#\s+.+\n+", "", body)
        lines.append(body)
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def build_manifest(
    pages: list[CapturedPage],
    *,
    site_title: str,
    source_url: str,
    provider: str,
    crawl_date: str,
    book_name: str = "book.md",
    security_findings: list[dict] | None = None,
    relpaths: dict[str, str] | None = None,
) -> str:
    """Build the ``llms.txt`` manifest listing what was captured and where.

    ``security_findings`` is optional and additive: when supplied, a
    ``## Security findings`` section is appended. Default output is unchanged.
    """
    if relpaths is None:
        ordered, relpaths = _resolve_page_relpaths(pages)
    else:
        ordered = sort_pages(dedupe_pages(pages))
    lines = [
        f"# {site_title}",
        "",
        f"> Markdown capture of {source_url}",
        f"> Provider: {provider or 'unknown'} · Captured: {crawl_date} · Pages: {len(ordered)}",
        "> Generated by docharvest.",
        "",
        "## How to use",
        "",
        f"- `{book_name}` — the whole site in one file (TOC included).",
        "- `pages/` — one Markdown file per page, mirroring the site's URL tree.",
        "",
        "## Pages",
        "",
    ]
    for page in ordered:
        title = (page.title or page.url).replace("\n", " ").strip()
        rel = relpaths.get(page.url) or page_relpath(page.url)
        lines.append(f"- [{title}](pages/{rel}): {page.url}")

    if security_findings:
        lines.extend(["", "## Security findings", ""])
        for item in security_findings:
            lines.append(
                f"- {item.get('class')}/{item.get('kind')} "
                f"({item.get('confidence')}) — {item.get('url')}: "
                f"line {item.get('line')} — `{item.get('snippet')}`"
            )
        lines.append("")
        lines.append(
            "> These are heuristic flags, not a verdict. Review before feeding "
            "the content to an agent."
        )
    return "\n".join(lines) + "\n"


def build_full_manifest(
    pages: list[CapturedPage],
    *,
    site_title: str,
    source_url: str,
    provider: str,
    crawl_date: str,
) -> str:
    """Build a deterministic full-content manifest for agent ingestion."""
    ordered = sort_pages(dedupe_pages(pages))
    lines = [
        f"# {site_title}",
        "",
        f"> Full Markdown capture of {source_url}",
        f"> Provider: {provider or 'unknown'} · Captured: {crawl_date} · Pages: {len(ordered)}",
        "> Generated by docharvest.",
        "",
    ]
    for page in ordered:
        title = (page.title or page.url).replace("\n", " ").strip()
        lines.extend(
            [
                "---",
                "",
                f"# {title}",
                f"> Source: {page.url}",
                f"> Content hash: {content_hash(page.content.rstrip())}",
                "",
                page.content.rstrip(),
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


# ── Routing ─────────────────────────────────────────────────────────────


def publish(
    pages: list[CapturedPage],
    *,
    domain: str,
    source_url: str,
    provider: str,
    output_mode: str = "both",
    local_dir: Path | None = None,
    library_dir: Path | None = None,
    crawl_date: str | None = None,
    security_findings: list[dict] | None = None,
    write_library_book: bool = True,
    capture_report: dict | None = None,
) -> PublishOutcome:
    """Write the full output contract to the configured destinations.

    Args:
        pages: Captured pages (must be non-empty).
        domain: Site domain (used for the default title fallback).
        source_url: Root URL of the source.
        provider: Provider identifier reported in the manifest.
        output_mode: ``"both"``, ``"library"`` or ``"local"``.
        local_dir: Project-local root (e.g. ``./docs.example.com-docs``).
        library_dir: Library root (e.g. ``~/.docharvest/docs/<domain>``).

    In the library the book copy is named ``docs.md`` (legacy-compatible
    latest dump); project-local captures get ``book.md``.
    """
    if not pages:
        raise ValueError("publish() requires at least one page")
    if output_mode not in ("both", "library", "local"):
        raise ValueError(f"Invalid output_mode: {output_mode!r}")

    crawl_date = crawl_date or utc_now_iso()
    ordered, relpaths = _resolve_page_relpaths(pages)
    site_title = derive_site_title(ordered, domain)
    outcome = PublishOutcome()

    targets: list[tuple[str, Path]] = []
    if output_mode in ("both", "local") and local_dir is not None:
        targets.append(("book.md", Path(local_dir)))
        outcome.local_path = Path(local_dir)
    if output_mode in ("both", "library") and library_dir is not None:
        targets.append(("docs.md", Path(library_dir)))
        outcome.library_path = Path(library_dir)

    # The book and the full manifest depend only on (pages, crawl context),
    # never on the destination root: build them once per capture.
    book_text = assemble_book(
        ordered,
        site_title=site_title,
        source_url=source_url,
        crawl_date=crawl_date,
        relpaths=relpaths,
    )
    full_manifest_text = build_full_manifest(
        ordered,
        site_title=site_title,
        source_url=source_url,
        provider=provider,
        crawl_date=crawl_date,
    )
    if capture_report is not None:
        notice = (
            "\n> Capture outcome: " + str(capture_report.get("status", "unknown"))
            + f"; {capture_report.get('captured', 0)} captured, "
            + f"{capture_report.get('failed', 0)} failed, "
            + f"{len(capture_report.get('retained_urls', []))} prior page(s) retained. "
            + "See capture-report.json for failure/removal details.\n"
        )
        book_text += notice
        full_manifest_text += notice
    outcome.book_text = book_text

    for book_name, root in targets:
        page_files, nbytes = write_page_tree(
            root, ordered, crawl_date=crawl_date, relpaths=relpaths
        )
        manifest_text = build_manifest(
            ordered,
            site_title=site_title,
            source_url=source_url,
            provider=provider,
            crawl_date=crawl_date,
            book_name=book_name,
            security_findings=security_findings,
            relpaths=relpaths,
        )
        if capture_report is not None:
            manifest_text += notice
        if book_name == "docs.md" and not write_library_book:
            book_file = root / book_name
        else:
            book_file = atomic_write_text(root / book_name, book_text)
        manifest_file = atomic_write_text(root / "llms.txt", manifest_text)
        full_manifest_file = atomic_write_text(root / "llms-full.txt", full_manifest_text)

        target_bytes = (
            nbytes
            + len(book_text.encode("utf-8"))
            + len(manifest_text.encode("utf-8"))
            + len(full_manifest_text.encode("utf-8"))
        )
        outcome.page_files.extend(page_files)
        outcome.bytes_written += target_bytes
        if book_name == "docs.md":
            outcome.library_bytes_written += target_bytes
        if outcome.book_file is None:
            outcome.book_file = book_file
        if outcome.manifest_file is None:
            outcome.manifest_file = manifest_file
        if outcome.full_manifest_file is None:
            outcome.full_manifest_file = full_manifest_file

    return outcome
