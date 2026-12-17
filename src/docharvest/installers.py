"""MCP client configuration writers, install planning, and deeplinks.

The installer deliberately models configuration *families* rather than making
one bespoke writer per client.  Client paths and root keys stay in a small,
reviewable table so an unsupported or unverified client fails closed.

``docharvest init`` and ``docharvest setup`` both go through :func:`plan` and
:func:`apply` here; ``setup`` additionally maps OS-specific user-level paths
(Claude Desktop on Windows/macOS, Cursor, Windsurf) through :func:`client_path`.
"""
from __future__ import annotations

import base64
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping
from urllib.parse import quote

from .io_utils import atomic_write_text


@dataclass(frozen=True)
class ServerSpec:
    """The local or remote server registration emitted for a client."""

    command: str = "docharvest"
    args: tuple[str, ...] = ("mcp",)
    env: Mapping[str, str] = field(default_factory=dict)
    url: str | None = None

    @property
    def remote(self) -> bool:
        return self.url is not None


@dataclass(frozen=True)
class ClientSpec:
    """Known configuration contract for one MCP client."""

    name: str
    family: str
    paths: tuple[str, ...]
    key: str = "mcpServers"
    supports_remote: bool = True
    deeplink_host: str | None = None
    command_hint: str | None = None


_CLIENTS: dict[str, ClientSpec] = {
    "claude-desktop": ClientSpec("claude-desktop", "json", ("~/.config/Claude/claude_desktop_config.json",)),
    "claude-code": ClientSpec("claude-code", "json", ("~/.claude.json",)),
    "cursor": ClientSpec("cursor", "json", (".cursor/mcp.json",)),
    "cursor-cli": ClientSpec("cursor-cli", "json", (".cursor/mcp.json",)),
    "vscode": ClientSpec("vscode", "json", (".vscode/mcp.json",), key="servers"),
    "windsurf": ClientSpec("windsurf", "json", ("~/.codeium/windsurf/mcp_config.json",)),
    "copilot-cli": ClientSpec("copilot-cli", "json", ("~/.copilot/mcp-config.json",)),
    "qwen-code": ClientSpec("qwen-code", "json", ("~/.qwen/settings.json",)),
    "zoo-code": ClientSpec("zoo-code", "json", (".roo/mcp.json",)),
    "warp": ClientSpec("warp", "json", ("~/.warp/.mcp.json",)),
    "junie": ClientSpec("junie", "json", (".junie/mcp/mcp.json", "~/.junie/mcp/mcp.json")),
    "gemini": ClientSpec("gemini", "json", ("~/.gemini/settings.json",)),
    "antigravity": ClientSpec("antigravity", "json", ("~/.gemini/config/mcp_config.json",)),
    "openhands": ClientSpec("openhands", "json", ("~/.openhands/mcp.json",)),
    "firebase-studio": ClientSpec("firebase-studio", "json", (".idx/mcp.json",)),
    "tabnine": ClientSpec("tabnine", "json", (".tabnine/mcp_servers.json",)),
    "kiro": ClientSpec("kiro", "json", (".kiro/settings/mcp.json",), deeplink_host="kiro"),
    "kilo-code": ClientSpec("kilo-code", "a_prime", ("~/.config/kilo/kilo.jsonc",), key="mcp"),
    "opencode": ClientSpec("opencode", "a_prime", ("opencode.json",), key="mcp"),
    "posit": ClientSpec("posit", "a_prime", ("~/.posit/assistant/settings.json",), key="mcpServers"),
    "codex": ClientSpec("codex", "toml", ("~/.codex/config.toml",), key="mcp_servers"),
    "mistral-vibe": ClientSpec("mistral-vibe", "toml", ("~/.vibe/config.toml",), key="mcp_servers"),
    "grok": ClientSpec("grok", "toml", ("~/.grok/config.toml",), key="mcp_servers"),
    "goose": ClientSpec("goose", "yaml", ("~/.config/goose/config.yaml",), key="extensions"),
    "continue": ClientSpec("continue", "yaml", (".continue/config.yaml",), key="mcpServers"),
    "trae": ClientSpec("trae", "deeplink", (), deeplink_host="trae"),
    "chatbox": ClientSpec("chatbox", "deeplink", (), deeplink_host="chatbox"),
    "raycast": ClientSpec("raycast", "deeplink", (), deeplink_host="raycast"),
    "msty": ClientSpec("msty", "deeplink", (), deeplink_host="msty"),
    "amazon-q-cli": ClientSpec(
        "amazon-q-cli", "command", (), command_hint="qchat mcp add docharvest -- docharvest mcp"
    ),
}

