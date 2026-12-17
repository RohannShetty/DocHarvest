"""
Markdown Splitter — Split large downloaded docs into AI-friendly chunks.

Splits on markdown headers (#) so chunks NEVER break mid-section or mid-code-block.
This is the exact logic that produced the 37 clean chunks from the 39 MB download.

The heading scanner is the single shared implementation: search indexing,
DocGraph extraction, the TUI page splitter, and injection screening all use
:func:`iter_markdown_sections` / :func:`blank_markdown_fences`, so a ``#``
inside a ``` or ~~~ fence never becomes a section boundary anywhere.
"""

import os
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class MarkdownSection:
    """One Markdown section, split on a real (non-fenced) heading."""

    level: int        # heading level 1-6; 0 for content before the first heading
    heading: str      # heading text without markers ("" for preamble)
    body: str         # section body without the heading line, stripped
    raw: str          # original section text including the heading line
    start: int        # character offset of the heading line in the source


_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*?)\s*$")


def _heading_positions(content: str):
    """Yield ``(offset, level, heading_text)`` for headings outside fences."""
    in_fence = False
    fence_char = ""
    fence_len = 0
    offset = 0
    for line in content.splitlines(keepends=True):
        stripped = line.strip()
        fence = _FENCE_OPEN_RE.match(stripped)
        if fence:
            marker = fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
        elif not in_fence:
            heading = _HEADING_RE.match(line.rstrip("\r\n"))
            if heading:
                yield offset, len(heading.group(1)), heading.group(2).strip()
        offset += len(line)


def iter_markdown_sections(content: str) -> list[MarkdownSection]:
    """Split *content* on headings that are outside code fences.

    Supports both ``` and ~~~ fences (with matching-length closers). The
    preamble before the first heading is returned as a level-0 section.
    """
    if not content:
        return []

    headings = list(_heading_positions(content))
    if not headings:
        if not content.strip():
            return []
        return [MarkdownSection(0, "", content.strip(), content, 0)]

    sections: list[MarkdownSection] = []
    first_start = headings[0][0]
    preamble = content[:first_start]
    if preamble.strip():
        sections.append(MarkdownSection(0, "", preamble.strip(), preamble, 0))

    for index, (start, level, heading) in enumerate(headings):
        end = headings[index + 1][0] if index + 1 < len(headings) else len(content)
        raw = content[start:end]
        newline = raw.find("\n")
        body = raw[newline + 1 :] if newline != -1 else ""
        sections.append(
            MarkdownSection(level, heading, body.strip(), raw, start)
        )
    return sections


def split_markdown_sections(content: str) -> list[str]:
    """Return raw section strings (heading line + body) for *content*."""
    return [section.raw for section in iter_markdown_sections(content)]


def parse_markdown_sections(
    content: str,
    *,
    levels: tuple[int, ...] = (1, 2),
    normalize_level: int = 2,
) -> list[tuple[str, str]]:
    """Return ``(heading_text, section_markdown)`` pairs for *levels*.

    Matches the historical ``SearchIndex._parse_sections`` shape: each section
    body is re-prefixed with a ``normalize_level`` heading so the caller gets a
    self-contained markdown block. The preamble (level 0) may have an empty
    heading. Empty content yields ``[("", "")]``.
    """
    if not content or not content.strip():
        return [("", "")]

    marker = "#" * normalize_level
    sections: list[tuple[str, str]] = []
    for section in iter_markdown_sections(content):
        if section.level == 0:
            sections.append(("", section.raw.strip()))
        elif section.level in levels:
            block = f"{marker} {section.heading}"
            if section.body:
                block = f"{block}\n\n{section.body}"
            sections.append((section.heading, block))

    return sections or [("", content)]


def blank_markdown_fences(text: str) -> str:
    """Replace fenced blocks with blank lines, preserving line numbers.

    Used by injection screening so prompts inside code samples are ignored
    without shifting the reported line numbers. Handles ``` and ~~~ fences.
    """
    if not text:
        return text
    out: list[str] = []
    in_fence = False
    fence_char = ""
    fence_len = 0
    for line in text.splitlines(keepends=True):
        fence = _FENCE_OPEN_RE.match(line.strip())
        if fence:
            marker = fence.group(1)
            if not in_fence:
                in_fence = True
                fence_char = marker[0]
                fence_len = len(marker)
            elif marker[0] == fence_char and len(marker) >= fence_len:
                in_fence = False
                fence_char = ""
                fence_len = 0
            out.append("\n" if line.endswith("\n") else "")
            continue
        out.append(("\n" if line.endswith("\n") else "") if in_fence else line)
    return "".join(out)


def _split_markdown_sections(content: str) -> list[str]:
    """Backwards-compatible alias for :func:`split_markdown_sections`."""
    return split_markdown_sections(content)


