"""Shell-lane tests — storage hardening (plan §5).

Atomic writes, corrupt-metadata recovery, registry consistency, per-domain
lockfile, rollback without version inflation. All on temp dirs.
"""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path

import pytest

from docharvest.storage import (
    StorageManager,
    VersionManager,
    VersioningError,
)
from docharvest.storage.manager import (
    DomainLock,
    LockHeldError,
    atomic_write_text,
)


@pytest.fixture
def sm(tmp_path):
    return StorageManager(base_dir=tmp_path)


def seed_domain(sm: StorageManager, domain: str = "test.com",
                content: str = "Content") -> None:
    sm.save_doc(domain=domain, content=content, url="https://x.com/",
                title="T", pages=1, provider="generic", new_pages=1,
                size_kb=0.1)


# ── Atomic writes ───────────────────────────────────────────────────────


class TestAtomicWrite:
    def test_writes_content(self, tmp_path):
        dest = tmp_path / "sub" / "file.md"
        atomic_write_text(dest, "hello")
        assert dest.read_text(encoding="utf-8") == "hello"

    def test_no_tmp_files_left_behind(self, tmp_path):
        dest = tmp_path / "file.md"
        for i in range(5):
            atomic_write_text(dest, f"v{i}")
        leftovers = [p for p in tmp_path.iterdir() if p.name != "file.md"]
        assert leftovers == []

    def test_failed_write_leaves_destination_untouched(
            self, tmp_path, monkeypatch):
        dest = tmp_path / "file.md"
        atomic_write_text(dest, "original")

        real_replace = os.replace

        def broken_replace(src, dst):
            raise OSError("disk on fire")

        monkeypatch.setattr(os, "replace", broken_replace)
        with pytest.raises(OSError):
            atomic_write_text(dest, "corrupted")
        monkeypatch.setattr(os, "replace", real_replace)

        assert dest.read_text(encoding="utf-8") == "original"
        leftovers = [p for p in tmp_path.iterdir() if p.name != "file.md"]
        assert leftovers == []  # temp file cleaned up

    def test_metadata_and_docs_written_atomically(self, sm):
        seed_domain(sm)
        # No stray temp files anywhere in the domain dir.
        strays = [p for p in sm._domain_dir("test.com").rglob("*")
                  if p.is_file() and ".tmp" in p.name]
        assert strays == []


# ── Corrupt metadata recovery ───────────────────────────────────────────


