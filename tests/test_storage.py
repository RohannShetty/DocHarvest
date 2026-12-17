"""Tests for storage system — StorageManager and VersionManager.

All tests use temporary directories, never touching ~/.docharvest.
"""

import json
import tempfile
from pathlib import Path

import pytest

from docharvest.storage import StorageManager, VersionManager, VersioningError


# ════════════════════════════════════════════════════════════════
#  STORAGE MANAGER
# ════════════════════════════════════════════════════════════════

class TestStorageManagerInit:
    """Tests for StorageManager initialization."""

    def test_custom_base_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert sm.base == Path(tmp).resolve()

    def test_base_is_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert isinstance(sm.base, Path)

    def test_domain_dir_structure(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            ddir = sm._domain_dir("example.com")
            assert ddir == Path(tmp).resolve() / "docs" / "example.com"

    def test_metadata_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert sm.metadata_path("test.com") == Path(tmp).resolve() / "docs" / "test.com" / "metadata.json"

    def test_latest_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert sm.latest_path("test.com") == Path(tmp).resolve() / "docs" / "test.com" / "docs.md"

    def test_versions_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert sm.versions_dir("test.com") == Path(tmp).resolve() / "docs" / "test.com" / "versions"

    def test_chunks_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert sm.chunks_dir("test.com") == Path(tmp).resolve() / "docs" / "test.com" / "chunks"


class TestStorageManagerSaveAndLoad:
    """Tests for save_doc and load_doc."""

    @pytest.fixture
    def sm(self):
        with tempfile.TemporaryDirectory() as tmp:
            yield StorageManager(base_dir=tmp)

    def test_save_creates_docs_md(self, sm):
        sm.save_doc(
            domain="test.com",
            content="# Hello World\n\nTest content.",
            url="https://test.com/",
            title="Test Docs",
            pages=5,
            provider="gitbook",
            new_pages=5,
            size_kb=1.5,
        )
        path = sm.latest_path("test.com")
        assert path.exists()
        assert path.read_text(encoding="utf-8") == "# Hello World\n\nTest content."

    def test_load_returns_content(self, sm):
        sm.save_doc(
            domain="test.com",
            content="# Docs\n\nBody text.",
            url="https://test.com/",
            title="Docs",
            pages=3,
            provider="generic",
            new_pages=3,
            size_kb=0.5,
        )
        content = sm.load_doc("test.com")
        assert content is not None
        assert "# Docs" in content
        assert "Body text." in content

    def test_load_nonexistent_returns_none(self, sm):
        content = sm.load_doc("nonexistent.example.com")
        assert content is None

    def test_save_creates_metadata(self, sm):
        sm.save_doc(
            domain="test.com",
            content="# Test",
            url="https://test.com/",
            title="Test",
            pages=3,
            provider="gitbook",
            new_pages=3,
            size_kb=0.5,
        )
        meta = sm.get_metadata("test.com")
        assert meta is not None
        assert meta["domain"] == "test.com"
        assert meta["url"] == "https://test.com/"
        assert meta["title"] == "Test"
        assert meta["provider"] == "gitbook"
        assert meta["total_pages"] == 3
        assert meta["total_size_kb"] == 0.5

    def test_save_creates_first_version(self, sm):
        sm.save_doc(
            domain="test.com",
            content="Content",
            url="https://test.com/",
            title="Test",
            pages=1,
            provider="generic",
            new_pages=1,
            size_kb=0.1,
        )
        meta = sm.get_metadata("test.com")
        assert meta["latest_version"] == "v1.0.0"
        assert len(meta["versions"]) == 1
        assert meta["versions"][0]["version"] == "v1.0.0"
        assert meta["versions"][0]["is_latest"] is True
        # The initial capture is materialized as a real snapshot, not virtual.
        v1 = sm.versions_dir("test.com") / "v1.0.0.md"
        assert v1.is_file()
        assert v1.read_text(encoding="utf-8") == "Content"
        assert sm.load_doc_version("test.com", "1.0.0") == "Content"

    def test_save_creates_update_history(self, sm):
        sm.save_doc(
            domain="test.com",
            content="Content",
            url="https://test.com/",
            title="Test",
            pages=1,
            provider="generic",
            new_pages=1,
            size_kb=0.1,
        )
        meta = sm.get_metadata("test.com")
        assert len(meta["update_history"]) == 1
        assert meta["update_history"][0]["new_pages"] == 1

    def test_save_updates_existing(self, sm):
        sm.save_doc(domain="test.com", content="V1", url="u", title="T",
                     pages=1, provider="generic", new_pages=1, size_kb=0.1)
        sm.save_doc(domain="test.com", content="V2", url="u", title="T",
                     pages=2, provider="generic", new_pages=1, size_kb=0.2)
        meta = sm.get_metadata("test.com")
        assert meta["total_pages"] == 2
        assert meta["total_size_kb"] == 0.2
        assert len(meta["update_history"]) == 2

    def test_save_preserves_first_scraped(self, sm):
        sm.save_doc(domain="test.com", content="V1", url="u", title="T",
                     pages=1, provider="generic", new_pages=1, size_kb=0.1)
        meta1 = sm.get_metadata("test.com")
        first_scraped = meta1["first_scraped"]
        sm.save_doc(domain="test.com", content="V2", url="u", title="T",
                     pages=2, provider="generic", new_pages=1, size_kb=0.2)
        meta2 = sm.get_metadata("test.com")
        assert meta2["first_scraped"] == first_scraped


class TestStorageManagerDomainHelpers:
    """Tests for domain_exists, ensure_domain_dir, list_domains."""

    @pytest.fixture
    def sm(self):
        with tempfile.TemporaryDirectory() as tmp:
            yield StorageManager(base_dir=tmp)

    def test_domain_exists_false_initially(self, sm):
        assert sm.domain_exists("test.com") is False

    def test_domain_exists_true_after_save(self, sm):
        sm.save_doc(domain="test.com", content="Content", url="u", title="T",
                     pages=1, provider="generic", new_pages=1, size_kb=0.1)
        assert sm.domain_exists("test.com") is True

    def test_ensure_domain_dir_creates_directory(self, sm):
        ddir = sm.ensure_domain_dir("test.com")
        assert ddir.exists()
        assert ddir.is_dir()

    def test_ensure_domain_dir_idempotent(self, sm):
        ddir1 = sm.ensure_domain_dir("test.com")
        ddir2 = sm.ensure_domain_dir("test.com")
        assert ddir1 == ddir2

    def test_list_domains_empty(self, sm):
        domains = sm.list_domains()
        assert isinstance(domains, list)
        assert len(domains) == 0

    def test_list_domains_after_saves(self, sm):
        sm.save_doc(domain="alpha.com", content="A", url="u", title="A",
                     pages=1, provider="generic", new_pages=1, size_kb=0.1)
        sm.save_doc(domain="beta.com", content="B", url="u", title="B",
                     pages=1, provider="generic", new_pages=1, size_kb=0.1)
        domains = sm.list_domains()
        names = [d["domain"] for d in domains]
        assert "alpha.com" in names
        assert "beta.com" in names

    def test_delete_domain(self, sm):
        sm.save_doc(domain="test.com", content="Content", url="u", title="T",
                     pages=1, provider="generic", new_pages=1, size_kb=0.1)
        assert sm.delete_domain("test.com") is True
        assert sm.domain_exists("test.com") is False

    def test_delete_nonexistent_domain(self, sm):
        assert sm.delete_domain("nonexistent.com") is False


class TestStorageManagerTotalSize:
    """Tests for get_total_size."""

    def test_empty_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            assert sm.get_total_size() == 0

    def test_total_after_save(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            sm.save_doc(domain="test.com", content="Some content here.", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            total = sm.get_total_size()
            assert total > 0


class TestStorageManagerChunks:
    """Tests for save_chunks."""

    def test_save_chunks_updates_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            sm.save_doc(domain="test.com", content="Content", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            chunks = [
                ("/fake/path/doc_part_01.md", 1024),
                ("/fake/path/doc_part_02.md", 2048),
            ]
            sm.save_chunks("test.com", chunks)
            meta = sm.get_metadata("test.com")
            assert meta["chunks"] == 2
            assert len(meta["chunks_list"]) == 2
            assert meta["chunks_list"][0]["filename"] == "doc_part_01.md"
            assert meta["chunks_list"][0]["size"] == 1024


# ════════════════════════════════════════════════════════════════
#  VERSION MANAGER
# ════════════════════════════════════════════════════════════════

class TestVersionManagerInit:
    """Tests for VersionManager initialization."""

    def test_creation(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            assert vm.storage is sm


class TestVersionManagerSnapshot:
    """Tests for snapshot creation."""

    def test_snapshot_creates_version_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="# V1 Content", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            # Change the live book so this is a genuine new capture.
            sm.latest_path("test.com").write_text("# V2 Content", encoding="utf-8")
            version = vm.snapshot("test.com")
            assert version == "v1.0.1"  # bumped from the materialized v1.0.0
            vpath = sm.versions_dir("test.com") / "v1.0.1.md"
            assert vpath.exists()
            assert vpath.read_text(encoding="utf-8") == "# V2 Content"

    def test_snapshot_bumps_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Content", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            # The initial content is already v1.0.0; snapshotting an unchanged
            # book is a no-op.
            assert vm.snapshot("test.com") == "v1.0.0"
            # Changed content bumps the patch.
            sm.latest_path("test.com").write_text("New content", encoding="utf-8")
            v2 = vm.snapshot("test.com")
            assert v2 == "v1.0.1"

    def test_snapshot_identical_content_creates_no_second_version(self):
        """Byte-identical re-snapshots must reuse the latest version id and
        create no extra version file (live data once had 4 identical 3.3 MB
        snapshots)."""
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(
                domain="test.com",
                content="Content",
                url="u",
                title="T",
                pages=1,
                provider="generic",
                new_pages=1,
                size_kb=0.1,
            )
            v1 = vm.snapshot("test.com")
            v2 = vm.snapshot("test.com")  # byte-identical content
            assert v1 == "v1.0.0"
            assert v2 == v1
            version_files = sorted(p.name for p in sm.versions_dir("test.com").iterdir())
            assert version_files == ["v1.0.0.md"]
            meta = sm.get_metadata("test.com")
            assert meta["latest_version"] == "v1.0.0"

    def test_snapshot_raises_without_docs(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            with pytest.raises(VersioningError, match="No current docs"):
                vm.snapshot("nonexistent.com")

    def test_snapshot_updates_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Content", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            sm.latest_path("test.com").write_text("Changed", encoding="utf-8")
            version = vm.snapshot("test.com")
            meta = sm.get_metadata("test.com")
            assert meta["latest_version"] == version
            version_names = [v["version"] for v in meta["versions"]]
            assert version in version_names

    def test_snapshot_marks_old_not_latest(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(
                domain="test.com",
                content="Content",
                url="u",
                title="T",
                pages=1,
                provider="generic",
                new_pages=1,
                size_kb=0.1,
            )
            sm.latest_path("test.com").write_text("Newer content", encoding="utf-8")
            vm.snapshot("test.com")  # v1.0.1
            sm.latest_path("test.com").write_text("Newest content", encoding="utf-8")
            vm.snapshot("test.com")  # v1.0.2
            meta = sm.get_metadata("test.com")
            latest_versions = [v for v in meta["versions"] if v["is_latest"]]
            assert len(latest_versions) == 1
            assert latest_versions[0]["version"] == "v1.0.2"


class TestVersionManagerQueries:
    """Tests for get_versions, get_version_content."""

    def test_get_versions_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            assert vm.get_versions("nonexistent.com") == []

    def test_get_versions_after_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Content", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            vm.snapshot("test.com")
            vm.snapshot("test.com")
            versions = vm.get_versions("test.com")
            assert len(versions) >= 1  # at least the initial 1.0.0 + snapshots

    def test_get_version_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Version content", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            # v1.0.0 is materialized on save; a changed capture becomes v1.0.1.
            sm.latest_path("test.com").write_text("Version content v2", encoding="utf-8")
            vm.snapshot("test.com")
            assert vm.get_version_content("test.com", "v1.0.0") == "Version content"
            content = vm.get_version_content("test.com", "v1.0.1")
            assert content == "Version content v2"

    def test_get_version_content_nonexistent(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            content = vm.get_version_content("test.com", "v99.99.99")
            assert content is None


class TestVersionManagerDiff:
    """Tests for diff."""

    def test_diff_between_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Line 1\nLine 2", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            # Change content and snapshot as v1.0.1.
            sm.latest_path("test.com").write_text("Line 1\nLine 3", encoding="utf-8")
            vm.snapshot("test.com")  # v1.0.1
            diff_text = vm.diff("test.com", "1.0.0", "1.0.1")
            assert "Line 2" in diff_text or "Line 3" in diff_text

    def test_diff_raises_on_missing_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            with pytest.raises(VersioningError, match="not found"):
                vm.diff("test.com", "1.0.0", "1.0.1")

    def test_diff_same_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(
                domain="test.com",
                content="Same",
                url="u",
                title="T",
                pages=1,
                provider="generic",
                new_pages=1,
                size_kb=0.1,
            )
            # Identical re-snapshots collapse onto one version (no v1.0.1).
            assert vm.snapshot("test.com") == "v1.0.0"
            assert vm.snapshot("test.com") == "v1.0.0"
            diff_text = vm.diff("test.com", "1.0.0", "1.0.0")
            # No diff lines (only header)
            assert diff_text.count("\n+") <= 0 or diff_text.count("\n-") <= 0


class TestVersionManagerRollback:
    """Tests for rollback."""

    def test_rollback_restores_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Version 1", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            # Update content, then snapshot the changed book as v1.0.1.
            sm.save_doc(domain="test.com", content="Version 2", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.2)
            vm.snapshot("test.com")  # v1.0.1
            # Rollback to the materialized initial capture v1.0.0
            result = vm.rollback("test.com", "1.0.0")
            assert result == "v1.0.0"
            content = sm.load_doc("test.com")
            assert "Version 1" in content

    def test_rollback_raises_on_missing_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            with pytest.raises(VersioningError, match="not found"):
                vm.rollback("test.com", "99.0.0")

    def test_rollback_skips_safety_snapshot_when_current_already_snapshotted(self):
        """Rolling back to an older version must NOT create a duplicate
        snapshot of the current state when that state is already the latest
        version file."""
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(
                domain="test.com",
                content="V1",
                url="u",
                title="T",
                pages=1,
                provider="generic",
                new_pages=1,
                size_kb=0.1,
            )
            sm.save_doc(
                domain="test.com",
                content="V2",
                url="u",
                title="T",
                pages=1,
                provider="generic",
                new_pages=1,
                size_kb=0.1,
            )
            vm.snapshot("test.com")  # v1.0.1 (V2)
            # Rollback — V2 is already snapshotted as v1.0.1, so no v1.0.2.
            vm.rollback("test.com", "1.0.0")
            assert not (sm.versions_dir("test.com") / "v1.0.2.md").exists()
            assert "V1" in sm.load_doc("test.com")

    def test_rollback_snapshots_unsaved_current_state(self):
        """A pre-rollback state that no snapshot holds must still be
        safety-snapshotted (content that differs is never skipped)."""
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(
                domain="test.com",
                content="V1",
                url="u",
                title="T",
                pages=1,
                provider="generic",
                new_pages=1,
                size_kb=0.1,
            )
            # Current state changes WITHOUT a snapshot.
            sm.latest_path("test.com").write_text("Unsaved V2", encoding="utf-8")
            vm.rollback("test.com", "1.0.0")
            safety = sm.versions_dir("test.com") / "v1.0.1.md"
            assert safety.exists()
            assert safety.read_text(encoding="utf-8") == "Unsaved V2"
            assert "V1" in sm.load_doc("test.com")


class TestVersionManagerChangelog:
    """Tests for changelog generation."""

    def test_changelog_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            entries = vm.changelog("nonexistent.com")
            assert entries == []

    def test_changelog_with_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            sm.save_doc(domain="test.com", content="Line 1\nLine 2", url="u",
                        title="T", pages=1, provider="generic", new_pages=1, size_kb=0.1)
            sm.latest_path("test.com").write_text("Line 1\nLine 3", encoding="utf-8")
            vm.snapshot("test.com")  # v1.0.1
            entries = vm.changelog("test.com")
            assert len(entries) >= 1
            assert "version" in entries[0]
            assert "added_lines" in entries[0]
            assert "removed_lines" in entries[0]


class TestStorageManagerRename:
    """Tests for StorageManager.rename_domain."""

    def test_rename_existing_domain(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            sm.save_doc(
                domain="old.example.com",
                content="# Old Content",
                url="https://old.example.com",
                title="Old Title",
                pages=5,
                provider="gitbook",
                new_pages=5,
                size_kb=10.0,
            )
            assert sm.domain_exists("old.example.com")
            assert not sm.domain_exists("new.example.com")

            res = sm.rename_domain("old.example.com", "new.example.com")
            assert res is True
            assert not sm.domain_exists("old.example.com")
            assert sm.domain_exists("new.example.com")

            meta = sm.get_metadata("new.example.com")
            assert meta is not None
            assert meta["domain"] == "new.example.com"
            assert meta["title"] == "Old Title"

    def test_rename_nonexistent_domain(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            res = sm.rename_domain("does.not.exist", "new.name")
            assert res is False

    def test_rename_to_same_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            sm.save_doc(domain="same.com", content="C", url="u", title="T", pages=1, provider="generic", new_pages=1, size_kb=1.0)
            res = sm.rename_domain("same.com", "same.com")
            assert res is True

class TestSnapshotIgnoresGeneratedCaptureStamp:
    """The book header embeds `> Captured: <timestamp>`, which changes on
    every run even when every harvested page is byte-identical. Comparing raw
    bytes therefore minted a version per re-capture and left the newest
    version file holding content that no longer matched docs.md."""

    def test_timestamp_only_change_reuses_existing_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            book = (
                "# Docs\n\n"
                "> Markdown capture of https://docs.example.com/\n"
                "> Captured: 2026-01-01T00:00:00Z · Pages: 2\n\n"
                "## Guide\n\nBody text."
            )
            sm.save_doc(domain="stamp.com", content=book, url="u", title="T",
                        pages=2, provider="gitbook", new_pages=2, size_kb=0.1)
            first = vm.snapshot("stamp.com")
            assert first == "v1.0.0"

            # Same pages, new capture timestamp.
            sm.latest_path("stamp.com").write_text(
                book.replace("2026-01-01T00:00:00Z", "2026-06-06T12:00:00Z"),
                encoding="utf-8",
            )
            same = vm.snapshot("stamp.com")

            assert same == first, "a new capture stamp alone must not mint a version"
            assert sorted(p.name for p in sm.versions_dir("stamp.com").iterdir()) == ["v1.0.0.md"]

    def test_real_content_change_still_creates_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            vm = VersionManager(sm)
            book = "> Captured: 2026-01-01T00:00:00Z\n\n## Guide\n\nBody text."
            sm.save_doc(domain="stamp.com", content=book, url="u", title="T",
                        pages=1, provider="gitbook", new_pages=1, size_kb=0.1)
            assert vm.snapshot("stamp.com") == "v1.0.0"

            sm.latest_path("stamp.com").write_text(
                book + "\n\n## New Section\n\nAdded later.", encoding="utf-8"
            )
            bumped = vm.snapshot("stamp.com")

            assert bumped == "v1.0.1", "real content changes must still snapshot"

class TestDomainPathName:
    """A bare ``host:port`` domain (what a local docs server looks like) could
    not be stored on Windows: ``mkdir`` raised NotADirectoryError and the lock
    file silently landed in an NTFS alternate data stream. Hostnames must pass
    through untouched so existing libraries do not move."""

    def test_plain_hostnames_are_unchanged(self):
        from docharvest.storage.manager import domain_to_path_name

        for host in ("docs.example.com", "docs.openalgo.in", "readthedocs.io", "localhost"):
            assert domain_to_path_name(host) == host

    def test_host_with_port_is_sanitized(self):
        from docharvest.storage.manager import domain_to_path_name

        assert domain_to_path_name("localhost:3000") == "localhost_3000"
        assert domain_to_path_name("127.0.0.1:8080") == "127.0.0.1_8080"

    def test_sanitizing_is_idempotent(self):
        """list_domains re-derives the domain from the directory name and feeds
        it back through the storage layer, so a second pass must be a no-op."""
        from docharvest.storage.manager import domain_to_path_name

        for host in ("docs.example.com", "localhost:3000", "a:b/c", "CON", "weird."):
            once = domain_to_path_name(host)
            assert domain_to_path_name(once) == once

    def test_reserved_and_degenerate_names(self):
        from docharvest.storage.manager import domain_to_path_name

        assert domain_to_path_name("CON") == "_CON"
        assert domain_to_path_name("nul") == "_nul"
        assert domain_to_path_name("com1") == "_com1"
        assert domain_to_path_name("trailing.") == "trailing"
        assert domain_to_path_name("") == "_"

    def test_host_port_domain_is_usable_on_this_platform(self):
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            sm = StorageManager(base_dir=tmp)
            sm.ensure_domain_dir("localhost:3000")
            sm.save_doc(domain="localhost:3000", content="# Local", url="u", title="T",
                        pages=1, provider="generic", new_pages=1, size_kb=0.1)

            assert sm.load_doc("localhost:3000") == "# Local"
            assert sm.list_domains(), "the sanitized domain must still list"
            # The stored domain key is the real one, not the folder name.
            assert sm.get_metadata("localhost:3000")["domain"] == "localhost:3000"

    def test_lock_does_not_use_illegal_characters(self):
        import tempfile

        from docharvest.storage.manager import DomainLock

        with tempfile.TemporaryDirectory() as tmp:
            lock = DomainLock(tmp, "localhost:3000")
            assert ":" not in lock.path.name
            lock.acquire()
            try:
                assert lock.path.is_file()
            finally:
                lock.release()


class TestCaptureStampIsHeaderScoped:
    """The timestamp rewrite must touch the generated header only. A captured
    page can legitimately contain ``> Captured:`` in its body (any doc set
    describing this tool does), and rewriting body text would corrupt both the
    snapshot comparison and the stored content."""

    def test_body_line_is_not_rewritten(self):
        from docharvest.storage.versioning import _strip_capture_stamp

        body_line = b"> Captured: this is documented example text"
        doc = (
            b"# Site\n\n> Source: https://x/\n> Captured: 2026-01-01T00:00:00Z\n\n"
            b"## Page\n\n" + body_line + b"\n"
        )

        out = _strip_capture_stamp(doc)

        assert body_line in out, "a body line that looks like the stamp must survive"
        assert b"> Captured: 2026-01-01T00:00:00Z" not in out

    def test_header_only_change_counts_as_unchanged(self):
        from docharvest.storage.versioning import _same_ignoring_capture_stamp

        a = b"# S\n\n> Source: u\n> Captured: 2026-01-01T00:00:00Z\n\n## P\n\nbody"
        b = a.replace(b"2026-01-01", b"2026-07-07")

        assert _same_ignoring_capture_stamp(a, b)

    def test_body_difference_still_counts_as_changed(self):
        from docharvest.storage.versioning import _same_ignoring_capture_stamp

        a = b"# S\n\n> Source: u\n> Captured: 2026-01-01T00:00:00Z\n\n## P\n\nbody"
        b = a.replace(b"body", b"different body")

        assert not _same_ignoring_capture_stamp(a, b)


class TestLoadPageTraversal:
    def test_load_page_returns_content(self, tmp_path):
        from docharvest.storage import StorageManager
        storage = StorageManager(base_dir=tmp_path)
        domain = "example.com"
        pages_dir = storage._domain_dir(domain) / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        (pages_dir / "index.md").write_text("# Index\nhello", encoding="utf-8")
        assert storage.load_page(domain, "index.md") == "# Index\nhello"

    def test_load_page_traversal_dotdot_returns_none(self, tmp_path):
        from docharvest.storage import StorageManager
        storage = StorageManager(base_dir=tmp_path)
        domain = "example.com"
        pages_dir = storage._domain_dir(domain) / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        (pages_dir / "index.md").write_text("# Index", encoding="utf-8")
        secret = storage._domain_dir(domain).parent / "secret.md"
        secret.write_text("SECRET", encoding="utf-8")
        assert storage.load_page(domain, "../../secret.md") is None

    def test_load_page_traversal_backslash_returns_none(self, tmp_path):
        from docharvest.storage import StorageManager
        storage = StorageManager(base_dir=tmp_path)
        domain = "example.com"
        pages_dir = storage._domain_dir(domain) / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        (pages_dir / "index.md").write_text("# Index", encoding="utf-8")
        secret = storage._domain_dir(domain).parent / "secret.md"
        secret.write_text("SECRET", encoding="utf-8")
        assert storage.load_page(domain, "..\\..\\secret.md") is None

    def test_load_page_absolute_returns_none(self, tmp_path):
        from docharvest.storage import StorageManager
        storage = StorageManager(base_dir=tmp_path)
        domain = "example.com"
        pages_dir = storage._domain_dir(domain) / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        (pages_dir / "index.md").write_text("# Index", encoding="utf-8")
        assert storage.load_page(domain, "/absolute/outside.md") is None

    def test_load_page_nested_traversal_returns_none(self, tmp_path):
        from docharvest.storage import StorageManager
        storage = StorageManager(base_dir=tmp_path)
        domain = "example.com"
        pages_dir = storage._domain_dir(domain) / "pages"
        pages_dir.mkdir(parents=True, exist_ok=True)
        (pages_dir / "index.md").write_text("# Index", encoding="utf-8")
        secret = storage._domain_dir(domain).parent / "outside.md"
        secret.write_text("SECRET", encoding="utf-8")
        assert storage.load_page(domain, "sub/dir/../../../outside.md") is None


class TestDomainLockHardening:
    def test_stale_lock_unlink_failure_raises_instead_of_spinning(self, tmp_path, monkeypatch):
        import os
        import time
        from docharvest.storage.locks import DomainLock, LockHeldError

        lock = DomainLock(tmp_path, "stuck.example.com")
        lock.path.parent.mkdir(parents=True, exist_ok=True)
        lock.path.write_text("pid=999999 at=2020-01-01T00:00:00 domain=stuck.example.com\n", encoding="utf-8")
        past = time.time() - 3600
        os.utime(lock.path, (past, past))

        orig_unlink = Path.unlink

        def fail_unlink(self_path, *args, **kwargs):
            if self_path == lock.path:
                raise PermissionError("locked by another process")
            return orig_unlink(self_path, *args, **kwargs)

        monkeypatch.setattr(Path, "unlink", fail_unlink)

        with pytest.raises(LockHeldError, match="stuck.example.com"):
            lock.acquire()

    @pytest.mark.skipif(__import__("sys").platform != "win32", reason="Windows-only path")
    def test_win32_process_state_configures_64bit_handle_types(self, monkeypatch):
        import ctypes
        import os
        from docharvest.storage.locks import _process_state

        assert _process_state(os.getpid()) == "running"
        kernel32 = ctypes.windll.kernel32
        assert kernel32.OpenProcess.restype is ctypes.c_void_p
        assert kernel32.GetExitCodeProcess.argtypes[0] is ctypes.c_void_p
        assert kernel32.CloseHandle.argtypes == [ctypes.c_void_p]

        # Also verify a >32-bit handle value passes cleanly through mocked calls
        received_handles = []

        def fake_open(*args):
            return 0x1_0000_0042

        def fake_exit(handle, out_ptr):
            received_handles.append(handle)
            return 1

        def fake_close(handle):
            received_handles.append(handle)
            return 1

        fake_k32 = type(
            "K",
            (),
            {
                "OpenProcess": staticmethod(fake_open),
                "GetExitCodeProcess": staticmethod(fake_exit),
                "CloseHandle": staticmethod(fake_close),
            },
        )()
        monkeypatch.setattr(ctypes, "windll", type("W", (), {"kernel32": fake_k32})())
        assert _process_state(1234) == "not_running"
        assert received_handles == [0x1_0000_0042, 0x1_0000_0042]
        assert fake_k32.OpenProcess.restype is ctypes.c_void_p
