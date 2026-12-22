"""CLI contracts for MCP client installation."""
from __future__ import annotations

import json
from pathlib import Path

from docharvest.cli import main


def test_init_dry_run_does_not_write_and_uses_docharvest_mcp(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.chdir(tmp_path)

    assert main(["init", "--client", "cursor", "--dry-run"]) == 0
    output = capsys.readouterr().out

    assert "Would write:" in output
    assert '"command": "docharvest"' in output
    assert '"args": [' in output
    assert '"mcp"' in output
    assert not (tmp_path / ".cursor" / "mcp.json").exists()


def test_init_writes_atomically_and_preserves_existing_json(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    config = tmp_path / ".cursor" / "mcp.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"mcpServers": {"other": {"command": "other"}}}), encoding="utf-8")

    assert main(["init", "--client", "cursor"]) == 0
    data = json.loads(config.read_text(encoding="utf-8"))
    assert data["mcpServers"]["other"]["command"] == "other"
    assert data["mcpServers"]["docharvest"]["command"] == "docharvest"


def test_init_prints_ui_deeplink(capsys) -> None:
    assert main(["init", "--client", "trae", "--dry-run"]) == 0
    assert capsys.readouterr().out.startswith("trae://mcp-import?config=")


def test_init_uses_family_specific_renderer(tmp_path: Path, monkeypatch) -> None:
    """``init`` must not write JSON into a JSONC client's config."""
    monkeypatch.chdir(tmp_path)

    assert main(["init", "--client", "opencode"]) == 0
    data = json.loads((tmp_path / "opencode.json").read_text(encoding="utf-8"))
    assert data["mcp"]["docharvest"] == {
        "type": "local",
        "command": ["docharvest", "mcp"],
    }


def test_python_dash_m_propagates_exit_code(monkeypatch) -> None:
    """``python -m docharvest`` must exit with the CLI's status, not always 0."""
    import runpy

    from docharvest import cli

    monkeypatch.setattr(cli, "main", lambda: 7)
    try:
        runpy.run_module("docharvest", run_name="__main__")
    except SystemExit as exc:
        assert exc.code == 7
    else:  # pragma: no cover - the assertion below is the real failure
        raise AssertionError("python -m docharvest did not raise SystemExit")


def test_init_path_and_dry_run_do_not_reveal_credentials(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "selected.json"
    target.write_text('{"mcpServers":{"old":{"env":{"TOKEN":"secret-test-value"}}}}')
    assert main(["init", "--client", "pi", "--path", str(target), "--dry-run"]) == 0
    output = capsys.readouterr().out
    assert "secret-test-value" not in output
    assert str(target) in output
    assert "docharvest" in output
    assert main(["init", "--client", "pi", "--path", str(target)]) == 0
    assert not (tmp_path / ".pi").exists()
    assert json.loads(target.read_text())["mcpServers"]["old"]["env"]["TOKEN"] == "secret-test-value"


def test_native_recipes_print_without_writing(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    cases = {
        "openclaw": "openclaw mcp add docharvest --command docharvest --arg mcp",
        "codebuddy": "codebuddy mcp add --scope project docharvest -- docharvest mcp",
        "qoder": "qoder mcp add docharvest -- docharvest mcp",
        "hermes": "mcp_servers:",
        "dsh": "DeepSeek Harness profile",
        "workbuddy": "custom MCP connector",
        "zcode": "MCP Services",
    }
    for client, expected in cases.items():
        assert main(["init", "--client", client]) == 0
        assert expected in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_init_catalog_matches_packaged_registry_and_is_read_only(tmp_path, monkeypatch, capsys):
    from docharvest.compatibility import load_registry

    monkeypatch.chdir(tmp_path)
    assert main(["init", "--catalog"]) == 0
    catalog = json.loads(capsys.readouterr().out)
    assert catalog == load_registry()
    assert len(catalog["harnesses"]) == 109
    assert all(row["status"] in {"installer", "manual", "discovery"} for row in catalog["harnesses"])
    assert not list(tmp_path.iterdir())