class TestCorruptMetadataRecovery:
    def test_corrupt_metadata_rebuilt_from_version_files(self, sm):
        seed_domain(sm, content="V1")
        vm = VersionManager(sm)
        sm.latest_path("test.com").write_text("V2", encoding="utf-8")
        vm.snapshot("test.com")                       # v1.0.1
        sm.latest_path("test.com").write_text("V3", encoding="utf-8")
        vm.snapshot("test.com")                       # v1.0.2

        # Corrupt the registry.
        sm.metadata_path("test.com").write_text("{not json!!", encoding="utf-8")

        meta = sm.get_metadata("test.com")
        assert meta is not None
        # NEVER reset to 1.0.0 when history exists on disk.
        assert meta["latest_version"] == "v1.0.2"
        versions = {v["version"] for v in meta["versions"]}
        assert {"v1.0.0", "v1.0.1", "v1.0.2"} <= versions
        assert meta["rebuilt_from_disk"] is True

    def test_rebuild_persists_self_healed_metadata(self, sm):
        seed_domain(sm)
        VersionManager(sm).snapshot("test.com")
        sm.metadata_path("test.com").write_text("garbage", encoding="utf-8")

        meta = sm.get_metadata("test.com")
        # Self-healed: readable again from disk.
        healed = json.loads(
            sm.metadata_path("test.com").read_text(encoding="utf-8"))
        assert healed["latest_version"] == meta["latest_version"]

    def test_truncated_json_counts_as_corrupt(self, sm):
        seed_domain(sm)
        VersionManager(sm).snapshot("test.com")
        raw = sm.metadata_path("test.com").read_text(encoding="utf-8")
        sm.metadata_path("test.com").write_text(raw[: len(raw) // 2],
                                                encoding="utf-8")
        meta = sm.get_metadata("test.com")
        assert meta["latest_version"] == "v1.0.0"

    def test_missing_metadata_with_history_on_disk_is_rebuilt(self, sm):
        seed_domain(sm)
        VersionManager(sm).snapshot("test.com")
        os.unlink(sm.metadata_path("test.com"))

        meta = sm.rebuild_metadata("test.com")
        assert meta["latest_version"] == "v1.0.0"

    def test_unknown_domain_still_returns_none(self, sm):
        assert sm.get_metadata("ghost.com") is None
        assert sm.rebuild_metadata("ghost.com") is None

    def test_save_doc_preserves_latest_version_after_rebuild(self, sm):
        seed_domain(sm)
        vm = VersionManager(sm)
        # Changed content creates v1.0.1; identical re-snapshots collapse.
        sm.latest_path("test.com").write_text("Changed", encoding="utf-8")
        vm.snapshot("test.com")  # v1.0.1
        sm.metadata_path("test.com").write_text("###", encoding="utf-8")

        sm.save_doc(
            domain="test.com",
            content="New",
            url="u",
            title="T",
            pages=2,
            provider="generic",
            new_pages=2,
            size_kb=0.2,
        )
        meta = sm.get_metadata("test.com")
        assert meta["latest_version"] != "1.0.0"
        assert meta["latest_version"].startswith("v1.0.1")


# ── Registry consistency ────────────────────────────────────────────────


class TestReconcileVersions:
    def test_adopts_stray_version_files(self, sm):
        seed_domain(sm)
        vdir = sm.versions_dir("test.com")
        vdir.mkdir(parents=True, exist_ok=True)
        (vdir / "v1.0.9.md").write_text("stray", encoding="utf-8")

        report = sm.reconcile_versions("test.com")
        assert "v1.0.9" in report["adopted"]
        meta = sm.get_metadata("test.com")
        assert any(v["version"] == "v1.0.9" for v in meta["versions"])
        assert meta["latest_version"] == "v1.0.9"  # highest wins

    def test_drops_dangling_entries(self, sm):
        seed_domain(sm)
        vm = VersionManager(sm)
        sm.latest_path("test.com").write_text("Changed", encoding="utf-8")
        vm.snapshot("test.com")  # v1.0.1
        os.unlink(sm.versions_dir("test.com") / "v1.0.1.md")

        report = sm.reconcile_versions("test.com")
        assert "v1.0.1" in report["dropped"]
        meta = sm.get_metadata("test.com")
        assert all(v["version"] != "v1.0.1" for v in meta["versions"])

    def test_exactly_one_latest_after_reconcile(self, sm):
        seed_domain(sm)
        vm = VersionManager(sm)
        vm.snapshot("test.com")
        meta = sm.get_metadata("test.com")
        for v in meta["versions"]:
            v["is_latest"] = True  # corrupt the flags
        sm._write_metadata("test.com", meta)

        sm.reconcile_versions("test.com")
        meta = sm.get_metadata("test.com")
        latest = [v for v in meta["versions"] if v["is_latest"]]
        assert len(latest) == 1
        assert latest[0]["version"] == meta["latest_version"]

    def test_snapshot_after_manual_file_loss_never_overwrites(self, sm):
        seed_domain(sm)
        vm = VersionManager(sm)
        sm.latest_path("test.com").write_text("Changed", encoding="utf-8")
        vm.snapshot("test.com")  # v1.0.1
        # Simulate a lost registry pointing at an older version while disk
        # already has v1.0.1 holding the changed content.
        meta = sm.get_metadata("test.com")
        meta["latest_version"] = "1.0.0"
        sm._write_metadata("test.com", meta)

        version = vm.snapshot("test.com")
        # The existing snapshot file is never overwritten; the desynced
        # pointer simply yields the next free version.
        assert version == "v1.0.2"
        assert (sm.versions_dir("test.com") / "v1.0.1.md").exists()
        assert (sm.versions_dir("test.com") / "v1.0.2.md").exists()
        assert sm.get_metadata("test.com")["latest_version"] == "v1.0.2"


# ── Per-domain lockfile ─────────────────────────────────────────────────


class TestDomainLock:
    def test_acquire_and_release(self, sm):
        lock = sm.domain_lock("test.com")
        with lock as acquired:
            assert acquired.path.exists()
        assert not acquired.path.exists()

    def test_second_lock_raises(self, sm):
        with sm.domain_lock("test.com"):
            with pytest.raises(LockHeldError, match="test.com"):
                sm.domain_lock("test.com").acquire()

    def test_stale_lock_is_stolen(self, sm):
        stale = sm.domain_lock("test.com")
        stale.acquire()
        # Backdate the lock file so it looks abandoned (default threshold
        # is 15 minutes).
        past = time.time() - 3600
        os.utime(stale.path, (past, past))

        fresh = sm.domain_lock("test.com")
        fresh.acquire()  # must not raise
        try:
            assert fresh.path.exists()
        finally:
            fresh.release()

    def test_release_idempotent(self, sm):
        lock = sm.domain_lock("test.com")
        lock.acquire()
        lock.release()
        lock.release()  # no error

    def test_lock_records_pid(self, sm):
        with sm.domain_lock("test.com") as lock:
            payload = lock.path.read_text(encoding="utf-8")
            assert f"pid={os.getpid()}" in payload

    def test_lock_records_canonical_domain_for_port_qualified_host(self, sm):
        """The sanitized lock filename must still report the canonical domain."""
        with sm.domain_lock("localhost:3000"):
            locks = sm.list_active_locks()
            assert [entry["domain"] for entry in locks] == ["localhost:3000"]
            assert (sm.locks_dir() / "localhost_3000.lock").is_file()


class TestDomainLockContention:
    """O_EXCL is the arbiter: simultaneous acquires must yield one holder."""

    def test_contending_acquires_one_wins(self, sm):
        lock_a = sm.domain_lock("race.com")
        lock_b = sm.domain_lock("race.com")
        barrier = threading.Barrier(2)
        results: list[tuple[str, DomainLock]] = []

        def worker(lock: DomainLock) -> None:
            barrier.wait()
            try:
                lock.acquire()
                results.append(("ok", lock))
            except LockHeldError:
                results.append(("held", lock))

        t1 = threading.Thread(target=worker, args=(lock_a,))
        t2 = threading.Thread(target=worker, args=(lock_b,))
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        winners = [r for r in results if r[0] == "ok"]
        held = [r for r in results if r[0] == "held"]
        assert len(winners) == 1 and len(held) == 1

        winners[0][1].release()
        # After the winner releases, the loser must be able to acquire.
        held[0][1].acquire()
        held[0][1].release()

    def test_lock_storm_serializes(self, sm):
        n_threads = 8
        attempts = 25
        barrier = threading.Barrier(n_threads)
        counter = threading.Lock()
        acquires = 0
        held = 0
        errors: list[Exception] = []

        def worker() -> None:
            nonlocal acquires, held
            barrier.wait()
            for _ in range(attempts):
                try:
                    lock = sm.domain_lock("storm.com")
                    lock.acquire()
                    with counter:
                        acquires += 1
                    lock.release()
                except LockHeldError:
                    with counter:
                        held += 1
                except Exception as exc:  # noqa: BLE001 - surface unexpected failures
                    errors.append(exc)

        threads = [threading.Thread(target=worker) for _ in range(n_threads)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert not errors, f"unexpected exceptions during lock storm: {errors}"
        assert acquires + held == n_threads * attempts, (acquires, held)
        # Every attempt either acquired or was correctly refused; the lock is clean.
        assert not sm.domain_lock("storm.com").path.exists()


# ── Rollback without version inflation ──────────────────────────────────


class TestRollbackNoInflation:
    def test_rollback_to_same_content_creates_no_new_version(self, sm):
        seed_domain(sm, content="Same")
        vm = VersionManager(sm)
        vm.snapshot("test.com")            # no-op: identical to v1.0.0
        before = set(p.name for p in
                     sm.versions_dir("test.com").iterdir())
        assert before == {"v1.0.0.md"}

        result = vm.rollback("test.com", "1.0.0")
        assert result == "v1.0.0"

        after = set(p.name for p in sm.versions_dir("test.com").iterdir())
        assert after == before  # no inflation
        meta = sm.get_metadata("test.com")
        assert meta["latest_version"] == "v1.0.0"

    def test_rollback_to_different_content_takes_one_safety_snapshot(self, sm):
        seed_domain(sm, content="V1")
        vm = VersionManager(sm)
        sm.latest_path("test.com").write_text("V2", encoding="utf-8")
        vm.snapshot("test.com")  # v1.0.1
        # Unsaved change that no snapshot holds — the pre-rollback state
        # must be safety-snapshotted exactly once.
        sm.latest_path("test.com").write_text("V3-unsaved", encoding="utf-8")

        vm.rollback("test.com", "1.0.0")
        files = sorted(p.name for p in sm.versions_dir("test.com").iterdir())
        assert files == ["v1.0.0.md", "v1.0.1.md", "v1.0.2.md"]
        assert (
            sm.versions_dir("test.com") / "v1.0.2.md"
        ).read_text(encoding="utf-8") == "V3-unsaved"
        # Exactly ONE safety snapshot, and repeated rollbacks don't add more.
        vm.rollback("test.com", "1.0.0")
        files_again = sorted(p.name for p in sm.versions_dir("test.com").iterdir())
        assert files_again == files

    def test_rollback_updates_latest_pointer(self, sm):
        seed_domain(sm, content="V1")
        vm = VersionManager(sm)
        sm.latest_path("test.com").write_text("V2", encoding="utf-8")
        vm.snapshot("test.com")  # v1.0.1
        vm.rollback("test.com", "1.0.0")

        meta = sm.get_metadata("test.com")
        assert meta["latest_version"] == "v1.0.0"
        assert sm.load_doc("test.com") == "V1"

    def test_rollback_missing_version_raises(self, sm):
        seed_domain(sm)
        with pytest.raises(VersioningError, match="not found"):
            VersionManager(sm).rollback("test.com", "99.0.0")


# ── Base-dir env override ───────────────────────────────────────────────


class TestBaseDirEnvOverride:
    def test_env_var_overrides_default_base(self, tmp_path, monkeypatch):
        monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path))
        manager = StorageManager()
        assert manager.base == tmp_path.resolve()

    def test_explicit_base_beats_env(self, tmp_path, monkeypatch):
        monkeypatch.setenv("DOCHARVEST_HOME",
                           str(tmp_path / "env"))
        manager = StorageManager(base_dir=tmp_path / "explicit")
        assert manager.base == (tmp_path / "explicit").resolve()

    def test_no_env_falls_back_to_home(self, monkeypatch):
        monkeypatch.delenv("DOCHARVEST_HOME", raising=False)
        manager = StorageManager()
        assert manager.base == Path.home() / ".docharvest"

