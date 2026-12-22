"""Canonical client discovery and setup metadata bundled with DocHarvest."""

from __future__ import annotations

import json
from importlib.resources import files
from typing import Any


def load_registry() -> dict[str, Any]:
    """Return an independent copy of the packaged compatibility catalog."""
    return json.loads(files("docharvest").joinpath("compatibility.json").read_text(encoding="utf-8"))
