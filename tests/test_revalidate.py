"""Spike 026: conditional revalidation for unchanged pages."""

from __future__ import annotations

from pathlib import Path

import pytest

import docharvest.engine as engine
from docharvest.output_contract import CapturedPage, write_page_tree
from docharvest.paths import library_root
from docharvest.providers.base import canonical_domain
from docharvest.providers.generic import GenericProvider
from docharvest.storage import domain_to_path_name

CHANGED_B = """<!DOCTYPE html>
<html><head><title>Page B</title></head>
<body><main><h1>Page B</h1>
<p>Beta content, second revision. The body changed between captures.</p>
</main></body></html>
"""


@pytest.fixture
def reval_env(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "library"))
    monkeypatch.setenv("DOCHARVEST_CHANGED_ONLY", "1")
    return tmp_path


def _capture(server):
    return engine.stream_download(
        server.url("/reval/"),
        max_pages=None,
        workers=2,
        provider=GenericProvider(),
        path_scope="/reval/",
    )


def _persist_pages(server, result) -> None:
    """Simulate the facade's page-tree write so a 304 has a body to resolve.

    The cache stores validators only; a revalidated page is served from
    ``docs/<domain>/pages/`` (frontmatter carries ``source_url``).
    """
    domain = canonical_domain(server.url("/reval/"))
    root = library_root() / "docs" / domain_to_path_name(domain)
    pages = [
        CapturedPage(
            url=p["url"],
            title=p.get("title") or "",
            content=p["content"],
        )
        for p in result["pages"]
    ]
    write_page_tree(root, pages, crawl_date="2026-01-01T00:00:00Z")


def test_unchanged_capture_sends_no_bodies(fixture_server, reval_env):
    first = _capture(fixture_server)
    _persist_pages(fixture_server, first)
    before = fixture_server.not_modified

    second = _capture(fixture_server)

    # index + a + b all revalidated with 304 (no body transfer).
    assert fixture_server.not_modified - before == 3
    assert [p["content"] for p in first["pages"]] == [
        p["content"] for p in second["pages"]
    ]
    cache = (
        Path(reval_env)
        / "library"
        / "cache"
        / "127.0.0.1"
        / "revalidate.json"
    )
    # The cache path is domain-keyed; the fixture host includes a port, so the
    # exact directory name comes from domain_to_path_name. Any revalidate.json
    # under cache/ is enough for this assertion.
    assert any(Path(reval_env, "library", "cache").rglob("revalidate.json"))


def test_changed_page_is_refetched(fixture_server, reval_env):
    first = _capture(fixture_server)
    _persist_pages(fixture_server, first)
    before = fixture_server.not_modified

    fixture_server.set_body("/reval/b.html", CHANGED_B)
    third = _capture(fixture_server)

    # index + a are still 304; b was re-fetched with a body.
    assert fixture_server.not_modified - before == 2
    by_url = {p["url"]: p["content"] for p in third["pages"]}
    b_content = next(v for k, v in by_url.items() if k.endswith("/reval/b.html"))
    a_content = next(v for k, v in by_url.items() if k.endswith("/reval/a.html"))
    assert "second revision" in b_content
    assert "Alpha content" in a_content


def test_disabled_by_default(fixture_server, tmp_path, monkeypatch):
    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "library"))
    monkeypatch.delenv("DOCHARVEST_CHANGED_ONLY", raising=False)
    before = fixture_server.not_modified

    _capture(fixture_server)
    _capture(fixture_server)

    assert fixture_server.not_modified == before
    assert not any(Path(tmp_path, "library", "cache").glob("**/revalidate.json"))


def test_cache_stores_validators_only(fixture_server, reval_env):
    """The cache must hold only etag/last_modified/content_hash — never bodies."""
    import json

    result = _capture(fixture_server)
    _persist_pages(fixture_server, result)

    cache_file = next(Path(reval_env, "library", "cache").rglob("revalidate.json"))
    entries = json.loads(cache_file.read_text(encoding="utf-8"))
    assert entries
    for entry in entries.values():
        assert set(entry) == {"etag", "last_modified", "content_hash"}
        assert len(entry["content_hash"]) == 64


def test_cache_removed_on_domain_delete_and_rename(tmp_path, monkeypatch):
    from docharvest.revalidate import cache_path, save_cache
    from docharvest.storage import StorageManager

    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "library"))
    sm = StorageManager()
    domain = "docs.example.com"
    sm.save_doc(domain=domain, content="# x", url="u", title="t", pages=1, provider="g")
    save_cache(domain, {"https://docs.example.com/": {"etag": '"x"'}})
    assert cache_path(domain).is_file()

    assert sm.rename_domain(domain, "new.example.com") is True
    assert not cache_path(domain).exists()
    assert cache_path("new.example.com").is_file()

    assert sm.delete_domain("new.example.com") is True
    assert not cache_path("new.example.com").exists()


def test_conditional_session_pops_consumed_responses_and_is_thread_safe(tmp_path, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor
    from docharvest.revalidate import ConditionalSession

    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "library"))
    urls = [f"https://docs.example.com/page-{i}" for i in range(20)]

    class FakeHttp:
        def get(self, url, **kwargs):
            class Resp:
                status_code = 200
                text = f"Body for {url}"
                headers = {"ETag": f'"{url}"'}

            return Resp()

    cs = ConditionalSession(FakeHttp(), {}, urls, domain="docs.example.com")

    def worker(u: str):
        r1 = cs.get(u)
        assert cs.revalidated_markdown(u) is None
        r2 = cs.get(u, timeout=20)
        assert r1 is r2

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, urls))

    # Non-recorded URL must never be retained either.
    cs.get("https://docs.example.com/sitemap.xml")

    assert cs.fetched == len(urls)
    assert cs._responses == {}


def test_facade_default_incremental_and_explicit_full_refresh(fixture_server, tmp_path, monkeypatch):
    from docharvest.api import CaptureOptions, capture
    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "library"))
    monkeypatch.delenv("DOCHARVEST_CHANGED_ONLY", raising=False)
    url = fixture_server.url("/reval/")
    opts = CaptureOptions(output_mode="library", path_scope=("/reval/",), workers=1)
    first = capture(url, opts)
    assert first.pages_captured == 3 and not first.partial
    before = fixture_server.not_modified
    second = capture(url, opts)
    assert second.pages_revalidated == 3
    assert fixture_server.not_modified - before == 3
    before = fixture_server.not_modified
    full = capture(url, CaptureOptions(output_mode="library", path_scope=("/reval/",), workers=1, full_refresh=True))
    assert full.pages_captured == 3 and full.pages_revalidated == 0
    assert fixture_server.not_modified == before
    fourth = capture(url, opts)
    assert fourth.pages_revalidated == 3
