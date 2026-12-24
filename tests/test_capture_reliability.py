"""Regression evidence for complete, guarded and resumable public captures."""
from pathlib import Path

import pytest
import requests

from docharvest import api, engine
from docharvest.providers.generic import GenericProvider
from docharvest.storage import StorageManager

BODY = "# Content\n\nThis is a complete and meaningful article body with useful details and references."


def response(url, status=200, text="", **headers):
    r = requests.Response()
    r.url, r.status_code, r.encoding = url, status, "utf-8"
    r._content = text.encode()
    r.headers.update(headers)
    return r


class HTTP:
    """Injected deterministic transport; no real network."""
    def __init__(self, mapping):
        self.mapping = mapping
        self.calls = []
        self.headers = {}

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.mapping.get(url, response(url, 404))


def test_robots_and_redirect_fail_before_offsite_request():
    from docharvest.utils.crawl_policy import CrawlPolicyError, guarded_session
    root = "https://docs.example.test/"
    h = HTTP({
        root + "robots.txt": response(root + "robots.txt", text="User-agent: *\nDisallow: /private*\nAllow: /private/help$"),
        root + "jump": response(root + "jump", 302, Location="http://127.0.0.1/stolen"),
    })
    safe = guarded_session(root, h)
    with pytest.raises(CrawlPolicyError, match="robots"):
        safe.get(root + "private/data")
    assert safe.get(root + "private/help").status_code == 404
    with pytest.raises(CrawlPolicyError, match="site"):
        safe.get(root + "jump")
    assert all("127.0.0.1" not in url for url, _ in h.calls)
    assert all(url != root + "private/data" for url, _ in h.calls)
    assert sum(url.endswith("robots.txt") for url, _ in h.calls) == 1


def test_single_public_article_does_not_expand_blog_siblings(monkeypatch):
    seed = "https://news.example.test/blog/post-one"
    sibling = "https://news.example.test/blog/post-two"
    h = HTTP({seed: response(seed, text='<html><meta property="og:type" content="article"><article><h1>Post</h1><p>' + BODY + '</p></article></html>'),
              sibling: response(sibling, text='<article><h1>Other</h1><p>' + BODY + '</p></article>')})
    p = GenericProvider()
    monkeypatch.setattr(p, "discover_urls", lambda *_: {seed, sibling})
    r = engine.stream_download(seed, provider=p, session=h, workers=1)
    assert [page["url"] for page in r["pages"]] == [seed]
    assert all(url != sibling for url, _ in h.calls)


def test_partial_refresh_keeps_verified_previous_and_reports_failed_urls(tmp_path, monkeypatch):
    home = tmp_path / "lib"
    monkeypatch.setenv("DOCHARVEST_HOME", str(home))
    store = StorageManager(home)
    seed = "https://docs.example.test/"
    old, other = seed + "old", seed + "other"
    results = [
        {"pages": [{"url": old, "content": BODY}, {"url": other, "content": BODY + " Other."}], "provider": "generic", "discovered": 2, "failed": 0},
        {"pages": [{"url": old, "content": BODY + " Changed."}], "provider": "generic", "discovered": 2, "failed": 1, "failed_urls": [(other, "HTTP 503")]},
    ]
    monkeypatch.setattr(api, "_default_storage", lambda: store)
    monkeypatch.setattr(api, "_load_stream_download", lambda: lambda *_a, **_k: results.pop(0))
    opts = api.CaptureOptions(output_mode="library")
    api.capture(seed, opts)
    second = api.capture(seed, opts)
    assert second.partial
    assert second.pages_failed == 1 and second.failed_urls == ((other, "HTTP 503"),)
    assert second.pages_captured == 1
    assert second.pages_retained == 1
    assert "Other." in store.latest_path("docs.example.test").read_text()
    assert "Changed." not in store.latest_path("docs.example.test").read_text()
    assert second.library_path is None
    assert second.partial_path and second.partial_path.is_dir()
    assert "Changed." in (second.partial_path / "docs.md").read_text()
    assert "Other." in (second.partial_path / "docs.md").read_text()
    assert second.report_path and second.report_path.is_file()


def test_zero_page_batch_item_not_success(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "lib"))
    monkeypatch.setattr(api, "_load_stream_download", lambda: lambda *_a, **_k: {"pages": [], "provider": "generic", "discovered": 0, "failed": 0})
    batch = api.capture_many(["https://docs.example.test/"], api.CaptureOptions(output_mode="library"))
    assert batch.succeeded == 0
    assert batch.failed == 1


def test_long_challenge_rejected_and_public_security_article_accepted(monkeypatch):
    seed = "https://docs.example.test/"
    blocked, good = seed + "blocked", seed + "security"
    h = HTTP({
        seed: response(seed, text="<html><main>" + BODY + "</main></html>"),
        blocked: response(blocked, text="<html><title>Just a moment...</title><main>" + BODY * 300 + "</main></html>"),
        good: response(good, text="<html><title>Access denied errors</title><main><h1>Access denied errors</h1><p>" + BODY + "</p></main></html>"),
    })
    p = GenericProvider()
    monkeypatch.setattr(p, "discover_urls", lambda *_: {blocked, good})
    result = engine.stream_download(seed, provider=p, session=h, workers=1)
    assert [page["url"] for page in result["pages"]] == [good]
    assert result["failed_urls"] == [(blocked, "Anti-bot challenge / blocked")]


