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
    "pi": ClientSpec("pi", "json", (".pi/mcp.json",), supports_remote=False),
    "kimi-code": ClientSpec("kimi-code", "json", (".kimi-code/mcp.json",), supports_remote=False),
    "minimax-code": ClientSpec("minimax-code", "json", (".mcp.json",), supports_remote=False),
    "omp": ClientSpec("omp", "json", (".omp/mcp.json",), supports_remote=False),
    "openclaw": ClientSpec(
        "openclaw", "command", (), supports_remote=False,
        command_hint="openclaw mcp add docharvest --command docharvest --arg mcp",
    ),
    "codebuddy": ClientSpec(
        "codebuddy", "command", (), supports_remote=False,
        command_hint="codebuddy mcp add --scope project docharvest -- docharvest mcp",
    ),
    "qoder": ClientSpec(
        "qoder", "command", (), supports_remote=False,
        command_hint="qoder mcp add docharvest -- docharvest mcp",
    ),
    "hermes": ClientSpec(
        "hermes", "manual", (), supports_remote=False,
        command_hint=(
            "Merge this entry into mcp_servers in ~/.hermes/config.yaml "
            "(do not replace the file):\n"
            "mcp_servers:\n  docharvest:\n    command: docharvest\n    args: [mcp]"
        ),
    ),
    "deepseek-harness": ClientSpec(
        "deepseek-harness", "manual", (), supports_remote=False,
        command_hint=(
            "Open MCP settings in the intended DeepSeek Harness profile. "
            "Add a local stdio server named docharvest, command docharvest, "
            "argument mcp. Confirm the profile and tool permissions."
        ),
    ),
    "workbuddy": ClientSpec(
        "workbuddy", "manual", (), supports_remote=False,
        command_hint=(
            "Use WorkBuddy's custom MCP connector setup (connector-meta.json "
            "and mcp.json). Define exactly one server in mcp.json:\n"
            '{"mcpServers":{"docharvest":{"type":"stdio","command":"docharvest","args":["mcp"]}}}\n'
            "Use a local connector environment with DocHarvest installed."
        ),
    ),
    "zcode": ClientSpec(
        "zcode", "manual", (), supports_remote=False,
        command_hint=(
            "In a trusted ZCode workspace, open Settings > MCP Servers (MCP Services) and add a "
            "local stdio server: name docharvest, command docharvest, "
            "arguments [mcp]. Review trust before enabling."
        ),
    ),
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
    "oh-my-pi": "omp",
    "hermes-agent": "hermes",
    "dsh": "deepseek-harness",
    "codebuddy-cli": "codebuddy",
    "qoder-cli": "qoder",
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
    if client.name in {"vscode", "omp"}:
        # VS Code and OMP accept an explicit stdio transport discriminator.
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
                raise ValueError("Existing configuration has an unterminated JSONC comment")
            out.append(" ")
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
                previous = next((c for c in reversed(result) if not c.isspace()), "")
                if previous in {"", "{", "[", ","}:
                    raise ValueError("Existing configuration has invalid JSONC comma placement")
                j += 1
                continue
            result.append(ch)
            j += 1
        else:
            result.append(ch)
            j += 1

    return "".join(result)


def _reject_constant(value: str) -> None:
    raise ValueError("Existing configuration contains a non-standard JSON number")


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Existing configuration contains a duplicate JSON key")
        result[key] = value
    return result


def _jsonc_objects(text: str, key: str) -> tuple[int | None, int | None]:
    """Locate root and selected root-member opening braces in original text."""
    decoder = json.JSONDecoder()
    stack: list[str] = []
    root_at = nested_at = None
    previous_key = None
    i = 0
    while i < len(text):
        ch = text[i]
        if text[i:i + 2] == "//":
            while i < len(text) and text[i] not in "\r\n":
                i += 1
            continue
        if text[i:i + 2] == "/*":
            i = text.index("*/", i + 2) + 2
            continue
        if ch == '"':
            value, end = decoder.raw_decode(text, i)
            if len(stack) == 1:
                previous_key = value
            i = end
            continue
        if ch == "{":
            if not stack:
                root_at = i
            elif len(stack) == 1 and previous_key == key:
                nested_at = i
            stack.append(ch)
        elif ch == "[":
            stack.append(ch)
        elif ch in "}]":
            stack.pop()
        elif ch == "," and len(stack) == 1:
            previous_key = None
        i += 1
    return root_at, nested_at


