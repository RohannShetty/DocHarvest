from pathlib import Path
from threading import Event
from types import SimpleNamespace

from docharvest.gui.bridge import ApiBridge
from docharvest.storage import StorageManager
from docharvest.utils.crawl_policy import CrawlPolicyError


def result(tmp_path, pages=1, partial=False):
    output = tmp_path / "report.md"
    output.write_text("fixture")
    return SimpleNamespace(provider="generic", pages_captured=pages, skipped=0,
                           warnings=[], local_path=None, library_path=None, version_id=None,
                           book_file=None, manifest_file=None, report_path=output,
                           partial_path=tmp_path if partial else None, partial=partial,
                           pages_failed=1 if partial else 0, failed_urls=[("https://docs.example.com/missing", "404")] if partial else [])


def test_batch_status_scope_and_cancel(tmp_path, monkeypatch):
    bridge = ApiBridge(storage_manager=StorageManager(base_dir=tmp_path))
    entered, release = Event(), Event()
    calls = []
    def fake_capture(url, options, progress=None):
        calls.append(url)
        entered.set()
        assert release.wait(5)
        if options.cancel_check():
            raise RuntimeError("Capture cancelled")
        return result(tmp_path)
    monkeypatch.setattr("docharvest.gui.bridge.capture", fake_capture)
    started = bridge.start_batch(["https://docs.example.com/a", "https://docs.example.com/b"], {})
    assert started["success"], started
    assert entered.wait(5)
    job_id = started["job_id"]
    status = bridge.get_capture_status()
    assert status["job"]["id"] == job_id
    assert status["job"]["mode"] == "batch"
    assert status["worker_alive"]
    assert not bridge.start_capture("https://docs.example.com/c", {})["success"]
    assert not bridge.cancel_capture("stale-job")["success"]
    assert not bridge.clear_inactive_locks()["success"]
    seq = status["job"]["revision"]
    assert bridge.cancel_capture(job_id)["success"]
    assert bridge.get_capture_status(job_id, seq)["job"]["state"] == "cancelling"
    release.set()
    bridge._active_thread.join(5)
    finished = bridge.get_capture_status(job_id, seq, True)
    assert finished["job"]["state"] == "cancelled"
    assert not finished["worker_alive"]
    assert len(calls) == 1


def test_partial_and_zero_pages_remain_honest(tmp_path, monkeypatch):
    bridge = ApiBridge(storage_manager=StorageManager(base_dir=tmp_path))
    outcomes = iter([result(tmp_path, partial=True), result(tmp_path, pages=0)])
    monkeypatch.setattr("docharvest.gui.bridge.capture", lambda *args, **kwargs: next(outcomes))
    started = bridge.start_batch(["https://docs.example.com/a", "https://docs.example.com/b"], {})
    assert started["success"], started
    bridge._active_thread.join(5)
    job = bridge.get_capture_status()["job"]
    assert job["state"] == "partial"
    assert job["completed"] == 0
    assert [r["outcome"] for r in job["results"]] == ["partial", "failed"]
    first = job["results"][0]
    assert first["library_path"] is None
    assert first["partial_path"] == str(tmp_path)
    assert Path(first["report_path"]).is_file()
    assert first["failed_urls"]
    assert not bridge.start_capture("file:///etc/passwd", {})["success"]


def test_preflight_obeys_access_policy(monkeypatch):
    class Guard:
        def check(self, url):
            raise CrawlPolicyError("robots denies this path")
    monkeypatch.setattr("docharvest.gui.bridge.guarded_session", lambda *_: Guard())
    monkeypatch.setattr("docharvest.gui.bridge.detect_provider", lambda *_: (_ for _ in ()).throw(AssertionError("must not detect")))
    response = ApiBridge().detect("https://docs.example.com/private")
    assert not response["success"]
    assert "robots" in response["error"]


