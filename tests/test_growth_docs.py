"""Contracts for checkout-only growth deliverables."""
from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_external_checklist_keeps_external_mutations_manual() -> None:
    text = (ROOT / "docs" / "GROWTH_EXTERNAL_CHECKLIST.md").read_text(encoding="utf-8")

    for item in ("A2", "A3", "A4", "P3", "P4", "P9", "P11", "P12"):
        assert f"- [ ] {item}" in text
    assert "does not mutate GitHub settings" in text
