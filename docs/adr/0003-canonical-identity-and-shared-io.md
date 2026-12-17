# 0003 — Canonical identity and shared I/O leaf modules

- Status: Accepted
- Date: 2026-12-17

## Context

URL normalization, domain canonicalization, atomic text writes, and YAML frontmatter parsing used to live inside mid-stack modules (`providers/base.py` and `storage/manager.py`) or were re-implemented in individual callers.

That layout created three concrete problems:

- Importing identity or I/O helpers across layers risked import cycles between providers, storage, search, output writers, and interfaces.
- `normalize_url()` dropped the query component in `urlunparse()`, collapsing distinct query-parameterized pages (such as `/docs/api?page=2`) into one key, while `cli.py`, `engine.py`, `gui/bridge.py`, and `mcp/server.py` stripped `www.` prefixes with ad-hoc string logic.
- Four separate frontmatter parsers (`search/index.py`, `utils/export.py`, `revalidate.py`, and `mcp/server.py`) diverged on CRLF line endings and quoted YAML scalar values, and callers reached into private `StorageManager._domain_dir()` instead of a public method.

## Decision

Extract two stdlib-only leaf modules under `src/docharvest/` that import nothing from `docharvest.*`:

- `src/docharvest/identity.py` owns `normalize_url()`, `strip_www_prefix()`, `canonical_domain()`, `content_probe_url()`, `is_md_url()`, and `same_domain()`. `normalize_url()` keeps `p.query` as the fifth `urlunparse` element so query-parameterized pages stay distinct, while `content_probe_url()` strips queries for `<url>.md` export probes. `canonical_domain()` lowercases the host, strips a single leading `www.` and default `:80`/`:443` ports, and preserves custom ports.
- `src/docharvest/io_utils.py` owns `atomic_write_text()` (same-directory `tempfile.mkstemp`, `os.fsync`, `os.replace`, temp cleanup on failure) plus shared `parse_frontmatter()` and `frontmatter_value()`.

To keep backwards compatibility:

- `providers/base.py` re-exports all six identity functions.
- `storage/manager.py` re-exports `atomic_write_text` and exposes public `StorageManager.domain_dir(domain)` backed by `storage/path_names.py:domain_to_path_name()`, keeping `_domain_dir` as an alias.
- Internal callers use `canonical_domain()`, `domain_dir()`, and `io_utils` directly.

## Consequences

- Any layer (providers, storage, search, facade, CLI, TUI, GUI, or MCP) can share URL identity, atomic writes, and frontmatter parsing with zero import cycles.
- Query-string documentation routes remain distinct during crawl deduplication and storage indexing.
- Bug fixes to frontmatter parsing or atomic replacement happen in one module instead of four.
- `identity.py` and `io_utils.py` must stay stdlib-only; adding a `docharvest.*` import to either file re-introduces cycle risk.
