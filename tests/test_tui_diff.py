"""Pilot tests — Diff: snapshot pickers, changed-pages table, excerpt panes."""

from __future__ import annotations

import asyncio
import time

import pytest

try:
    import textual  # noqa: F401

    HAS_TEXTUAL = True
except ImportError:  # pragma: no cover - depends on environment
    HAS_TEXTUAL = False

pytestmark = pytest.mark.skipif(
    not HAS_TEXTUAL, reason="textual is not installed in this environment"
)

from textual.widgets import DataTable, Select, Static  # noqa: E402

from docharvest.tui.testing import FakeEngine  # noqa: E402


def run_async(coro):
    return asyncio.run(coro)


def make_app(engine=None):
    from docharvest.tui.app import DocHarvestApp

    engine = engine or FakeEngine()
    opened: list[str] = []
    app = DocHarvestApp(engine=engine, opener=opened.append)
    return app, engine, opened


async def wait_until(pilot, predicate, timeout=5.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        await pilot.pause()
        if predicate():
            return True
    await pilot.pause()
    return predicate()


def go_diff(app):
    app.show_surface("diff")
    return app.surface("diff")


async def pick_domain(pilot, surface, domain="docs.example.com"):
    select = surface.query_one("#diff-domain", Select)
    select.value = domain
    assert await wait_until(
        pilot,
        lambda: len(list(surface.query_one("#diff-old", Select)._options)) >= 2
        if hasattr(surface.query_one("#diff-old", Select), "_options")
        else True,
    )
    await pilot.pause()


def test_compare_renders_changed_pages_and_summary():
    async def scenario():
        app, engine, _opened = make_app()
        async with app.run_test(size=(120, 42)) as pilot:
            for _ in range(5):
                await pilot.pause()
            surface = go_diff(app)

            domain_sel = surface.query_one("#diff-domain", Select)
            domain_sel.value = "docs.example.com"
            await pilot.pause()

            # Snapshot selects auto-fill newest and previous.
            old_sel = surface.query_one("#diff-old", Select)
            new_sel = surface.query_one("#diff-new", Select)
            assert old_sel.value == "v1.0.1"
            assert new_sel.value == "v1.1.0"

            await pilot.click("#compare-btn")
            table = surface.query_one("#changes-table", DataTable)
            assert await wait_until(pilot, lambda: table.row_count == 4)

            summary = str(surface.query_one("#diff-summary", Static).content)
            assert "docs.example.com" in summary
            assert "v1.0.1" in summary and "v1.1.0" in summary
            assert "2 changed" in summary and "1 added" in summary
            assert "35 unchanged" in summary

            panes = surface.query_one("#diff-panes")
            assert not panes.has_class("hidden")

            diffs = [c for c in engine.calls if c[0] == "diff_snapshots"]
            assert diffs == [("diff_snapshots", ("docs.example.com", "v1.0.1", "v1.1.0"), {})]

    run_async(scenario())


def test_selecting_a_change_shows_before_after_excerpts():
    async def scenario():
        app, _engine, _opened = make_app()
        async with app.run_test(size=(120, 42)) as pilot:
            for _ in range(5):
                await pilot.pause()
            surface = go_diff(app)
            domain_sel = surface.query_one("#diff-domain", Select)
            domain_sel.value = "docs.example.com"
            await pilot.pause()
            await pilot.click("#compare-btn")

            table = surface.query_one("#changes-table", DataTable)
            assert await wait_until(pilot, lambda: table.row_count == 4)

            # First row is a "changed" page with excerpts.
            table.move_cursor(row=0)
            await pilot.pause()
            old_text = str(surface.query_one("#old-excerpt", Static).content)
            new_text = str(surface.query_one("#new-excerpt", Static).content)
            assert "npm install" in old_text
            assert "uv tool install" in new_text

    run_async(scenario())


def test_identical_snapshots_show_quiet_state():
    async def scenario():
        from docharvest.tui.engine_protocol import DiffReport

        empty_report = DiffReport(
            domain="docs.example.com",
            old_version="v1.0.0",
            new_version="v1.0.0",
            changes=(),
            unchanged_pages=37,
        )
        app, _engine, _opened = make_app(FakeEngine(diff=empty_report))
        async with app.run_test(size=(120, 42)) as pilot:
            for _ in range(5):
                await pilot.pause()
            surface = go_diff(app)
            domain_sel = surface.query_one("#diff-domain", Select)
            domain_sel.value = "docs.example.com"
            await pilot.pause()
            await pilot.click("#compare-btn")

            empty = surface.query_one("#diff-empty")
            assert await wait_until(
                pilot, lambda: not empty.has_class("hidden")
            )
            assert "identical" in str(empty.content)

    run_async(scenario())


def test_diff_added_page_displays_new_excerpt_when_present():
    """Added pages with a new_excerpt must show it instead of falling back to '— new page —'."""
    async def scenario():
        from docharvest.tui.engine_protocol import DiffReport, PageChange

        report = DiffReport(
            domain="docs.example.com",
            old_version="v1.0.0",
            new_version="v1.1.0",
            changes=(
                PageChange(
                    page="Webhooks",
                    status="added",
                    lines_added=10,
                    new_excerpt="Webhook signature verification guide.",
                ),
                PageChange(
                    page="EmptyAdded",
                    status="added",
                    lines_added=1,
                    new_excerpt=None,
                ),
            ),
            unchanged_pages=0,
        )
        app, _engine, _opened = make_app(FakeEngine(diff=report))
        async with app.run_test(size=(120, 42)) as pilot:
            for _ in range(5):
                await pilot.pause()
            surface = go_diff(app)
            surface.query_one("#diff-domain", Select).value = "docs.example.com"
            await pilot.pause()
            await pilot.click("#compare-btn")

            table = surface.query_one("#changes-table", DataTable)
            assert await wait_until(pilot, lambda: table.row_count == 2)

            surface._show_excerpt(0)
            assert "Webhook signature verification guide." in str(
                surface.query_one("#new-excerpt", Static).content
            )
            surface._show_excerpt(1)
            assert "new page" in str(
                surface.query_one("#new-excerpt", Static).content
            )

    run_async(scenario())


def test_real_engine_diff_snapshots_preserves_duplicate_headings(tmp_path, monkeypatch):
    """Duplicate headings across sections must not overwrite each other in diff_snapshots."""
    from docharvest.storage import StorageManager
    from docharvest.tui.real_engine import RealEngine

    storage = StorageManager(base_dir=tmp_path)
    domain = "docs.dupheadings.test"
    vdir = storage.versions_dir(domain)
    vdir.mkdir(parents=True, exist_ok=True)
    (vdir / "v1.0.0.md").write_text(
        "# Auth\n\n## Overview\n\nOld auth overview.\n\n"
        "# Billing\n\n## Overview\n\nBilling overview unchanged.\n",
        encoding="utf-8",
    )
    (vdir / "v1.0.1.md").write_text(
        "# Auth\n\n## Overview\n\nNew auth overview!\n\n"
        "# Billing\n\n## Overview\n\nBilling overview unchanged.\n",
        encoding="utf-8",
    )

    monkeypatch.setattr("docharvest.tui.real_engine._storage_manager", lambda: storage)
    report = RealEngine().diff_snapshots(domain, "v1.0.0", "v1.0.1")

    changed_pages = [c.page for c in report.changes if c.status == "changed"]
    assert "Overview" in changed_pages
    assert report.unchanged_pages == 3
