import json
from pathlib import Path

from docharvest.compatibility import load_registry
from docharvest.installers import client_names


def test_registry_covers_managed_discovered_and_legacy_routes():
    registry = load_registry()
    assert registry["schema_version"] == 1
    assert len(registry["reviewed_date"]) == 10
    rows = registry["harnesses"]
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids))
    assert sum("cc-switch" in row["sources"] for row in rows) == 19
    assert sum("skillshare" in row["sources"] for row in rows) == 85
    actual = set(client_names())
    registered = {route for row in rows for route in row["route_ids"]}
    assert actual == registered
    for row in rows:
        assert row["status"] != "installer" or set(row["route_ids"]) <= actual
        assert row["native_mcp"] == "unknown" or row["evidence"]
        assert row["live_docharvest_verified"] is False
        if "cc-switch" in row["sources"]:
            assert row["native_mcp"] in {"stdio", "stdio-and-remote"}
            assert all(url.startswith("https://") for url in row["evidence"])
    by_id = {row["id"]: row for row in rows}
    assert "cc-switch" not in by_id["kilocode"]["sources"]
    assert by_id["universal"]["is_client"] is False
    assert by_id["roo"]["lifecycle"] == "legacy"
    assert by_id["roo"]["route_ids"] == []
    assert by_id["pi"]["id"] != by_id["omp"]["id"]


def test_web_catalog_is_generated_from_packaged_catalog():
    path = Path(__file__).resolve().parents[1] / "docs" / "data" / "harnesses.json"
    assert json.loads(path.read_text(encoding="utf-8")) == load_registry()