# ── Windows liveness tri-state (plan 017) ─────────────────────────────


@pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows-only path")
class TestWindowsProcessState:
    def _patch_kernel32(self, monkeypatch, fake):
        import ctypes

        monkeypatch.setattr(ctypes, "windll", type("W", (), {"kernel32": fake})())

    def test_access_denied_means_running(self, monkeypatch):
        from docharvest.storage.manager import _process_state, is_process_running

        self._patch_kernel32(
            monkeypatch,
            type(
                "K",
                (),
                {"OpenProcess": staticmethod(lambda *a, **k: 0), "GetLastError": staticmethod(lambda: 5)},
            )(),
        )
        assert _process_state(1234) == "running"
        assert is_process_running(1234) is True

    def test_invalid_parameter_means_not_running(self, monkeypatch):
        from docharvest.storage.manager import _process_state, is_process_running

        self._patch_kernel32(
            monkeypatch,
            type(
                "K",
                (),
                {"OpenProcess": staticmethod(lambda *a, **k: 0), "GetLastError": staticmethod(lambda: 87)},
            )(),
        )
        assert _process_state(1234) == "not_running"
        assert is_process_running(1234) is False

    def test_exit_code_query_failure_means_running(self, monkeypatch):
        from docharvest.storage.manager import _process_state

        self._patch_kernel32(
            monkeypatch,
            type(
                "K",
                (),
                {
                    "OpenProcess": staticmethod(lambda *a, **k: 1),
                    "GetExitCodeProcess": staticmethod(lambda *a, **k: 0),
                    "CloseHandle": staticmethod(lambda h: None),
                },
            )(),
        )
        assert _process_state(1234) == "running"

    def test_probe_exception_means_unknown_and_alive(self, monkeypatch):
        from docharvest.storage.manager import _process_state, is_process_running

        def boom(*a, **k):
            raise OSError("probe failed")

        self._patch_kernel32(
            monkeypatch,
            type("K", (), {"OpenProcess": staticmethod(boom)})(),
        )
        assert _process_state(1234) == "unknown"
        assert is_process_running(1234) is True
