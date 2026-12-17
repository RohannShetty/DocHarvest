"""Atomic file I/O and YAML frontmatter helpers (stdlib-only leaf module).

Zero imports from ``docharvest.*`` so storage, output contracts, search, export,
config, installers, and interfaces share one implementation without cycles.
"""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

__all__ = [
    "atomic_write_text",
    "frontmatter_value",
    "parse_frontmatter",
]

_FRONTMATTER_RE = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.DOTALL)


def atomic_write_text(path: str | Path, text: str) -> Path:
    """Write *text* to *path* atomically (temp file + ``os.replace``).

    The temp file is created in the destination's own directory so the final
    rename stays on one filesystem. On any failure the temp file is removed
    and the destination is left untouched.

    Args:
        path: Destination file path.
        text: Text to write (UTF-8, LF line endings preserved).

    Returns:
        The destination path.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, str(path))
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return path


def parse_frontmatter(text: str) -> tuple[str, str]:
    """Split a Markdown document into ``(frontmatter_block, body)``.

    Returns ``("", text)`` when no leading ``---`` frontmatter block exists.
    Handles both LF and CRLF line endings.
    """
    if not text:
        return "", ""
    match = _FRONTMATTER_RE.match(text)
    if not match:
        return "", text
    return match.group(1), text[match.end():]


def frontmatter_value(fm: str, key: str) -> str:
    """Return a scalar value for *key* from a frontmatter block, or ``""``.

    Surroundings quotes (double or single) are stripped and escaped ``\\"`` /
    ``\\\\`` sequences inside double-quoted scalars are unescaped.
    """
    if not fm:
        return ""
    match = re.search(rf"^{re.escape(key)}:\s*(.*)$", fm, re.MULTILINE)
    if not match:
        return ""
    value = match.group(1).strip()
    if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
        return value[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    if len(value) >= 2 and value.startswith("'") and value.endswith("'"):
        return value[1:-1]
    return value