_ALIASES = {
    "claude": "claude-code",
    "claude-desktop": "claude-desktop",
    "copilot": "copilot-cli",
    "qwen": "qwen-code",
    "kilo": "kilo-code",
    "zoo": "zoo-code",
    "amazon-q": "amazon-q-cli",
}


def client_names() -> tuple[str, ...]:
    """Return supported client ids in stable order."""
    return tuple(sorted(_CLIENTS))


def get_client(name: str) -> ClientSpec:
    """Resolve a client id or raise a useful error for unknown clients."""
    normalized = name.strip().lower()
    normalized = _ALIASES.get(normalized, normalized)
    try:
        return _CLIENTS[normalized]
    except KeyError as exc:
        choices = ", ".join(client_names())
        raise ValueError(f"Unsupported MCP client {name!r}. Choose one of: {choices}") from exc


def _local_payload(client: ClientSpec, spec: ServerSpec) -> dict[str, object]:
    if spec.remote:
        raise ValueError("A remote ServerSpec cannot be rendered as a local config")
    payload: dict[str, object] = {}
    if client.name == "vscode":
        # VS Code requires an explicit transport discriminator.
        payload["type"] = "stdio"
    payload["command"] = spec.command
    if spec.args:
        payload["args"] = list(spec.args)
    if spec.env:
        payload["env"] = dict(spec.env)
    return payload


def _a_prime_payload(spec: ServerSpec) -> dict[str, object]:
    if spec.remote:
        payload: dict[str, object] = {"type": "remote", "url": spec.url}
    else:
        payload = {"type": "local", "command": [spec.command, *spec.args]}
        if spec.env:
            payload["environment"] = dict(spec.env)
    return payload


def _standard_payload(client: ClientSpec, spec: ServerSpec) -> dict[str, object]:
    if spec.remote:
        return {"url": spec.url}
    return _local_payload(client, spec)


def _strip_jsonc(text: str) -> str:
    """Strip ``//`` line comments, ``/* */`` block comments, and trailing commas.

    Uses a string-literal-aware scanner so URLs (``"https://..."``) and comment
    tokens inside quoted JSON strings are never modified.
    """
    out: list[str] = []
    n = len(text)
    i = 0
    in_string = False
    while i < n:
        ch = text[i]
        if in_string:
            out.append(ch)
            if ch == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if ch == '"':
                in_string = False
            i += 1
            continue

        if ch == '"':
            in_string = True
            out.append(ch)
            i += 1
        elif text[i : i + 2] == "//":
            i += 2
            while i < n and text[i] not in ("\r", "\n"):
                i += 1
        elif text[i : i + 2] == "/*":
            end = text.find("*/", i + 2)
            if end == -1:
                break
            for c in text[i : end + 2]:
                if c == "\n":
                    out.append("\n")
            i = end + 2
        else:
            out.append(ch)
            i += 1

    cleaned = "".join(out)
    result: list[str] = []
    m = len(cleaned)
    j = 0
    in_string = False
    while j < m:
        ch = cleaned[j]
        if in_string:
            result.append(ch)
            if ch == "\\" and j + 1 < m:
                result.append(cleaned[j + 1])
                j += 2
                continue
            if ch == '"':
                in_string = False
            j += 1
            continue

        if ch == '"':
            in_string = True
            result.append(ch)
            j += 1
        elif ch == ",":
            k = j + 1
            while k < m and cleaned[k] in " \t\r\n":
                k += 1
            if k < m and cleaned[k] in "}]":
                j += 1
                continue
            result.append(ch)
            j += 1
        else:
            result.append(ch)
            j += 1

    return "".join(result)


def _parse_json(text: str, *, jsonc: bool = False) -> dict[str, object]:
    if not text.strip():
        return {}
    raw = _strip_jsonc(text) if jsonc else text
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Existing configuration is not valid JSON{'C' if jsonc else ''}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError("Existing configuration root must be an object")
    return value


