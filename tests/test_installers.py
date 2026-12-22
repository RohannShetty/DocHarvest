"""Tests for MCP config-family serializers and install links."""
from __future__ import annotations

import json

import pytest

from docharvest.installers import (
    ServerSpec,
    _parse_json,
    apply,
    plan,
    InstallError,
    build_deeplink,
    get_client,
    render_config,
)


def test_family_a_preserves_unrelated_json_servers() -> None:
    client = get_client("cursor")
    rendered = render_config(
        client,
        ServerSpec(),
        '{"mcpServers": {"other": {"command": "other"}}, "setting": true}',
    )

    data = json.loads(rendered)
    assert data["setting"] is True
    assert data["mcpServers"]["other"]["command"] == "other"
    assert data["mcpServers"]["docharvest"] == {"command": "docharvest", "args": ["mcp"]}


def test_family_a_prime_uses_array_command_and_type() -> None:
    client = get_client("kilo-code")
    data = json.loads(render_config(client, ServerSpec()))

    registration = data["mcp"]["docharvest"]
    assert registration == {"type": "local", "command": ["docharvest", "mcp"]}
    assert "args" not in registration


def test_toml_and_yaml_families_emit_expected_shapes() -> None:
    toml = render_config(get_client("codex"), ServerSpec())
    yaml = render_config(get_client("goose"), ServerSpec())

    assert "[mcp_servers.docharvest]" in toml
    assert 'command = "docharvest"' in toml
    assert "extensions:" in yaml
    assert "  docharvest:" in yaml
    assert "type: stdio" in yaml


def test_duplicate_text_configs_require_force_to_replace() -> None:
    existing_toml = '[mcp_servers.docharvest]\ncommand = "old"\n'
    existing_yaml = "extensions:\n  docharvest:\n    name: old\n"

    with pytest.raises(ValueError, match="already registered"):
        render_config(get_client("codex"), ServerSpec(), existing_toml)
    with pytest.raises(ValueError, match="already registered"):
        render_config(get_client("goose"), ServerSpec(), existing_yaml)

    assert 'command = "docharvest"' in render_config(
        get_client("codex"), ServerSpec(), existing_toml, force=True
    )
    assert "name: docharvest" in render_config(
        get_client("goose"), ServerSpec(), existing_yaml, force=True
    )


def test_deeplink_is_encoded_and_contains_no_environment_secret() -> None:
    link = build_deeplink("trae", ServerSpec(env={"TOKEN": "do-not-leak"}))

    assert link.startswith("trae://mcp-import?config=")
    assert "do-not-leak" not in link
    assert "TOKEN" not in link


def test_unknown_clients_fail_closed() -> None:
    with pytest.raises(ValueError, match="Unsupported MCP client"):
        get_client("not-a-real-client")


def test_yaml_merges_under_existing_block_without_duplicate_top_key() -> None:
    existing = (
        "GOOSE_MODEL: gpt-4o\n"
        "extensions:\n"
        "  developer:\n"
        "    enabled: true\n"
        "    type: builtin\n"
        "GOOSE_PROVIDER: openai\n"
    )
    rendered = render_config(get_client("goose"), ServerSpec(), existing)
    assert rendered.count("extensions:") == 1
    assert "developer:" in rendered
    assert "  docharvest:" in rendered
    assert "GOOSE_PROVIDER: openai" in rendered
    assert rendered.index("  docharvest:") < rendered.index("GOOSE_PROVIDER: openai")

    replaced = render_config(get_client("goose"), ServerSpec(args=("mcp", "--profile", "minimal")), rendered, force=True)
    assert replaced.count("extensions:") == 1
    assert replaced.count("  docharvest:") == 1
    assert '"minimal"' in replaced
    assert "GOOSE_PROVIDER: openai" in replaced


def test_yaml_merges_continue_mcp_servers_and_empty_mapping() -> None:
    existing = "models:\n  - title: local\nmcpServers: {}\n"
    rendered = render_config(get_client("continue"), ServerSpec(), existing)
    assert rendered.count("mcpServers:") == 1
    assert "mcpServers: {}" not in rendered
    assert "  docharvest:" in rendered


def test_jsonc_strip_preserves_urls_and_comment_like_strings() -> None:
    existing = """{
  // Top-level comment
  "mcp": {
    "other": {
      "type": "remote",
      "url": "https://docs.example.com//v1/mcp",
      "note": "keep // inline and /* block */ and , }",
    },
  }, /* trailing block comment */
}
"""
    rendered = render_config(get_client("kilo-code"), ServerSpec(), existing)
    data = _parse_json(rendered, jsonc=True)
    assert "// Top-level comment" in rendered
    assert "/* trailing block comment */" in rendered
    assert data["mcp"]["other"]["url"] == "https://docs.example.com//v1/mcp"
    assert data["mcp"]["other"]["note"] == "keep // inline and /* block */ and , }"
    assert data["mcp"]["docharvest"] == {"type": "local", "command": ["docharvest", "mcp"]}


