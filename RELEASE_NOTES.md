# DocHarvest v11.6.1

A security, correctness, and packaging release from the Thermos remediation audit. Capture formats, the storage layout, CLI commands, and MCP tool names are unchanged; this release closes gaps between the documented contracts and the shipped behavior.

### 🐛 Bug Fixes & Hardening

- **Loopback RPC hardening.** The GUI bridge now enforces a 22-method allowlist,
  requires a per-process session token for no-Origin POSTs, rejects request
  bodies over 1 MB, and serializes shared bridge state under a lock.

- **Export confinement.** `export_doc` validates the domain and format before
  touching the output root and registers only the exact artifact files it
  wrote. File/folder helpers remain confined to the library.

- **Discovery errors are visible.** URL discovery receives the shared HTTP
  session and no longer swallows every exception.

- `read_doc` reports a missing requested path or version as `found: false`
  instead of silently returning `docs.md`; version-aware page reads work.

- `export_docs` implements `format="pdf"` and rejects unsupported formats
  explicitly instead of returning Markdown.

- Tools are registered by profile at startup rather than by mutating
  `mcp._tool_manager`. The default profile is `full` (12 tools), matching
  `server.json`, `SKILL.md`, and the bundled skill; `--mcp --profile` forwards
  to the server.

- `find_docs` matches only `domain`, `url`, `title`, and `provider`.

- Batch captures complete per item without waiting for the 10-minute timeout,
  error banners dismiss, and Diff/Export views stay in sync with the selected
  domain.

- Counts no longer render `undefined`; Mermaid graphs use collision-free IDs,
  escaped labels, real matched edges, and no fabricated `contains` links.

- One `CAPTURE_DEFAULTS` schema drives CLI, config, bridge, engine, TUI, and GUI
  defaults. `--render` no longer overwrites config presets, `--output local
  --rag` reads the local page tree, and cancellation returns promptly without
  reporting an abort after post-persistence events.

- The TUI exposes render and cancel-check parity with the CLI/bridge.

- Initial `save_doc` materializes `versions/v1.0.0.md` and standardizes the
  `v` prefix; snapshots compare against the latest pointer, and reconciliation
  no longer loses an explicit latest version.

- Domain locks use canonical domains; JSONL, PDF, and snapshot diffs share one
  export path; Unicode PDF text and HTML escaping are correct.

- Revalidation stores only validators and resolves `304` bodies from the stored
  page tree, with delete/rename cleanup. Multiline TOML merges preserve existing
  comments and settings.

- Provider extraction and discovery live in the base provider and shared
  `utils.discovery`; the code-fence splitter handles both ``` and `~~~` fences
  across search, graph, TUI, and security; the doc graph caches by mtime.


### ⚡ Performance & Architecture

- The `docharvest setup` JSON installer is folded into `installers.py`; `init`
  and `setup` share one planner/writer with OS-aware Claude Desktop, Cursor, and
  Windsurf paths, dry-run/apply, `--force`, and parse-back rollback.

- `python -m docharvest` now propagates the CLI exit code.

- Release artifacts use the `docharvest-*` names, the Docker entrypoint is
  `docharvest`, and the compose image tag tracks the package version.

- CI now runs the showcase test suite and the frontend node tests.

- Stale audit/spike artifacts, the broken `impeccable` hooks/agents, and the
  `repomix-architecture.xml` exception in the naming-drift test.


---
**Full Changelog**: https://github.com/RohannShetty/DocHarvest/compare/v11.6.0...v11.6.1
