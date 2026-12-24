"""The drawn-asset contract.

``brand/tokens.json`` is the source of truth for colour and type; it is generated
into the stylesheets (``scripts/sync-brand-tokens.mjs``) and into every drawn
asset (``scripts/build-brand-kit.mjs``):

    assets/logo.svg                        tile mark (README, avatars)
    assets/logo-icon.svg                   bare glyph
    docs/app/icon.svg                      website favicon (same tile mark)
    docs/public/assets/*.svg               the website's copies
    docs/public/assets/social-preview.svg  the GitHub social card
    brand/brand-kit.svg                    the identity board

The failure this file exists to prevent is specific and already happened: the
mark in the README was a hand-drawn cyan/indigo/emerald gradient with rounded
corners and a glow, while the website favicon carried the real zinc-and-amber
glyph. Two logos, one product. So the guards are:

* every asset is reproducible from the tokens (no hand-edited copies),
* no asset names a colour outside the token palette,
* the mark is the geometry in docs/brand/BRAND.md §3.2 - flat folded page and one harvest leaf.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
TOKENS = REPO / "brand" / "tokens.json"
GENERATOR = REPO / "scripts" / "build-brand-kit.mjs"

LOGO = REPO / "assets" / "logo.svg"
LOGO_ICON = REPO / "assets" / "logo-icon.svg"
FAVICON = REPO / "docs" / "app" / "icon.svg"
FRONTEND_MARK = REPO / "frontend" / "src" / "assets" / "brand-mark.svg"
PUBLIC = REPO / "docs" / "public" / "assets"
SOCIAL = PUBLIC / "social-preview.svg"
BRAND_KIT = REPO / "brand" / "brand-kit.svg"

GENERATED_ASSETS = [LOGO, LOGO_ICON, FAVICON, FRONTEND_MARK, PUBLIC / "logo.svg", PUBLIC / "logo-icon.svg", SOCIAL, BRAND_KIT, REPO / "assets" / "social-preview.svg"]

# The mark's geometry table (docs/brand/BRAND.md §3.2).
MARK_PAGE = 'd="M122 106H253L328 181V406H122Z"'
MARK_FOLD = 'd="M253 106V181H328"'
MARK_LEAF = 'd="M248 366L306 263L399 218L376 302Z"'
MARK_STEM = 'd="M248 366L355 277"'

HEX_RE = re.compile(r"#[0-9A-Fa-f]{6}")


def load_tokens() -> dict:
    return json.loads(TOKENS.read_text(encoding="utf-8"))


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


# --------------------------------------------------------------------------
# the assets exist and are generated
# --------------------------------------------------------------------------


@pytest.mark.parametrize("path", GENERATED_ASSETS, ids=lambda p: p.name)
def test_every_drawn_asset_exists(path: Path) -> None:
    assert path.exists(), f"{path.relative_to(REPO)} was never generated"


@pytest.mark.parametrize("path", GENERATED_ASSETS, ids=lambda p: p.name)
def test_every_drawn_asset_is_marked_generated(path: Path) -> None:
    assert "scripts/build-brand-kit.mjs" in read(path), (
        f"{path.relative_to(REPO)} does not say it came from the generator"
    )


def test_assets_are_reproducible_from_the_tokens() -> None:
    """`node scripts/build-brand-kit.mjs --check` is the authoritative drift test."""
    if shutil.which("node") is None:
        pytest.skip("node is unavailable, cannot regenerate")
    result = subprocess.run(
        ["node", str(GENERATOR), "--check"],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert result.returncode == 0, (
        "the drawn brand assets are stale - run `node scripts/build-brand-kit.mjs`\n"
        f"{result.stdout}{result.stderr}"
    )


def test_generator_rejects_and_repairs_crlf(tmp_path: Path) -> None:
    """A Windows line-ending conversion must not change generated SVG bytes."""
    if shutil.which("node") is None:
        pytest.skip("node is unavailable, cannot regenerate")
    files = [
        GENERATOR, TOKENS, REPO / "pyproject.toml", *GENERATED_ASSETS,
        REPO / "brand/social-preview.json", REPO / "assets/social-preview.png",
        REPO / "brand/brand-kit.png", PUBLIC / "og-sheet.png",
    ]
    for source in files:
        target = tmp_path / source.relative_to(REPO)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)

    # Use a non-raster-bound logo so the SVG comparison itself is tested.
    logo = tmp_path / LOGO.relative_to(REPO)
    original = logo.read_bytes()
    assert b"\r" not in original
    logo.write_bytes(original.replace(b"\n", b"\r\n"))
    command = ["node", str(tmp_path / GENERATOR.relative_to(REPO))]
    stale = subprocess.run(
        [*command, "--check"], capture_output=True, text=True, timeout=120,
    )
    assert stale.returncode != 0
    assert "assets/logo.svg STALE" in stale.stderr
    subprocess.run(command, check=True, capture_output=True, timeout=120)
    assert logo.read_bytes() == original
    subprocess.run([*command, "--check"], check=True, capture_output=True, timeout=120)


# --------------------------------------------------------------------------
# the mark is the mark
# --------------------------------------------------------------------------


@pytest.mark.parametrize("path", [LOGO, LOGO_ICON, FAVICON, FRONTEND_MARK, PUBLIC / "logo.svg", PUBLIC / "logo-icon.svg"], ids=lambda p: str(p.relative_to(REPO)))
def test_mark_uses_the_documented_geometry(path: Path) -> None:
    """The glyph in BRAND.md §3.2, not a redrawn approximation of it."""
    svg = read(path)
    assert MARK_PAGE in svg, f"{path.name}: folded page outline is inconsistent"
    assert MARK_FOLD in svg and MARK_STEM in svg, f"{path.name}: fold/stem missing"
    assert MARK_LEAF in svg, f"{path.name}: harvest leaf missing"


def test_the_two_marks_are_identical_across_surfaces() -> None:
    """Original product artwork remains identical in the README and archived web assets."""
    assert read(LOGO) == read(PUBLIC / "logo.svg")
    assert read(LOGO_ICON) == read(PUBLIC / "logo-icon.svg")
    assert read(LOGO) == read(FAVICON) == read(FRONTEND_MARK)


def test_favicon_and_desktop_share_the_canonical_tile() -> None:
    assert read(FAVICON) == read(LOGO) == read(FRONTEND_MARK)
    assert 'viewBox="0 0 512 512"' in read(FAVICON)


def test_the_bare_glyph_has_no_tile() -> None:
    """logo-icon.svg is the glyph alone; the tile belongs to logo.svg."""
    assert 'rx="104"' not in read(LOGO_ICON)


@pytest.mark.parametrize("path", GENERATED_ASSETS, ids=lambda p: p.name)
def test_no_asset_uses_a_gradient(path: Path) -> None:
    """The brand is flat. A gradient is the exact drift that produced two logos."""
    svg = read(path)
    assert "<linearGradient" not in svg, f"{path.name} reintroduced a gradient"
    assert "<radialGradient" not in svg, f"{path.name} reintroduced a gradient"
    assert "filter=" not in svg, f"{path.name} reintroduced a glow filter"


@pytest.mark.parametrize("path", GENERATED_ASSETS, ids=lambda p: p.name)
def test_no_asset_uses_a_colour_outside_the_palette(path: Path) -> None:
    tokens = load_tokens()
    allowed = {
        value.upper()
        for mode in tokens["primitives"].values()
        for name, value in mode.items()
        if name not in {"match-subtle"}  # rgba(), parsed by the generator, not a hex
    }
    offenders = sorted(
        {hexvalue.upper() for hexvalue in HEX_RE.findall(read(path))} - allowed
    )
    assert not offenders, (
        f"{path.relative_to(REPO)} uses colour(s) outside brand/tokens.json: "
        f"{', '.join(offenders)}"
    )


def test_the_leaf_is_the_only_accent_in_each_glyph_palette() -> None:
    tokens = load_tokens()
    svg = read(LOGO_ICON)
    for mode in ("dark", "light"):
        accent = tokens["primitives"][mode]["match"]
        accent_lines = [line for line in svg.splitlines() if accent in line]
        assert len(accent_lines) == 1, f"{mode}: accent should belong only to the leaf"
        assert MARK_LEAF in accent_lines[0]

# --------------------------------------------------------------------------
# the board and the card
# --------------------------------------------------------------------------


def test_brand_kit_is_a_nine_panel_sheet() -> None:
    """The identity board: a 3x3 grid on the bond, one idea per panel."""
    svg = read(BRAND_KIT)
    assert svg.startswith("<svg")
    assert 'viewBox="0 0 2400 1800"' in svg
    # Nine panels, numbered, each named.
    for number, title in [
        ("01", "mark"),
        ("02", "construction"),
        ("03", "surface"),
        ("04", "essence"),
        ("05", "colour"),
        ("06", "type"),
        ("07", "physical"),
        ("08", "image direction"),
        ("09", "system detail"),
    ]:
        assert f"{number} {title.upper()}" in svg, f"panel {number} ({title}) is missing"


def test_social_card_states_the_package_version() -> None:
    """The card is regenerated from pyproject, so it cannot advertise a dead version."""
    pyproject = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    version = re.search(r'^version\s*=\s*"([^"]+)"', pyproject, re.M)
    assert version, "pyproject.toml has no [project] version"
    assert f"v{version.group(1)}" in read(SOCIAL)


def test_social_card_is_the_documented_1280x640() -> None:
    assert 'viewBox="0 0 1280 640"' in read(SOCIAL)


def test_social_headline_clears_the_terminal_panel() -> None:
    """The claim sits left of the capture-contract diagram at 668px and must not run under it.

    The card is rendered by GitHub with whatever font is installed, so the
    headline is measured with a generous per-character advance rather than
    trusting Archivo's own metrics.
    """
    svg = read(SOCIAL)
    panel = re.search(
        r'<rect x="(\d+)" y="150" width="\d+" height="\d+" rx="\d+" fill="'
        + load_tokens()["primitives"]["dark"]["bond-2"]
        + r'"',
        svg,
    )
    assert panel, "the capture-contract panel is missing from the card"
    panel_left = int(panel.group(1))

    headline = [
        m
        for m in re.finditer(
            r'<text x="(\d+)" y="\d+" font-family="[^"]*sans[^"]*" font-size="(\d+)"'
            r' font-weight="700"[^>]*>(.*?)</text>',
            svg,
            re.S,
        )
        # The headline is the block of display type starting at x=64.
        if int(m.group(1)) == 64
    ]
    assert headline, "the card has no display headline"

    for match in headline:
        size, content = match.group(2), match.group(3)
        # ~0.62em per character is a wide upper bound for a bold grotesque.
        width = int(size) * 0.62 * len(re.sub(r"<[^>]+>", "", content))
        assert width <= panel_left - 64 - 24, (
            f"headline line {content!r} is ~{int(width)}px wide and runs under the "
            f"terminal panel at x={panel_left}"
        )


def test_browser_chrome_matches_both_canonical_backgrounds() -> None:
    layout = read(REPO / "docs" / "app" / "layout.tsx")
    provider = read(REPO / "docs" / "components" / "ThemeProvider.tsx")
    for mode in ("light", "dark"):
        shade = load_tokens()["primitives"][mode]["bond"]
        assert shade in layout and shade in provider, f"{mode} browser chrome differs from the page"
    assert "antialiased light" in layout
    assert "classList.toggle('light'" in provider and "classList.toggle('dark'" in provider


def test_social_raster_is_bound_to_generated_svg() -> None:
    import hashlib
    import struct
    info = json.loads((REPO / "brand" / "social-preview.json").read_text(encoding="utf-8"))
    assert info["source"] == "docs/public/assets/social-preview.svg"
    assert info["artifact"] == "docs/public/assets/og-sheet.png"
    source = (REPO / info["source"]).read_bytes()
    raster = (REPO / info["artifact"]).read_bytes()
    assert hashlib.sha256(source).hexdigest() == info["source_sha256"]
    assert hashlib.sha256(raster).hexdigest() == info["artifact_sha256"]
    assert raster[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack(">II", raster[16:24]) == (1280, 640) == (info["width"], info["height"])
    expected = {
        ("assets/social-preview.svg", "assets/social-preview.png"): (1280, 640),
        ("brand/brand-kit.svg", "brand/brand-kit.png"): (2400, 1800),
    }
    assert len(info["mirrors"]) == len(expected)
    for row in info["mirrors"]:
        source = (REPO / row["source"]).read_bytes()
        artifact = (REPO / row["artifact"]).read_bytes()
        assert hashlib.sha256(source).hexdigest() == row["source_sha256"]
        assert hashlib.sha256(artifact).hexdigest() == row["artifact_sha256"]
        assert artifact[:8] == raster[:8]
        assert struct.unpack(">II", artifact[16:24]) == expected[(row["source"], row["artifact"])]
    assert (REPO / "assets/social-preview.png").read_bytes() == raster


def test_local_design_notes_match_the_tokens_when_present() -> None:
    """DESIGN.md is gitignored (local notes), so only check it when it exists.

    Asserting on an untracked file makes a test pass in a working copy and fail
    in CI, which is the failure mode this file was written to prevent.
    """
    design = REPO / "DESIGN.md"
    if not design.exists():
        pytest.skip("DESIGN.md is gitignored local scratch; nothing to check")
    dark = load_tokens()["primitives"]["dark"]
    text = design.read_text(encoding="utf-8")
    for name in ("bond", "bond-2", "rule", "rule-strong", "ink", "ink-2", "ink-3", "match"):
        assert f'"{dark[name]}"' in text, (
            f"DESIGN.md no longer quotes --{name} ({dark[name]})"
        )