@pytest.mark.parametrize(("client", "path"), [
    ("pi", ".pi/mcp.json"),
    ("kimi-code", ".kimi-code/mcp.json"),
    ("minimax-code", ".mcp.json"),
    ("omp", ".omp/mcp.json"),
])
def test_new_project_writers(tmp_path, client, path):
    prepared = plan(client, cwd=tmp_path, workspace=True)
    assert prepared.path == tmp_path / path
    apply(prepared)
    entry = json.loads(prepared.path.read_text())["mcpServers"]["docharvest"]
    expected = {"command": "docharvest", "args": ["mcp"]}
    if client == "omp":
        expected["type"] = "stdio"
    assert entry == expected
    repeated = plan(client, cwd=tmp_path, workspace=True)
    assert not repeated.changed
    apply(repeated)


def test_kilo_jsonc_keeps_original_bytes_and_rejects_conflicting_force(tmp_path):
    target = tmp_path / "kilo.jsonc"
    original = '{\r\n  "mcp": { /* note */ "other": {"token": "private"}, },\r\n}'
    target.write_bytes(original.encode())
    prepared = plan("kilo-code", path=target, workspace=True)
    assert prepared.path == target
    assert prepared.rendered.replace('\n  "docharvest": {"type": "local", "command": ["docharvest", "mcp"]},\n', '', 1) == original
    apply(prepared)
    assert not plan("kilo-code", path=target).changed
    with pytest.raises(InstallError, match="Cannot safely replace"):
        plan("kilo-code", path=target, force=True, spec=ServerSpec(args=("mcp", "--profile", "minimal")))


@pytest.mark.parametrize("original", [
    '{"mcp": {}, "mcp": {}}',
    '{"mcp": {"old": {"args": [], "args": []}}}',
    '{"mcp": {}} /* not closed',
])
def test_invalid_jsonc_refused(tmp_path, original):
    target = tmp_path / "kilo.jsonc"
    target.write_text(original)
    with pytest.raises(InstallError):
        plan("kilo-code", path=target)
    assert target.read_text() == original


def test_kilo_missing_mcp_object_preserves_comments(tmp_path):
    target = tmp_path / "kilo.jsonc"
    original = '{/* keep */ "setting": true,}'
    target.write_text(original)
    apply(plan("kilo-code", path=target))
    assert "/* keep */" in target.read_text()
    assert _parse_json(target.read_text(), jsonc=True)["setting"]


def test_stale_plan_refused(tmp_path):
    target = tmp_path / "cursor.json"
    target.write_text("{}")
    prepared = plan("cursor", path=target)
    target.write_text('{"changed": true}')
    with pytest.raises(InstallError, match="changed since planning"):
        apply(prepared)
    assert target.read_text() == '{"changed": true}'


def test_symlink_refused(tmp_path):
    target = tmp_path / "target.json"
    target.write_text("{}")
    link = tmp_path / "mcp.json"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("symbolic links unavailable")
    with pytest.raises(InstallError, match="symbolic link"):
        plan("cursor", path=link)
    assert target.read_text() == "{}"


def test_kilo_existing_global_config_selection(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    config = tmp_path / "kilo" / "kilo.json"
    config.parent.mkdir()
    config.write_text("{}")
    assert plan("kilo-code", workspace=True).path == config
    other = config.with_suffix(".jsonc")
    other.write_text("{}")
    with pytest.raises(InstallError, match="Multiple Kilo configuration"):
        plan("kilo-code", workspace=True)
    assert plan("kilo-code", workspace=True, path=other).path == other


@pytest.mark.parametrize("original", [
    '[mcp_servers."docharvest"]\ncommand = "old"\n',
    '[mcp_servers.docharvest] # keep\ncommand = "old"\n',
    'mcp_servers = { other = { command = "other" } }\n',
])
def test_toml_ambiguous_write_fails_closed(tmp_path, original):
    target = tmp_path / "config.toml"
    target.write_text(original)
    with pytest.raises(InstallError):
        plan("codex", path=target, force=True)
    assert target.read_text() == original


def test_toml_exact_existing_idempotence(tmp_path):
    target = tmp_path / "config.toml"
    apply(plan("codex", path=target))
    assert not plan("codex", path=target).changed


@pytest.mark.parametrize("original", [
    '"extensions":\n  old:\n    name: old\n',
    "extensions:\n  'docharvest':\n    name: old\n",
    "extensions: {old: {name: old}}\n",
    "extensions:\n  old:\n    name: old\nextensions: {}\n",
])
def test_yaml_ambiguous_representation_fails_closed(tmp_path, original):
    target = tmp_path / "config.yaml"
    target.write_text(original)
    with pytest.raises(InstallError):
        plan("goose", path=target)
    assert target.read_text() == original