def test_previously_captured_disappeared_url_requires_explicit_gone(monkeypatch):
    seed = "https://docs.example.test/"
    gone, new = seed + "gone", seed + "new"
    h = HTTP({
        seed: response(seed, text="<html><main>" + BODY + "</main></html>"),
        gone: response(gone, 410),
        new: response(new, text="<html><main>" + BODY + "</main></html>"),
    })
    p = GenericProvider()
    monkeypatch.setattr(p, "discover_urls", lambda *_: {new})
    result = engine.stream_download(seed, provider=p, session=h, workers=1, previous_pages=(gone,))
    assert [page["url"] for page in result["pages"]] == [new]
    assert result["removed_urls"] == [gone]
    assert not result["failed_urls"]


def test_public_seed_that_resolves_private_is_rejected_before_network(monkeypatch):
    import socket
    from docharvest.utils.crawl_policy import CrawlPolicyError, guarded_session
    seed = "https://docs.example.test/"
    h = HTTP({})
    monkeypatch.setattr(socket, "getaddrinfo", lambda *a, **k: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("10.1.2.3", 443))])
    with pytest.raises(CrawlPolicyError, match="non-public"):
        guarded_session(seed, h, resolve_dns=True)
    assert h.calls == []


def test_robots_denial_prevents_page_requests():
    from docharvest.utils.crawl_policy import CrawlPolicyError, guarded_session
    seed = "https://docs.example.test/"
    h = HTTP({seed + "robots.txt": response(seed + "robots.txt", 403)})
    with pytest.raises(CrawlPolicyError, match="robots"):
        guarded_session(seed, h).get(seed)
    assert [url for url, _ in h.calls] == [seed + "robots.txt"]


def test_public_transport_never_uses_ambient_credentials_and_retries_only_transient(monkeypatch):
    from docharvest.utils.crawl_policy import guarded_session
    from urllib3.util.retry import Retry
    seed = "http://127.0.0.1/"
    attempts = []
    transport = requests.Session()
    transport.headers["Authorization"] = "ambient-secret"
    transport.headers["Cookie"] = "private-cookies"
    transport.cookies.set("private", "secret")
    transport.proxies["http"] = "http://credentials@proxy.invalid"
    transport.adapters["http://"].max_retries = Retry(total=2)
    transport.adapters["https://"].max_retries = Retry(total=2)

    def fetch(url, **kwargs):
        assert not transport.trust_env
        assert not transport.cookies
        assert not transport.proxies
        assert not any(k.lower() in ("cookie", "authorization") for k in transport.headers)
        assert not any(k.lower() in ("cookie", "authorization") for k in kwargs["headers"])
        assert transport.adapters["http://"].max_retries.total == 0
        attempts.append(url)
        if url.endswith("robots.txt"):
            return response(url, 404)
        if url.endswith("blocked"):
            return response(url, 403)
        if url.endswith("unavailable"):
            return response(url, 503)
        if url.endswith("rate"):
            return response(url, 429, **{"Retry-After": "60"})
        if attempts.count(url) == 1:
            return response(url, 502)
        return response(url, 200, BODY)

    monkeypatch.setattr(transport, "get", fetch)
    guard = guarded_session(seed, transport, resolve_dns=False)
    assert guard.get(seed + "transient").status_code == 200
    assert attempts.count(seed + "transient") == 2
    assert guard.get(seed + "blocked").status_code == 403
    assert guard.get(seed + "unavailable").status_code == 503
    assert attempts.count(seed + "blocked") == attempts.count(seed + "unavailable") == 1
    assert guard.get(seed + "rate").status_code == 429
    from docharvest.utils.crawl_policy import CrawlPolicyError
    with pytest.raises(CrawlPolicyError, match="rate limited"):
        guard.get(seed + "other")
    assert attempts.count(seed + "rate") == 1 and seed + "other" not in attempts


def test_legacy_diagnostic_obeys_seed_policy(tmp_path, monkeypatch):
    monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "lib"))
    monkeypatch.setattr(api, "_load_stream_download", lambda: lambda *_a, **_k: {"provider": "generic", "pages": []})
    # This legacy engine returns no discovery/error. The old diagnostic
    # would have made a raw request to this private address.
    called = []
    monkeypatch.setattr(requests.Session, "get", lambda self, url, **kwargs: called.append(url))
    result = api.capture("http://10.0.0.1/secret", api.CaptureOptions(output_mode="library"))
    assert result.partial and not result.pages_captured
    assert called == []


def test_whitespace_native_markdown_falls_back_to_readable_html(monkeypatch):
    from docharvest.providers.vitepress import VitePressProvider
    seed = "https://docs.example.test/"
    html = '<html><main class="VPContent"><article>' + BODY + "</article></main></html>"
    h = HTTP({
        seed: response(seed, text=html, **{"Content-Type": "text/html"}),
        seed + ".md": response(seed + ".md", text=" \n\t ", **{"Content-Type": "text/markdown"}),
    })
    p = VitePressProvider()
    monkeypatch.setattr(p, "discover_urls", lambda *_: {seed})
    result = engine.stream_download(seed, provider=p, session=h, workers=1)
    assert len(result["pages"]) == 1
    assert "meaningful article body" in result["pages"][0]["content"]
    assert not result["failed_urls"]
