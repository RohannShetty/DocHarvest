"""Tests for pure leaf primitives (identity.py, io_utils.py) and WP-A1 invariants."""

from __future__ import annotations

import ast
from pathlib import Path
from unittest.mock import MagicMock

from docharvest import identity, io_utils
from docharvest.mcp import server as mcp_server
from docharvest.providers import base as provider_base
from docharvest.storage.manager import StorageManager, atomic_write_text as storage_atomic_write
from docharvest.utils import discovery

SRC_ROOT = Path(__file__).resolve().parents[1] / "src" / "docharvest"


def _docharvest_imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "docharvest" or alias.name.startswith("docharvest."):
                    found.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level > 0 or mod == "docharvest" or mod.startswith("docharvest."):
                found.append(f"level={node.level}:{mod}")
    return found


def test_leaf_modules_import_nothing_from_docharvest():
    assert _docharvest_imports(SRC_ROOT / "identity.py") == []
    assert _docharvest_imports(SRC_ROOT / "io_utils.py") == []


def test_legacy_reexports_preserve_function_identity():
    for name in (
        "normalize_url",
        "strip_www_prefix",
        "canonical_domain",
        "content_probe_url",
        "is_md_url",
        "same_domain",
    ):
        assert getattr(provider_base, name) is getattr(identity, name)

    assert discovery.normalize_url is identity.normalize_url
    assert discovery.content_probe_url is identity.content_probe_url
    assert discovery.is_md_url is identity.is_md_url
    assert storage_atomic_write is io_utils.atomic_write_text


def test_normalize_url_keeps_query_as_query_not_params():
    assert (
        identity.normalize_url("https://docs.example.com/api?page=2")
        == "https://docs.example.com/api?page=2"
    )
    assert (
        identity.normalize_url("https://docs.example.com/api/?page=2#sec")
        == "https://docs.example.com/api?page=2"
    )
    assert (
        identity.normalize_url("https://docs.example.com//api/guide.md")
        == "https://docs.example.com/api/guide"
    )


def test_is_md_url_case_insensitive():
    assert identity.is_md_url("https://example.com/page.md") is True
    assert identity.is_md_url("https://example.com/page.MD") is True
    assert identity.is_md_url("https://example.com/page.html") is False


def test_io_utils_atomic_write_and_frontmatter(tmp_path: Path):
    dest = tmp_path / "sub" / "page.md"
    io_utils.atomic_write_text(dest, "first")
    io_utils.atomic_write_text(dest, "second")
    assert dest.read_text(encoding="utf-8") == "second"
    assert [p.name for p in dest.parent.iterdir()] == ["page.md"]

    doc_lf = (
        "---\n"
        'source_url: "https://docs.example.com/a?x=1"\n'
        'title: "Quoted \\"Title\\"\\\\Path"\n'
        "---\n\n"
        "# Body\n"
    )
    fm, body = io_utils.parse_frontmatter(doc_lf)
    assert io_utils.frontmatter_value(fm, "source_url") == "https://docs.example.com/a?x=1"
    assert io_utils.frontmatter_value(fm, "title") == 'Quoted "Title"\\Path'
    assert body.strip() == "# Body"

    doc_crlf = "---\r\nsource_url: 'https://docs.example.com/b'\r\n---\r\nHello\r\n"
    fm2, body2 = io_utils.parse_frontmatter(doc_crlf)
    assert io_utils.frontmatter_value(fm2, "source_url") == "https://docs.example.com/b"
    assert body2 == "Hello\r\n"

    fm_none, body_none = io_utils.parse_frontmatter("# Plain markdown")
    assert fm_none == ""
    assert body_none == "# Plain markdown"


def test_storage_manager_domain_dir_and_alias(tmp_path: Path):
    storage = StorageManager(base_dir=tmp_path)
    assert storage.domain_dir("https://WWW.Docs.Example.com:443/api") == (
        tmp_path / "docs" / "docs.example.com"
    )
    assert storage._domain_dir("localhost:3000") == storage.domain_dir("localhost:3000")


def test_discover_from_llms_txt_strips_trailing_punctuation_from_bare_urls():
    session = MagicMock()
    resp = MagicMock()
    resp.status_code = 200
    resp.text = (
        "See https://docs.example.com/guide.\n"
        "Also check (https://docs.example.com/api),\n"
        "And https://docs.example.com/fn(x)!\n"
        "Quoted 'https://docs.example.com/auth';\n"
    )
    session.get.return_value = resp

    urls = discovery.discover_from_llms_txt("https://docs.example.com", session)
    assert "https://docs.example.com/guide" in urls
    assert "https://docs.example.com/api" in urls
    assert "https://docs.example.com/fn(x)" in urls
    assert "https://docs.example.com/auth" in urls


def test_mcp_page_title_and_domain_use_leaf_helpers(tmp_path: Path, monkeypatch):
    storage = StorageManager(base_dir=tmp_path)
    domain = "docs.example.com"
    page_path = storage.domain_dir(domain) / "pages" / "guide.md"
    page_path.parent.mkdir(parents=True, exist_ok=True)
    page_path.write_text(
        '---\nsource_url: "https://docs.example.com/guide"\ntitle: "Guide \\"Pro\\""\n---\n\nBody text.\n',
        encoding="utf-8",
    )
    monkeypatch.setattr(mcp_server, "_storage", storage)

    assert mcp_server._domain_from_url("HTTPS://WWW.DOCS.EXAMPLE.COM:443/x") == "docs.example.com"
    assert mcp_server._page_title_from_live(domain, "guide.md") == 'Guide "Pro"'