def _parse_json(text: str, *, jsonc: bool = False) -> dict[str, object]:
    if not text.strip():
        return {}
    raw = _strip_jsonc(text) if jsonc else text
    try:
        value = json.loads(raw, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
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
    jsonc = client.family == "a_prime"
    data = _parse_json(existing or "", jsonc=jsonc)
    had_key = client.key in data
    root_nonempty = bool(data)
    root = data.setdefault(client.key, {})
    if not isinstance(root, dict):
        raise ValueError(f"Configuration key {client.key!r} must contain an object")
    new_entry = (
        _a_prime_payload(spec) if jsonc else _standard_payload(client, spec)
    )
    if client.name == "omp" and isinstance(data.get("disabledServers"), list) and "docharvest" in data["disabledServers"]:
        raise ValueError("docharvest is disabled in this configuration; enable it explicitly in OMP")
    replacing = "docharvest" in root
    if replacing and root["docharvest"] == new_entry:
        return existing or ""
    if replacing and not force:
        raise ValueError(
            "docharvest is already registered in this configuration; "
            "use --force to replace the existing entry"
        )
    if replacing and jsonc:
        try:
            _parse_json(existing or "")
        except ValueError:
            raise ValueError(
                "Cannot safely replace a conflicting JSONC entry; edit that entry in the client"
            ) from None
    had_entries = bool(root)
    root["docharvest"] = new_entry
    if jsonc and existing and existing.strip() and not replacing:
        root_at, nested_at = _jsonc_objects(existing, client.key)
        index = nested_at if had_key else root_at
        if index is None:
            raise ValueError("Cannot safely locate the JSONC insertion point")
        fragment = {"docharvest": new_entry} if had_key else {client.key: root}
        member = json.dumps(fragment, ensure_ascii=False)[1:-1]
        comma = "," if (had_entries if had_key else root_nonempty) else ""
        inserted = existing[:index + 1] + "\n  " + member + comma + "\n" + existing[index + 1:]
        if _parse_json(inserted, jsonc=True) != data:
            raise ValueError("Cannot safely insert into JSONC without changing existing values")
        return inserted
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _toml_value(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_toml_value(item) for item in value) + "]"
    if isinstance(value, Mapping):
        return "{" + ", ".join(f"{k} = {_toml_value(v)}" for k, v in value.items()) + "}"
    raise TypeError(f"Unsupported TOML value: {value!r}")


def _parse_toml(text: str) -> dict:
    try:
        import tomllib
    except ImportError:
        try:
            import tomli as tomllib
        except ImportError:
            raise ValueError("Cannot safely validate existing TOML without tomllib or tomli") from None
    try:
        return tomllib.loads(text)
    except ValueError:
        raise ValueError("Existing or rendered configuration is not valid TOML") from None


def _render_toml(
    client: ClientSpec, spec: ServerSpec, existing: str | None, *, force: bool = False
) -> str:
    text = (existing or "").rstrip()
    # A real parser guards against alternative table spellings, duplicate
    # keys and changes to unrelated settings. Without one, leave TOML edits
    # to the client rather than attempting an unverifiable write.
    data = _parse_toml(existing or "")
    root = data.setdefault(client.key, {})
    if not isinstance(root, dict):
        raise ValueError(f"Configuration key {client.key!r} must contain a table")
    expected = _standard_payload(client, spec)
    if not spec.remote:
        expected["args"] = list(spec.args)
    if "docharvest" in root:
        if root["docharvest"] == expected:
            return existing or ""
        if not force:
            raise ValueError("docharvest is already registered in this TOML file; use --force to replace it")
        duplicate = re.compile(r"(?ms)^\[mcp_servers\.docharvest\]\s*$.*?(?=^\[|\Z)")
        match = duplicate.search(text)
        if match is None:
            raise ValueError("Cannot safely replace this TOML registration; edit it in the client")
        # Refuse if the removed block contains comments, nested sections or
        # alternate representations not captured by a plain isolated table.
        if "#" in match.group(0):
            raise ValueError("Cannot safely replace a TOML registration with comments; edit it in the client")
        text = text[:match.start()] + text[match.end():]
        text = text.rstrip()
    root["docharvest"] = expected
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
    rendered = text + "\n".join(lines) + "\n"
    if _parse_toml(rendered) != data:
        raise ValueError("Cannot safely modify TOML without changing unrelated settings")
    return rendered


def _yaml_scalar(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value)
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_yaml_scalar(v) for v in value) + "]"
    raise TypeError(f"Unsupported YAML value: {value!r}")