def split_markdown(input_path, output_dir=None, max_mb=1.0, progress_callback=None):
    """
    Split a markdown file into chunks on header boundaries.

    Respects markdown structure — splits on `#` headers so each chunk
    starts cleanly at a section boundary. Chunks are never cut mid-paragraph
    or mid-code-block.

    Args:
        input_path: Path to the combined markdown file
        output_dir: Directory to write chunks into (created if missing)
        max_mb: Maximum chunk size in megabytes (default 1.0)

    Returns:
        List of (filename, byte_size) tuples
    """
    if output_dir is None:
        base = os.path.splitext(os.fspath(input_path))[0]
        output_dir = f"{base}_chunks"
    os.makedirs(output_dir, exist_ok=True)

    # Read input
    with open(input_path, "r", encoding="utf-8") as f:
        content = f.read()

    max_bytes = int(max_mb * 1024 * 1024)

    # Split on markdown headers respecting code fences
    sections = _split_markdown_sections(content)
    chunks: list[str] = []
    parts: list[str] = []
    current_bytes = 0

    for section in sections:
        section_bytes = len(section.encode("utf-8"))

        # If adding this section would exceed the limit AND we already have content,
        # finish the current chunk and start a new one
        if current_bytes + section_bytes > max_bytes and parts:
            chunk = "".join(parts)
            if chunk.strip():
                chunks.append(chunk)
            parts = [section]
            current_bytes = section_bytes
        else:
            parts.append(section)
            current_bytes += section_bytes

    # Don't forget the last chunk
    chunk = "".join(parts)
    if chunk.strip():
        chunks.append(chunk)

    # Write chunks to disk
    results = []
    for i, chunk in enumerate(chunks, 1):
        filename = os.path.join(output_dir, f"doc_part_{i:02d}.md")
        with open(filename, "w", encoding="utf-8") as f:
            f.write(chunk)
        chunk_path = filename
        results.append((filename, len(chunk.encode("utf-8"))))
        if progress_callback:
            progress_callback({"phase": "chunk", "index": i, "total": len(chunks), "filename": os.path.basename(chunk_path)})

    return results


def split_file(input_path, output_dir=None, max_mb=1.0, quiet=False, progress_callback=None):
    """
    Convenience function — split with progress output.

    Args:
        input_path: Path to markdown file
        output_dir: Output directory (defaults to <input>_chunks/)
        max_mb: Max megabytes per chunk
        quiet: Suppress output

    Returns:
        List of (filename, byte_size) tuples
    """
    if not os.path.exists(input_path):
        raise FileNotFoundError(f"File not found: {input_path}")

    if output_dir is None:
        base = os.path.splitext(input_path)[0]
        output_dir = f"{base}_chunks"

    if not quiet:
        print(f"Reading {input_path}...")
        print(f"Splitting into chunks (max {max_mb} MB each)...")

    chunks = split_markdown(input_path, output_dir, max_mb, progress_callback=progress_callback)

    if not quiet:
        total_kb = 0
        for fn, sz in chunks:
            kb = sz / 1024
            total_kb += kb
            s = f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb:.0f} KB"
            print(f"  Created: {os.path.basename(fn):30s} {s:>10s}")

        print(f"\n  Done! {len(chunks)} chunks created ({total_kb:.0f} KB total)")

    return chunks


def extract_topic_context(content: str, topic: str | None = None, max_tokens: int = 4000) -> str:
    """Extract topic or section context bounded by a token budget without breaking code blocks.

    Args:
        content: Raw markdown text.
        topic: Optional section or keyword to filter.
        max_tokens: Approximate token budget (1 token ≈ 4 characters).

    Returns:
        Bounded, clean markdown string.
    """
    if not content:
        return ""

    max_chars = max(max_tokens * 4, 200)

    if not topic or not topic.strip():
        if len(content) <= max_chars:
            return content.strip()

    # Split on header boundaries respecting code fences
    sections = _split_markdown_sections(content)

    selected_sections: list[str] = []

    if topic and topic.strip():
        t_lower = topic.strip().lower()
        # Find matching sections
        matched_indices = []
        for idx, sec in enumerate(sections):
            first_line = sec.split("\n", 1)[0].lower()
            if t_lower in first_line:
                matched_indices.append(idx)
            elif t_lower in sec.lower():
                matched_indices.append(idx)

        if matched_indices:
            # Collect matching sections
            for idx in matched_indices:
                selected_sections.append(sections[idx])
        else:
            selected_sections = sections
    else:
        selected_sections = sections

    # Assemble sections under max_chars budget
    assembled: list[str] = []
    current_length = 0

    for sec in selected_sections:
        sec_len = len(sec)
        if current_length + sec_len <= max_chars:
            assembled.append(sec)
            current_length += sec_len + 1
        else:
            # If nothing added yet, try to include a safe prefix of this section
            if not assembled:
                truncated = sec[:max_chars]
                # Ensure we don't break mid-code-block (unclosed ``` or ~~~)
                in_fence = False
                fence_char = ""
                fence_len = 0
                open_offset = 0
                offset = 0
                for line in truncated.splitlines(keepends=True):
                    fence = _FENCE_OPEN_RE.match(line.strip())
                    if fence:
                        marker = fence.group(1)
                        if not in_fence:
                            in_fence = True
                            fence_char = marker[0]
                            fence_len = len(marker)
                            open_offset = offset
                        elif marker[0] == fence_char and len(marker) >= fence_len:
                            in_fence = False
                            fence_char = ""
                            fence_len = 0
                    offset += len(line)
                if in_fence and open_offset > 0:
                    truncated = truncated[:open_offset].rstrip()
                if truncated.strip():
                    assembled.append(truncated)
            break

    result = "\n".join(assembled).strip()
    return result

