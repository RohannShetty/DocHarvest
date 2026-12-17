"""Contracts for the factory's shared project docs.

These files are read by agents instead of being generated, so they rot
silently. Each assertion pins the one thing that makes the doc useful:
real terms, a real command, a real decision.
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_glossary_holds_real_terms() -> None:
    text = (ROOT / "GLOSSARY.md").read_text(encoding="utf-8")

    assert "Add the project's domain terms here" not in text
    terms = [line for line in text.splitlines() if line.startswith("**")]
    assert len(terms) >= 25, f"only {len(terms)} real terms"

    # Words this project actually uses; a generic template cannot have them.
    for term in ("**Domain**", "**Site version**", "**Snapshot**", "**Provider**"):
        assert term in text


def test_project_doc_names_the_real_test_command() -> None:
    text = (ROOT / "docs" / "factory" / "PROJECT.md").read_text(encoding="utf-8")

    assert "List the public interfaces the tests should exercise" not in text
    assert "uv run pytest tests/ -q" in text
    assert "frontend" in text
    assert "src/docharvest/" in text
    # Eight seams, grouped as facade seams and internal contracts.
    assert text.count("`src/docharvest/") >= 6


def test_capture_ownership_adr_is_recorded() -> None:
    text = (ROOT / "docs" / "adr" / "0002-capture-ownership.md").read_text(
        encoding="utf-8"
    )

    assert "## Decision" in text
    assert "## Consequences" in text
    assert "api.capture" in text


def test_legacy_context_glossary_is_gone() -> None:
    # GLOSSARY.md is the single glossary; a second one drifts.
    assert not (ROOT / "CONTEXT.md").exists()