def test_retry_exact_source_and_original_options(tmp_path, monkeypatch):
    bridge = ApiBridge(storage_manager=StorageManager(base_dir=tmp_path))
    calls = []
    def fake(url, options, progress=None):
        calls.append((url, options))
        return result(tmp_path, partial=len(calls) == 1)
    monkeypatch.setattr("docharvest.gui.bridge.capture", fake)
    started = bridge.start_capture("https://docs.example.com/a", {"workers": 2, "path_scope": "/guide/, /api/", "site_versions": ["v1"], "max_pages": 17})
    bridge._active_thread.join(5)
    assert not bridge.retry_capture("wrong", 0)["success"]
    assert not bridge.retry_capture(started["job_id"], -1)["success"]
    retry = bridge.retry_capture(started["job_id"], 0)
    assert retry["success"], retry
    bridge._active_thread.join(5)
    assert retry["job_id"] != started["job_id"]
    assert calls[0][0] == calls[1][0]
    assert calls[0][1].path_scope == calls[1][1].path_scope == ("/guide/", "/api/")
    assert calls[0][1].site_versions == calls[1][1].site_versions == ("v1",)
    assert calls[0][1].workers == calls[1][1].workers == 2
    assert calls[0][1].max_pages == calls[1][1].max_pages == 17
    assert not bridge.retry_capture(retry["job_id"], 0)["success"]


def test_reader_missing_and_escaped_pages(tmp_path):
    library = tmp_path / "library"
    storage = StorageManager(base_dir=library)
    bridge = ApiBridge(storage_manager=storage)
    assert not bridge.get_library_doc("missing.example.com")["success"]
    domain = storage.domain_dir("docs.example.com")
    domain.mkdir(parents=True)
    outside = tmp_path / "outside.md"
    outside.write_text("private")
    try:
        (domain / "docs.md").symlink_to(outside)
    except OSError:
        import pytest
        pytest.skip("Symlinks unavailable on this platform")
    assert not bridge.get_library_doc("docs.example.com")["success"]
    (domain / "docs.md").unlink()
    (domain / "docs.md").write_text("safe")
    pages = domain / "pages"
    pages.mkdir()
    (pages / "bad.md").symlink_to(outside)
    assert not bridge.get_library_doc("docs.example.com")["success"]


def test_retry_rejected_while_worker_still_active(tmp_path, monkeypatch):
    bridge = ApiBridge(storage_manager=StorageManager(base_dir=tmp_path))
    entered, release = Event(), Event()

    def fake_capture(url, options, progress=None):
        entered.set()
        assert release.wait(5)
        return result(tmp_path, partial=True)

    monkeypatch.setattr("docharvest.gui.bridge.capture", fake_capture)
    started = bridge.start_capture("https://docs.example.com/a", {})
    try:
        assert started["success"] and entered.wait(5)
        assert not bridge.retry_capture(started["job_id"], 0)["success"]
        assert bridge.get_capture_status()["job"]["id"] == started["job_id"]
    finally:
        release.set()
        bridge._active_thread.join(5)
    assert bridge.get_capture_status()["job"]["state"] == "partial"


def test_successful_batch_runs_in_order(tmp_path, monkeypatch):
    bridge = ApiBridge(storage_manager=StorageManager(base_dir=tmp_path))
    urls = ["https://docs.example.com/a", "https://docs.example.com/b"]
    calls = []

    def fake_capture(url, options, progress=None):
        calls.append(url)
        return result(tmp_path)

    monkeypatch.setattr("docharvest.gui.bridge.capture", fake_capture)
    started = bridge.start_batch(urls, {"workers": 2})
    assert started["success"], started
    bridge._active_thread.join(5)
    status = bridge.get_capture_status(started["job_id"], include_history=True)
    assert not status["worker_alive"]
    assert calls == urls
    job = status["job"]
    assert job["state"] == "completed"
    assert job["completed"] == 2
    assert [r["outcome"] for r in job["results"]] == ["completed", "completed"]