def _guard_yaml(text: str, root_key: str) -> None:
    """Accept only the simple block-mapping subset handled by this writer.

    There is no YAML parser in the base dependency set. Refuse aliases,
    quoted keys, directives, block scalars, complex flow mappings, and
    ambiguous indentation rather than guessing their meaning.
    """
    mapping = re.compile(r"^( *)(?:- +)?([A-Za-z0-9_.-]+):(?: +(.+)| *)$")
    top_keys: set[str] = set()
    child_keys: set[str] = set()
    active = None
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        match = mapping.match(line)
        if match is None:
            raise ValueError("Cannot safely merge this YAML representation; use the client's native editor")
        indentation, key, value = match.groups()
        value = (value or "").strip()
        if value.startswith(("&", "*", "!", "|", ">", "{")) and value != "{}":
            raise ValueError("Cannot safely merge complex YAML values; use the client's native editor")
        if not indentation:
            if key in top_keys:
                raise ValueError("Existing YAML contains a duplicate root key")
            top_keys.add(key)
            active = key
        elif active == root_key:
            if len(indentation) < 2 or (len(indentation) > 2 and not child_keys) or line.startswith("  - "):
                raise ValueError("Cannot safely merge this YAML server mapping")
            if len(indentation) == 2:
                if key in child_keys:
                    raise ValueError("Existing YAML contains a duplicate server key")
                child_keys.add(key)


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
    _guard_yaml(raw, client.key)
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
        if remainder == "{}":
            lines[idx] = f"{client.key}:"
            key_idx = idx
            break
        raise ValueError(f"Configuration key {client.key!r} must be a mapping")

    if key_idx is None:
        duplicate = re.compile(r"(?ms)^  docharvest:\s*$.*?(?=^(?:\S|  \S)|\Z)")
        if duplicate.search(raw):
            raise ValueError("Cannot safely merge a docharvest key outside the expected YAML mapping")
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
            if lines[j:sub_end] == entry_lines:
                return existing or ""
            if not force:
                raise ValueError("docharvest is already registered in this YAML file; use --force to replace it")
            if any("#" in line for line in lines[j:sub_end]):
                raise ValueError("Cannot safely replace a commented YAML entry; use the client's native editor")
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
    if spec.remote and not client.supports_remote:
        raise ValueError(f"{client.name} route only supports local stdio registrations")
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
    if client.name == "kilo-code":
        config_home = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
        entries = tuple(config_home / "kilo" / name for name in ("kilo.json", "kilo.jsonc", "config.json"))
        existing = [p for p in entries if p.exists() or p.is_symlink()]
        if len(existing) > 1:
            raise InstallError("Multiple Kilo configuration files exist; select the intended one with --path")
        return existing[0] if existing else entries[1]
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
    if path is not None:
        target = Path(path).expanduser()
    elif workspace:
        if client_spec.name == "claude-desktop":
            # Claude Desktop has no project-scoped config; its static table
            # path is Unix-only, so use the OS-aware resolver even when the
            # caller asked for a workspace install.
            target = client_path(client, home=home, cwd=cwd, platform=platform)
        else:
            target = target_path(client_spec, cwd=Path(cwd) if cwd is not None else None)
            if target is None:
                raise InstallError(f"{client} has no writable configuration path")
    else:
        target = client_path(client, home=home, cwd=cwd, platform=platform)

    target = target.absolute()
    _guard_path(target)
    existing = target.read_bytes().decode("utf-8") if target.exists() else None
    try:
        rendered = render_config(client_spec, spec, existing, force=force)
    except ValueError as exc:
        raise InstallError(str(exc)) from exc
    return Plan(client=client, path=target, existing=existing, rendered=rendered, spec=spec)


def _guard_path(path: Path) -> None:
    # Refuse links at the target or in its parent chain. In particular, an
    # existing symlink must not be replaced by an atomic write.
    for part in (path, *path.parents):
        if part.is_symlink():
            raise InstallError("Refusing to write through a symbolic link")


def verify(path: Path, client: str, spec: ServerSpec | None = None) -> None:
    """Re-read *path* and assert the exact requested registration round-trips."""
    client_spec = get_client(client)
    spec = spec or ServerSpec()
    try:
        text = path.read_bytes().decode("utf-8")
        data = (
            _parse_toml(text) if client_spec.family == "toml"
            else _parse_json(text, jsonc=client_spec.family == "a_prime")
        )
    except ValueError as exc:
        raise InstallError("Verification failed: invalid configuration") from exc
    root = data.get(client_spec.key)
    expected = _a_prime_payload(spec) if client_spec.family == "a_prime" else _standard_payload(client_spec, spec)
    if client_spec.family == "toml" and not spec.remote:
        expected["args"] = list(spec.args)
    if not isinstance(root, dict) or root.get("docharvest") != expected:
        raise InstallError("Verification failed: unexpected DocHarvest registration after write.")


def apply(plan: Plan) -> None:
    """Write atomically, reject stale plans, verify JSON and roll back on failure."""
    _guard_path(plan.path)
    backup = plan.path.read_bytes() if plan.path.exists() else None
    expected = plan.existing.encode("utf-8") if plan.existing is not None else None
    if backup != expected:
        raise InstallError("Configuration changed since planning; run the installer again.")
    if not plan.changed:
        return
    atomic_write_text(plan.path, plan.rendered)
    client = get_client(plan.client)
    if client.family not in {"json", "a_prime", "toml"}:
        return
    try:
        verify(plan.path, plan.client, plan.spec)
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
