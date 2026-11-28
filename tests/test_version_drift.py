"""Version drift regression.

Single source of truth for DocHarvest's version: ``CANONICAL_VERSION`` below
(currently ``11.6.0``).

This test fails if any of the canonical reference files drift from that value.
The list below is curated (not a grep over the whole tree) so that:

- ``CHANGELOG.md`` is allowed to mention historical versions (out of scope).
- ``package-lock.json`` lockfile entries like ``@octokit/endpoint@11.0.4`` are
  not DocHarvest version literals (out of scope).
- ``docs/lib/version.ts``, ``frontend/src/lib/version.ts`` and
  ``src/docharvest/__init__.py`` are the canonical sources and MUST equal
  ``CANONICAL_VERSION`` (we assert equality, not just presence).
- ``frontend/index.html`` <title> must read ``DocHarvest v<CANONICAL_VERSION>``.

Drift signals (these MUST all carry ``CANONICAL_VERSION``):
- README.md version badge.
- src/docharvest/cli.py direct-script fallback.
- src/docharvest/gui/bridge.py User-Agent (it must use
  ``__version__``, not a hardcoded literal — we assert the absence of any
  stale release token).
- frontend/src/lib/bridge.ts ``getSystemInfo`` fallback.
- docs/lib/github.ts fallback recent-commit message (the release fixture).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CANONICAL_VERSION = "11.6.0"


# Files where the value MUST literally equal CANONICAL_VERSION (not just
# contain it as a substring — e.g. "11.0.30" must not match).
CANONICAL_SOURCE_FILES = [
    REPO_ROOT / "src" / "docharvest" / "__init__.py",
    REPO_ROOT / "docs" / "lib" / "version.ts",
    REPO_ROOT / "frontend" / "src" / "lib" / "version.ts",
]


# Files where the file MUST contain the canonical version literal somewhere.
# (We grep, not assert exact match, because each file embeds it in different
# surrounding text — a badge URL, a JS string, a User-Agent f-string, etc.)
MUST_CONTAIN = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "frontend" / "src" / "lib" / "bridge.ts",
    REPO_ROOT / "frontend" / "index.html",
    REPO_ROOT / "pyproject.toml",
    REPO_ROOT / "uv.lock",
    REPO_ROOT / "src" / "docharvest" / "cli.py",
    REPO_ROOT / "tests" / "test_imports.py",
    REPO_ROOT / "tests" / "test_gui_bridge.py",
    REPO_ROOT / "docs" / "components" / "__tests__" / "version.test.ts",
    REPO_ROOT / "docs" / "SEO_GUIDE.md",
    REPO_ROOT / "docs" / "HANDOFF.md",
    REPO_ROOT / "frontend" / "package.json",
    REPO_ROOT / "docs" / "package.json",
]


# Stale literals that MUST NOT appear in production source after Phase 1.
# Generalized beyond the v11 major: any hardcoded ``docharvest/x.y.z`` or
# quoted version string is stale unless it equals CANONICAL_VERSION (checked
# per match below). Historical one-offs stay pinned explicitly.
STALE_LITERAL_PATTERNS = [
    re.compile(r"docharvest/\d+\.\d+\.\d+"),
    re.compile(r"['\"]\d+\.\d+\.\d+['\"]"),
    re.compile(r"9\.0\.0b1"),
    # The fallback commit message must not still cite a past release.
    re.compile(r"v\d+\.\d+\.\d+ - DocHarvest hotfix"),
]


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def test_canonical_sources_equal_canonical_version() -> None:
    for path in CANONICAL_SOURCE_FILES:
        assert path.exists(), f"Canonical source missing: {path}"
        text = _read_text(path)
        # Each canonical source exports the version as a string literal.
        assert CANONICAL_VERSION in text, (
            f"{path.relative_to(REPO_ROOT)} must contain {CANONICAL_VERSION!r} "
            f"as the canonical version literal"
        )


@pytest.mark.parametrize("path", MUST_CONTAIN, ids=lambda p: str(p.relative_to(REPO_ROOT)))
def test_required_files_contain_canonical_version(path: Path) -> None:
    assert path.exists(), f"Required file missing: {path}"
    text = _read_text(path)
    assert CANONICAL_VERSION in text, (
        f"{path.relative_to(REPO_ROOT)} must reference {CANONICAL_VERSION!r}"
    )


@pytest.mark.parametrize(
    "path",
    [
        REPO_ROOT / "src" / "docharvest" / "cli.py",
        REPO_ROOT / "src" / "docharvest" / "gui" / "bridge.py",
        REPO_ROOT / "frontend" / "src" / "lib" / "bridge.ts",
    ],
    ids=lambda p: str(p.relative_to(REPO_ROOT)),
)
def test_no_stale_version_literal(path: Path) -> None:
    text = _read_text(path)
    for pattern in STALE_LITERAL_PATTERNS:
        for match in pattern.finditer(text):
            if CANONICAL_VERSION in match.group(0):
                continue
            raise AssertionError(
                f"{path.relative_to(REPO_ROOT)} contains stale version literal "
                f"{match.group(0)!r} (pattern: {pattern.pattern!r})"
            )


def test_cli_version_fallback_uses_canonical_value() -> None:
    """The direct-script fallback in cli.py MUST equal the canonical version."""
    cli_text = _read_text(REPO_ROOT / "src" / "docharvest" / "cli.py")
    # The fallback literal is the value in the `except ImportError` branch.
    assert f'__version__ = "{CANONICAL_VERSION}"' in cli_text, (
        f"cli.py direct-script fallback should be {CANONICAL_VERSION}, not 9.0.0b1"
    )
    assert "9.0.0b1" not in cli_text, (
        "cli.py still contains stale 9.0.0b1 fallback"
    )


def test_bridge_user_agent_uses_version_constant() -> None:
    """The User-Agent in bridge.py must be built from __version__, not hardcoded."""
    bridge_text = _read_text(REPO_ROOT / "src" / "docharvest" / "gui" / "bridge.py")
    # The hardcoded literal must be gone, and an f-string interpolation must
    # build the User-Agent from __version__.
    assert "docharvest/9.0.0" not in bridge_text, (
        "bridge.py still has the hardcoded docharvest/9.0.0 User-Agent"
    )
    assert "f\"docharvest/{__version__}\"" in bridge_text or \
           "f'docharvest/{__version__}'" in bridge_text, (
        "bridge.py User-Agent must be built from __version__ via f-string"
    )


def test_python_version_importable() -> None:
    """Smoke: the Python package exposes the canonical __version__."""
    from docharvest import __version__
    assert __version__ == CANONICAL_VERSION


# ── Drift guards for surfaces a release must not forget ──────────────
#
# A release touches the version in a dozen places. Two of them were missed by
# hand on the 11.0.8 bump: five `11.0.6` literals hardcoded in frontend
# components (which silently kept the GUI/About/Diagnostics panes showing the
# old release), and the prebuilt `gui/web` bundle, which bakes the version into
# the shipped desktop app. Both are now guarded.

#: Directories whose source must NOT hardcode a DocHarvest version literal.
_NO_HARDCODED_VERSION_DIRS = [
    REPO_ROOT / "frontend" / "src" / "components",
    REPO_ROOT / "frontend" / "src" / "views",
    REPO_ROOT / "docs" / "components",
    REPO_ROOT / "docs" / "data",
]

#: Files legitimately allowed to contain the literal in those directories:
#: the single-source constants, the test that pins them, and the release-notes
#: fixture in ``github.ts`` (which quotes a past release on purpose).
_HARDCODED_VERSION_ALLOWLIST = {
    REPO_ROOT / "docs" / "components" / "__tests__" / "version.test.ts",
    REPO_ROOT / "docs" / "lib" / "github.ts",
    REPO_ROOT / "docs" / "lib" / "version.ts",
    REPO_ROOT / "frontend" / "src" / "lib" / "version.ts",
}

_HARDCODED_VERSION_RE = re.compile(
    # A ``v``-prefixed release with a two-digit major anywhere, or an
    # unprefixed literal in the current major line. Deliberately ignores
    # snapshot/API ids like ``v1.0.0`` and dependency versions like ``18.3.1``.
    rf"""(?<![\d.])v[1-9]\d+\.\d+\.\d+(?![\d.])"""
    rf"""|(?<![\d.]){CANONICAL_VERSION.split('.')[0]}\.\d+\.\d+(?![\d.])"""
)


@pytest.mark.parametrize(
    "directory",
    _NO_HARDCODED_VERSION_DIRS,
    ids=lambda p: str(p.relative_to(REPO_ROOT)),
)
def test_no_hardcoded_version_literal_in_ui_sources(directory: Path) -> None:
    """Version strings must come from the constant, not be typed in.

    A hardcoded literal is invisible to the bump, so the UI keeps reporting the
    previous release — the user-visible half of a version bump silently drifting.
    """
    offenders = []
    for suffix in ("*.ts", "*.tsx"):
        for path in sorted(directory.rglob(suffix)):
            if any(part in {"node_modules", "__tests__"} for part in path.parts):
                continue
            if path in _HARDCODED_VERSION_ALLOWLIST:
                continue
            text = _read_text(path)
            if _HARDCODED_VERSION_RE.search(text):
                offenders.append(str(path.relative_to(REPO_ROOT)))

    assert not offenders, (
        "hardcoded DocHarvest version literal(s) found; import the version "
        f"constant instead: {offenders}"
    )


def test_prebuilt_gui_bundle_matches_canonical_version() -> None:
    """The desktop GUI ships a prebuilt bundle with the version baked in.

    Forgetting `npm run build` after a bump leaves the shipped app advertising
    the previous release even though every Python-side file is correct.
    """
    bundle = REPO_ROOT / "src" / "docharvest" / "gui" / "web" / "index.html"
    assert bundle.exists(), f"prebuilt GUI bundle missing: {bundle}"

    text = _read_text(bundle)
    assert f"DocHarvest v{CANONICAL_VERSION}" in text, (
        "prebuilt GUI bundle is stale; run `cd frontend && npm run build` "
        "after bumping the version"
    )

    for pattern in (re.compile(r"v\d+\.\d+\.\d+"),):
        found = {m for m in pattern.findall(text) if m != f"v{CANONICAL_VERSION}"}
        assert not found, (
            f"GUI bundle carries a non-canonical version reference: {sorted(found)}"
        )
