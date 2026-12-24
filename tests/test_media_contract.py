"""Screenshot integrity; not a substitute for witnessed packaged capture."""
from __future__ import annotations

import hashlib
import json
import re
import struct
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEGACY = re.compile(r"\b(?:capture_studio|document_library)\.png\b")
PRODUCT = re.compile(r"assets/product/([A-Za-z0-9_-]+\.png)\b")
HEX = re.compile(r"[0-9a-f]{64}")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_product_refs(paths: list[Path]) -> set[str]:
    names: set[str] = set()
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert not LEGACY.search(text), f"Legacy product photo referenced: {path}"
        names.update(PRODUCT.findall(text))
    return names


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True,
    ).stdout.strip()


def test_current_product_media_integrity() -> None:
    manifest = json.loads((ROOT / "docs/media-manifest.json").read_text(encoding="utf-8"))
    assert manifest["schema_version"] == 1
    assert manifest["status"] in {"unavailable", "captured"}
    shots = manifest["shots"]
    assert isinstance(shots, list)
    readme_refs = _read_product_refs([ROOT / "README.md"])
    site_files = [
        path for directory in ("app", "components", "data", "lib")
        for path in (ROOT / "docs" / directory).rglob("*")
        if path.suffix in {".ts", ".tsx", ".md", ".mdx", ".css", ".js", ".jsx"}
    ]
    site_refs = _read_product_refs(site_files)
    refs = readme_refs | site_refs
    for directory in (ROOT / "assets", ROOT / "docs/public/assets"):
        for name in ("capture_studio.png", "document_library.png"):
            assert not (directory / name).exists(), "Obsolete product image must not ship"

    def png_inventory(directory: Path) -> set[str]:
        return {
            path.relative_to(directory).as_posix()
            for path in directory.rglob("*")
            if path.is_file() and path.suffix.lower() == ".png"
        }

    canonical_files = png_inventory(ROOT / "assets/product")
    public_files = png_inventory(ROOT / "docs/public/assets/product")
    if manifest["status"] == "unavailable":
        assert not shots and not refs and not canonical_files and not public_files
        return

    assert shots
    assert re.fullmatch(r"[0-9a-f]{40}", manifest["product_source_commit"])
    assert HEX.fullmatch(manifest["package_sha256"])
    version = re.search(
        r'^version\s*=\s*"([^"]+)"', (ROOT / "pyproject.toml").read_text(encoding="utf-8"),
        re.MULTILINE,
    )
    assert version and manifest["version"] == version.group(1)
    assert manifest["capture_mode"] in {"native-desktop", "packaged-browser"}
    assert isinstance(manifest["capture_command"], str) and manifest["capture_command"].strip()
    assert isinstance(manifest["fixture_id"], str) and manifest["fixture_id"].strip()
    assert HEX.fullmatch(manifest["fixture_sha256"])
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", manifest["captured_at"])
    assert manifest["theme"] in {"light", "dark"}
    w, h, dpr = (manifest["viewport"][k] for k in ("width", "height", "dpr"))
    assert all(type(v) is int and v > 0 for v in (w, h, dpr))
    names: set[str] = set()
    for shot in shots:
        name = shot["name"]
        assert re.fullmatch(r"[A-Za-z0-9_-]+\.png", name) and name not in names
        assert isinstance(shot["screen"], str) and shot["screen"].strip()
        assert HEX.fullmatch(shot["sha256"])
        names.add(name)
        path = ROOT / "assets/product" / name
        raw = path.read_bytes()
        assert raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[12:16] == b"IHDR"
        assert struct.unpack(">II", raw[16:24]) == (w * dpr, h * dpr)
        assert _sha256(path) == shot["sha256"]
        assert _sha256(ROOT / "docs/public/assets/product" / name) == shot["sha256"]
    assert canonical_files == names == public_files
    assert refs <= names
    source_paths = ("frontend", "src/docharvest", "pyproject.toml")
    _git("merge-base", "--is-ancestor", manifest["product_source_commit"], "HEAD")
    assert not _git(
        "diff", "--name-only", manifest["product_source_commit"], "HEAD",
        "--", *source_paths,
    ), "Application changed since product media capture"
    assert not _git(
        "status", "--porcelain", "--untracked-files=all", "--", *source_paths,
    ), "Application working tree changed since capture"