def _render_json(
    client: ClientSpec,
    spec: ServerSpec,
    existing: str | None,
    *,
    force: bool = False,
) -> str:
    data = _parse_json(existing or "", jsonc=client.family == "a_prime")
    root = data.setdefault(client.key, {})
    if not isinstance(root, dict):
        raise ValueError(f"Configuration key {client.key!r} must contain an object")
    if "docharvest" in root and not force:
        raise ValueError(
            "docharvest is already registered in this configuration; "
            "use --force to replace the existing entry"
        )
    root["docharvest"] = (
        _a_prime_payload(spec) if client.family == "a_prime" else _standard_payload(client, spec)
    )
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _toml_value(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{k} = {_toml_value(v)}" for k, v in value.items()) + "}"
    raise TypeError(f"Unsupported TOML value: {value!r}")


def _render_toml(
    client: ClientSpec, spec: ServerSpec, existing: str | None, *, force: bool = False
) -> str:
    text = (existing or "").rstrip()
    duplicate = re.compile(r"(?ms)^\[mcp_servers\.docharvest\]\s*$.*?(?=^\[|\Z)")
    if duplicate.search(text):
        if not force:
            raise ValueError("docharvest is already registered in this TOML file; use --force to replace it")
        text = duplicate.sub("", text).rstrip()
    text += "\n\n" if text else ""
    if spec.remote:
        lines = ["[mcp_servers.docharvest]", f"url = {_toml_value(spec.url or '')}"]
    else:
        lines = [
            "[mcp_servers.docharvest]",
            f"command = {_toml_value(spec.command)}",
            f"args = {_toml_value(spec.args)}",
        ]
        if spec.env:
            lines.append(f"env = {_toml_value(spec.env)}")
    return text + "\n".join(lines) + "\n"


def _yaml_scalar(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_yaml_scalar(v) for v in value) + "]"
    raise TypeError(f"Unsupported YAML value: {value!r}")


def _render_yaml(
    client: ClientSpec, spec: ServerSpec, existing: str | None, *, force: bool = False
) -> str:
    entry_lines = ["  docharvest:", "    name: docharvest"]
    if spec.remote:
        entry_lines.append(f"    uri: {_yaml_scalar(spec.url or '')}")
    else:
        entry_lines.extend(
            [
                "    type: stdio",
                f"    cmd: {_yaml_scalar(spec.command)}",
                f"    args: {_yaml_scalar(spec.args)}",
            ]
        )
        if spec.env:
            entry_lines.append("    env:")
            entry_lines.extend(f"      {key}: {_yaml_scalar(value)}" for key, value in spec.env.items())

    raw = (existing or "").rstrip()
    if not raw:
        return "\n".join([client.key + ":", *entry_lines]) + "\n"

    lines = raw.splitlines()
    top_key_re = re.compile(rf"^{re.escape(client.key)}:\s*(.*)$")
    key_idx: int | None = None
    for idx, line in enumerate(lines):
        m = top_key_re.match(line)
        if not m:
            continue
        remainder = m.group(1).strip()
        if remainder.startswith("#") or remainder == "":
            key_idx = idx
            break
        if remainder == "{}" or remainder.startswith("{} #") or remainder.startswith("{}#"):
            lines[idx] = f"{client.key}:"
            key_idx = idx
            break
        raise ValueError(f"Configuration key {client.key!r} must be a mapping")

    if key_idx is None:
        duplicate = re.compile(r"(?ms)^  docharvest:\s*$.*?(?=^(?:\S|  \S)|\Z)")
        if duplicate.search(raw):
            if not force:
                raise ValueError("docharvest is already registered in this YAML file; use --force to replace it")
            raw = duplicate.sub("", raw).rstrip()
        prefix = (raw + "\n") if raw else ""
        return prefix + "\n".join([client.key + ":", *entry_lines]) + "\n"

    block_end = len(lines)
    for idx in range(key_idx + 1, len(lines)):
        line = lines[idx]
        if line.strip() and not line.lstrip().startswith("#") and not line[0].isspace():
            block_end = idx
            break

    dup_re = re.compile(r"^([ \t]+)docharvest:\s*(?:#.*)?$")
    j = key_idx + 1
    while j < block_end:
        dm = dup_re.match(lines[j])
        if dm:
            if not force:
                raise ValueError("docharvest is already registered in this YAML file; use --force to replace it")
            indent_len = len(dm.group(1))
            sub_end = j + 1
            while sub_end < block_end:
                sub_line = lines[sub_end]
                if not sub_line.strip() or sub_line.lstrip().startswith("#"):
                    sub_end += 1
                    continue
                if len(sub_line) - len(sub_line.lstrip()) > indent_len:
                    sub_end += 1
                    continue
                break
            del lines[j:sub_end]
            block_end -= sub_end - j
            continue
        j += 1

    insert_at = block_end
    while insert_at > key_idx + 1 and not lines[insert_at - 1].strip():
        insert_at -= 1

    merged = lines[:insert_at] + entry_lines + lines[insert_at:]
    return "\n".join(merged).rstrip() + "\n"


