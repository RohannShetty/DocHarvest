"""GENERATED FILE - DO NOT EDIT.

Source: brand/tokens.json   Regenerate: node scripts/sync-brand-tokens.mjs
tests/test_brand_tokens.py fails if this file and the source disagree.
"""

from __future__ import annotations

#: Every corner in the brand is square.
RADIUS: str = "8px"

#: The two families the whole product is set in. A terminal or a native window
#: without them installed falls through the stack to the platform UI font rather
#: than rendering in a different voice.
FONTS: dict[str, tuple[str, ...]] = {
    "sans": (
        "Archivo",
        "ui-sans-serif",
        "system-ui",
        "sans-serif",
    ),
    "mono": (
        "Geist Mono",
        "ui-monospace",
        "SFMono-Regular",
        "Roboto Mono",
        "Menlo",
        "Monaco",
        "Consolas",
        "monospace",
    ),
}

#: Brand primitives per mode. "dark" is the default world; "light" is a real
#: second palette, not an inversion of the first.
TOKENS: dict[str, dict[str, str]] = {
    "dark": {
        "bond": "#0D1C19",
        "bond-2": "#142722",
        "bond-3": "#1B3029",
        "rule": "#30463D",
        "rule-strong": "#748D7D",
        "rule-subtle": "#21382F",
        "ink": "#F0F4ED",
        "ink-2": "#A4B6AD",
        "ink-3": "#93A79C",
        "match": "#C3E86B",
        "match-deep": "#ADD456",
        "match-subtle": "rgba(195, 232, 107, 0.10)",
        "alert": "#FFADAE",
        "ok": "#80D8AB",
        "warn": "#F4C77A",
        "paper": "#142722",
    },
    "light": {
        "bond": "#F6F5EF",
        "bond-2": "#FFFDF8",
        "bond-3": "#E9EDE3",
        "rule": "#DCE3D9",
        "rule-strong": "#75897A",
        "rule-subtle": "#E7EAE1",
        "ink": "#142A26",
        "ink-2": "#566B63",
        "ink-3": "#586D61",
        "match": "#22694E",
        "match-deep": "#15513C",
        "match-subtle": "rgba(34, 105, 78, 0.08)",
        "alert": "#A42830",
        "ok": "#17674A",
        "warn": "#8A4920",
        "paper": "#FFFDF8",
    },
}


def token(name: str, mode: str = "dark") -> str:
    """Return one brand primitive: token("bond") or token("match", "light")."""
    try:
        return TOKENS[mode][name]
    except KeyError as exc:  # pragma: no cover - a typo at a call site
        raise KeyError(
            f"unknown brand token {name!r} for mode {mode!r}; "
            f"known modes: {sorted(TOKENS)}, known tokens: {sorted(TOKENS[mode])}"
        ) from exc


def font_stack(kind: str) -> str:
    """Return a CSS font stack for FONTS ("sans" or "mono")."""
    try:
        families = FONTS[kind]
    except KeyError as exc:  # pragma: no cover - a typo at a call site
        raise KeyError(
            f"unknown font stack {kind!r}; known stacks: {sorted(FONTS)}"
        ) from exc
    return ", ".join(f'"{name}"' if " " in name else name for name in families)