def render_config(
    client: ClientSpec,
    spec: ServerSpec,
    existing: str | None = None,
    *,
    force: bool = False,
) -> str:
    """Render a merged client config without touching the filesystem."""
    if client.family in {"json", "a_prime"}:
        return _render_json(client, spec, existing, force=force)
    if client.family == "toml":
        return _render_toml(client, spec, existing, force=force)
    if client.family == "yaml":
        return _render_yaml(client, spec, existing, force=force)
    raise ValueError(f"Client family {client.family!r} is not writable")


def build_deeplink(host: str, spec: ServerSpec) -> str:
    """Build a host-specific install link without embedding credentials."""
    if spec.remote:
        payload: dict[str, object] = {"url": spec.url}
    else:
        payload = {"command": spec.command, "args": list(spec.args)}
    encoded = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    templates = {
        "trae": "trae://mcp-import?config={}",
        "chatbox": "chatbox://mcp/install?server={}",
        "raycast": "raycast://extensions/mcp/install?config={}",
        "msty": "msty://mcp/import?config={}",
        "kiro": "kiro://mcp/install?config={}",
    }
    try:
        return templates[host].format(quote(encoded, safe=""))
    except KeyError as exc:
        raise ValueError(f"Unsupported deeplink host {host!r}") from exc


def target_path(client: ClientSpec, *, cwd: Path | None = None) -> Path | None:
    """Return the first writable path, or ``None`` for UI/command clients."""
    if not client.paths:
        return None
    base = (cwd or Path.cwd()).resolve()
    candidate = Path(client.paths[0]).expanduser()
    return candidate if candidate.is_absolute() else base / candidate


# ── One-command installer (folded from mcpinstall.py) ───────────────────


class InstallError(RuntimeError):
    """A reversible, user-facing installer failure."""


#: JSON family supported by ``docharvest setup``.
FAMILY_A_CLIENTS = ("claude-code", "claude-desktop", "cursor", "vscode", "windsurf")


def _platform_name(platform: str | None = None) -> str:
    if platform:
        return platform
    if os.name == "nt":
        return "windows"
    if sys.platform == "darwin":
        return "darwin"
    return "linux"


def _home(home: str | Path | None = None) -> Path:
    return Path(home).expanduser() if home is not None else Path.home()


def client_path(
    client: str,
    *,
    home: str | Path | None = None,
    cwd: str | Path | None = None,
    platform: str | None = None,
) -> Path:
    """OS-aware config path for a supported client (user-level install).

    Windows Claude Desktop uses ``%APPDATA%\\Claude``, macOS uses
    ``~/Library/Application Support/Claude``; VS Code is workspace-scoped.
    """
    client = client.strip().lower()
    if client not in FAMILY_A_CLIENTS:
        raise InstallError(
            f"{client!r} is not in the setup family. Supported: "
            + ", ".join(FAMILY_A_CLIENTS)
        )
    home_path = _home(home)
    cwd_path = Path(cwd).expanduser() if cwd is not None else Path.cwd()
    plat = _platform_name(platform)

    if client == "claude-code":
        return home_path / ".claude.json"
    if client == "claude-desktop":
        if plat == "windows":
            appdata = Path(os.environ.get("APPDATA") or home_path / "AppData" / "Roaming")
            return appdata / "Claude" / "claude_desktop_config.json"
        if plat == "darwin":
            return (
                home_path
                / "Library"
                / "Application Support"
                / "Claude"
                / "claude_desktop_config.json"
            )
        return home_path / ".config" / "Claude" / "claude_desktop_config.json"
    if client == "cursor":
        return home_path / ".cursor" / "mcp.json"
    if client == "windsurf":
        return home_path / ".codeium" / "windsurf" / "mcp_config.json"
    # vscode: workspace-scoped by convention.
    return cwd_path / ".vscode" / "mcp.json"


def payload(client: str) -> dict[str, object]:
    """The local ``mcpServers`` entry written for one client."""
    return _standard_payload(get_client(client), ServerSpec())


@dataclass(frozen=True)
class Plan:
    """A rendered, not-yet-written configuration change."""

    client: str
    path: Path
    existing: str | None
    rendered: str
    spec: ServerSpec = field(default_factory=ServerSpec)

    @property
    def changed(self) -> bool:
        return self.existing != self.rendered

    @property
    def key(self) -> str:
        return get_client(self.client).key


def _parse_install_config(text: str, path: Path) -> dict:
    if not text.strip():
        return {}
    try:
        value = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InstallError(
            f"Existing configuration {path} is not valid JSON ({exc}); "
            "leaving it untouched."
        ) from exc
    if not isinstance(value, dict):
        raise InstallError(f"Configuration root in {path} must be an object.")
    return value


def plan(
    client: str,
    *,
    path: str | Path | None = None,
    force: bool = False,
    home: str | Path | None = None,
    cwd: str | Path | None = None,
    platform: str | None = None,
    workspace: bool = False,
    spec: ServerSpec | None = None,
) -> Plan:
    """Compute the merge without touching the filesystem."""
    client = client.strip().lower()
    spec = spec or ServerSpec()
    client_spec = get_client(client)
    if workspace:
        if client_spec.name == "claude-desktop":
            # Claude Desktop has no project-scoped config; its static table
            # path is Unix-only, so use the OS-aware resolver even when the
            # caller asked for a workspace install.
            target = client_path(client, home=home, cwd=cwd, platform=platform)
        else:
            target = target_path(client_spec, cwd=Path(cwd) if cwd is not None else None)
            if target is None:
                raise InstallError(f"{client} has no writable configuration path")
    elif path is not None:
        target = Path(path)
    else:
        target = client_path(client, home=home, cwd=cwd, platform=platform)

    existing = target.read_text(encoding="utf-8") if target.exists() else None
    try:
        rendered = render_config(client_spec, spec, existing, force=force)
    except ValueError as exc:
        raise InstallError(str(exc)) from exc
    return Plan(client=client, path=target, existing=existing, rendered=rendered, spec=spec)


def verify(path: Path, client: str) -> None:
    """Re-read *path* and assert the entry round-trips."""
    client_name = client.strip().lower()
    spec = get_client(client_name)
    data = _parse_install_config(path.read_text(encoding="utf-8"), path)
    entry = data.get(spec.key, {}).get("docharvest")
    if not isinstance(entry, dict):
        raise InstallError("Verification failed: docharvest entry missing after write.")
    if entry.get("url"):
        return
    if spec.family == "a_prime":
        command = entry.get("command")
        if not isinstance(command, list) or command[:2] != ["docharvest", "mcp"]:
            raise InstallError("Verification failed: unexpected command after write.")
        return
    if entry.get("command") != "docharvest":
        raise InstallError("Verification failed: unexpected command after write.")
    if list(entry.get("args") or []) != ["mcp"]:
        raise InstallError("Verification failed: unexpected args after write.")


def apply(plan: Plan) -> None:
    """Write atomically, verify JSON, and restore the original bytes on failure."""
    backup = plan.path.read_bytes() if plan.path.exists() else None
    atomic_write_text(plan.path, plan.rendered)
    client = get_client(plan.client)
    if client.family not in {"json", "a_prime"}:
        return
    try:
        verify(plan.path, plan.client)
    except Exception:
        if backup is None:
            try:
                plan.path.unlink()
            except OSError:
                pass
        else:
            atomic_write_text(plan.path, backup.decode("utf-8"))
        raise


def detect(
    *, home: str | Path | None = None, cwd: str | Path | None = None
) -> dict[str, Path | None]:
    """Report-only detection: existing config paths for the setup family."""
    found: dict[str, Path | None] = {}
    for client in FAMILY_A_CLIENTS:
        try:
            candidate = client_path(client, home=home, cwd=cwd)
        except InstallError:
            candidate = None
        found[client] = candidate if candidate and candidate.exists() else None
    return found
