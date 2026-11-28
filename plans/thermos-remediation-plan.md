# Thermos Remediation Plan (DocHarvest v11.6.0)

Goal: fix the broken, fragile, and bloated subsystems found in the `/thermos` audit of `ribbonworm` (`4fa87be`) in small, independently verifiable units.

## Landing Order and Dependencies

1. **P1 (Security and RPC boundary)** — independent, lands first.
   - Files: `src/docharvest/gui/server.py`, `src/docharvest/gui/bridge.py`, `tests/test_gui_server.py`, `tests/test_gui_config_bridge.py`
2. **P2 (GUI Capture Studio batch queue and state sync)** — independent of P1.
   - Files: `frontend/src/views/CaptureStudio/index.tsx`, `frontend/src/views/CaptureStudio/hooks/useCaptureStream.ts`, `frontend/src/views/CaptureStudio/hooks/useBatchQueue.ts`, `frontend/src/views/CaptureStudio/components/CompletionBanner.tsx`, `frontend/src/App.tsx`, `frontend/src/views/DiffView.tsx`, `frontend/src/views/ExportView.tsx`, `frontend/src/views/LibraryView.tsx`
3. **P3 (MCP contract, profile registration, and CLI forwarding)** — independent of P1/P2.
   - Files: `src/docharvest/mcp/server.py`, `src/docharvest/tool_profiles.py`, `src/docharvest/cli.py`, `pyproject.toml`, `tests/test_mcp_server.py`, `tests/test_tool_profiles.py`
4. **P4 (CLI/TUI parity, engine cancellation, and shared defaults)** — independent of P1/P2/P3.
   - Files: `src/docharvest/cli.py`, `src/docharvest/api.py`, `src/docharvest/engine.py`, `src/docharvest/utils/config.py`, `src/docharvest/tui/engine_protocol.py`, `src/docharvest/tui/real_engine.py`, `src/docharvest/tui/screens/wizard.py`, `frontend/src/views/CaptureStudio/hooks/useCaptureConfig.ts`
5. **P5 (Storage `v1.0.0` materialization, locks, and unified export)** — depends on P1 touching `bridge.py`.
   - Files: `src/docharvest/storage/manager.py`, `src/docharvest/storage/versioning.py`, `src/docharvest/utils/export.py`, `src/docharvest/gui/bridge.py`, `src/docharvest/revalidate.py`
6. **P6 (Provider consolidation and code-fence aware Markdown splitting)** — independent of P1–P5.
   - Files: `src/docharvest/providers/base.py`, `src/docharvest/providers/*.py`, `src/docharvest/utils/discovery.py`, `src/docharvest/search/index.py`, `src/docharvest/search/graph.py`, `src/docharvest/security.py`, `frontend/src/components/MarkdownViewer.tsx`
7. **P7 (MCP installer consolidation, packaging, CI, and repo cleanup)** — lands last after code paths settle.
   - Files: `src/docharvest/installers.py`, `src/docharvest/mcpinstall.py` (delete), `build_exe.py`, `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, `scripts/generate_release_notes.py`, `brand/tokens.json`, `docs/lib/stats.ts`, `frontend/src/views/InAppDocsView.tsx`, `frontend/src/components/CommandMenu.tsx`, `tests/test_naming_drift.py`, `tests/test_version_drift.py`, plus stale root artifacts.

---

## P1: Lock Down Localhost RPC and `export_doc` Confinement

- [x] **Depends on:** None
- [ ] **Files:** `src/docharvest/gui/server.py`, `src/docharvest/gui/bridge.py`, `tests/test_gui_server.py`, `tests/test_gui_config_bridge.py`
- [ ] **Change:**
  - Replace dynamic `getattr(bridge, method_name)` dispatch in `gui/server.py` with an explicit RPC allowlist of public bridge methods.
  - Require `pywebview`'s session token (`webview.token` / `window.pywebview.token`) on `POST /api/<method>` requests and reject requests missing a valid `Origin` or session token.
  - Cap `Content-Length` on `POST` bodies (for example 1 MB) before reading `self.rfile`.
  - Protect shared `ApiBridge` state (`_extra_roots`, `_last_run`, `_event_listeners`) with a `threading.Lock`.
  - In `bridge.py:export_doc`, validate `domain` and `format_type` before creating `out_base`, and stop adding arbitrary `custom_path` roots to `self._extra_roots` for `read_file` / `open_file`.
  - Fix `bridge.py:detect()` to pass `sess` into `p.discover_urls(url, sess)`, remove the broad `except Exception: pass`, and enforce the 2-arg signature in `FakeProvider`.
- [ ] **Result:** Unauthenticated local processes cannot read or execute arbitrary files via `export_doc`, internal bridge methods are unreachable over HTTP, and GUI `site_versions` detection works.
- [ ] **Verify:**
  - Unit: `pytest tests/test_gui_server.py tests/test_gui_config_bridge.py tests/test_gui_bridge.py` (add negative tests for unallowlisted methods, missing token, oversized body, and `export_doc` with invalid `domain`).
  - Live: Start the GUI server and confirm `POST /api/cleanup` returns 404/403 and `ApiBridge.detect` returns non-empty `site_versions` on a versioned fixture.

---

## P2: Fix GUI Capture Studio Batch Queue, Dismiss, and View State Sync

- [x] **Depends on:** None
- [ ] **Files:** `frontend/src/views/CaptureStudio/index.tsx`, `frontend/src/views/CaptureStudio/hooks/useCaptureStream.ts`, `frontend/src/views/CaptureStudio/hooks/useBatchQueue.ts`, `frontend/src/views/CaptureStudio/components/CompletionBanner.tsx`, `frontend/src/App.tsx`, `frontend/src/views/DiffView.tsx`, `frontend/src/views/ExportView.tsx`, `frontend/src/views/LibraryView.tsx`
- [ ] **Change:**
  - Unify `useCaptureStream` and `useBatchQueue` so `BatchController` receives `markComplete(data)` on completion instead of passing `batchControllerRef: undefined`.
  - Clear `captureError` inside `CompletionBanner` `onDismiss`, and wire `onOpenDiff` and `onOpenExport` in `App.tsx`.
  - Sync `selectedDomain` in `DiffView.tsx` and `ExportView.tsx` via `useEffect` when `library` loads asynchronously.
  - Replace `item.snapshot_count || item.snapshots?.length || 1` with `item.snapshot_count ?? item.snapshots?.length ?? 0` in `DiffView.tsx` and `LibraryView.tsx`.
  - Fix `DiffView.tsx` Mermaid generation: hash or sanitize full node IDs without 20-char prefix collisions, escape `[`/`]` in labels, filter edges to rendered nodes, and return real matched edges from `DocGraph.query()` instead of fabricating `-.->|contains|` links.
- [ ] **Result:** Batch captures complete immediately per item instead of timing out at 10 minutes, error banners dismiss, and `DiffView`/`ExportView` render accurate domains, counts, and Mermaid graphs.
- [ ] **Verify:**
  - Unit: `npm run lint`, `npx tsc --noEmit`, and run `frontend/src/lib/__tests__/batch.test.mts`.
  - Live: Drive `CaptureStudio` in batch mode with 2 URLs and verify item 2 starts immediately after item 1 completes.

---

## P3: Fix MCP Tool Contracts, Profile Registration, and CLI Forwarding

- [ ] **Depends on:** None
- [ ] **Files:** `src/docharvest/mcp/server.py`, `src/docharvest/tool_profiles.py`, `src/docharvest/cli.py`, `pyproject.toml`, `tests/test_mcp_server.py`, `tests/test_tool_profiles.py`
- [ ] **Change:**
  - In `_read_doc_blocking`, return `found: False` when `path` is specified and missing instead of falling through to `docs.md`, and honor `version` when loading a page.
  - In `_export_docs_blocking`, implement `format="pdf"` using `export_to_pdf` (or reject unsupported formats explicitly instead of silently returning markdown).
  - Register tools conditionally by profile at server startup instead of mutating private `mcp._tool_manager`, and align the default profile (`minimal` vs `full`) with `server.json`, `SKILL.md`, and `installers.py`. Pin an upper bound on `mcp` in `pyproject.toml` (for example `<3.0.0`, matching `uv.lock`) so SDK major bumps do not break startup.
  - Fix `cli.py` `--mcp` shortcut to forward `--profile` just like `docharvest mcp --profile ...`.
  - Tighten `_find_docs_blocking` search matching to `domain`, `url`, `title`, and `provider` rather than raw `str(d.values())`.
- [ ] **Result:** `read_doc` and `export_docs` honor their documented contracts, `--mcp --profile full` works, and startup no longer depends on private `mcp._tool_manager` internals.
- [ ] **Verify:**
  - Unit: `pytest tests/test_mcp_server.py tests/test_tool_profiles.py tests/test_shell_cli.py`.
  - Live: Run `docharvest --mcp --profile full` and verify `tools/list` returns all 12 tools.

---

## P4: Unify Defaults, Fix `--render`, Cancellation, and TUI Parity

- [ ] **Depends on:** None
- [ ] **Files:** `src/docharvest/cli.py`, `src/docharvest/api.py`, `src/docharvest/engine.py`, `src/docharvest/utils/config.py`, `src/docharvest/tui/engine_protocol.py`, `src/docharvest/tui/real_engine.py`, `src/docharvest/tui/screens/wizard.py`, `frontend/src/views/CaptureStudio/hooks/useCaptureConfig.ts`
- [ ] **Change:**
  - Set `--render` default to `None` in `cli.py` so `render = true` in `config.toml` presets is preserved.
  - Fix `cmd_capture --output local --rag` to read from `result.local_path` rather than `_default_storage()`.
  - Centralize capture defaults (`workers`, `timeout`, `output_mode`, `min_content_chars`) in one schema consumed by `CaptureOptions`, `config.py`, `bridge.py`, and `useCaptureConfig.ts` (initializing GUI settings from `getConfig()`).
  - Pass `min_content_chars` into `engine.py` instead of hardcoding `< 60`.
  - Use `canonical_domain(url)` in `api.py:419` instead of manual `netloc.removeprefix("www.")`.
  - Fix parallel cancellation in `engine.py`: avoid `with ThreadPoolExecutor(...)` blocking in `__exit__(wait=True)` on abort, pass `cancel_check` through `RealEngine.capture`, and stop raising abort errors after post-persistence `"written"` events.
  - Only emit `"error"` in `engine.py:download_one` when both `render` and HTTP fallback fail, and add `render` to `tui/engine_protocol.py` and `RealEngine`.
- [ ] **Result:** Config presets, CLI flags, TUI, and GUI share identical defaults, cancellation returns promptly without corrupting post-write state, and `--output local --rag` works.
- [ ] **Verify:**
  - Unit: `pytest tests/test_shell_cli.py tests/test_shell_config.py tests/test_shell_api.py tests/test_tui_contract.py`.
  - Live: Run `docharvest capture <fixture-url> --output local --rag` and confirm RAG output is generated from the local directory.

---

## P5: Fix Storage `v1.0.0`, Locks, Rollback, and Unified Export

- [ ] **Depends on:** P1
- [ ] **Files:** `src/docharvest/storage/manager.py`, `src/docharvest/storage/versioning.py`, `src/docharvest/utils/export.py`, `src/docharvest/gui/bridge.py`, `src/docharvest/revalidate.py`
- [ ] **Change:**
  - Materialize `versions/v1.0.0.md` on initial `save_doc`, standardize `"v1.0.0"`, and delete the `v1.0.1.md` fallback in `load_doc_version`.
  - Fix `rebuild_metadata()` + `save_doc()` so empty `""` `url`/`provider` values are replaced when non-empty values arrive.
  - Fix `VersionManager.snapshot()` to compare against `meta["latest_version"]` rather than `max(latest, highest_disk)` so rollbacks work.
  - Extract `DomainLock` into `storage/locks.py`, store the canonical domain inside the lock file, and fix `list_active_locks()` vs `ApiBridge.get_lock_status` for port-qualified domains (`localhost:3000`).
  - Route GUI JSONL export in `bridge.py` through `utils/export.py:export_to_jsonl`, remove the `docs.md` write side effect from `export_doc`, and consolidate snapshot diffing into `VersionManager` (no fallback to live `docs.md` on missing versions).
  - In `export.py`: register a bundled/system UTF-8 `.ttf` font in `fpdf2` instead of `.encode("latin-1", "replace")`, and HTML-escape `raw_md` inside `<pre>` in HTML/WeasyPrint fallbacks.
  - Store only `{etag, last_modified, content_hash}` validators in `revalidate.py` and clean them up on domain delete/rename.
  - Fix `merge_into_toml` in `config.py` to handle multiline values and preserve comments (or use `tomli-w` / `tomlkit`).
- [ ] **Result:** Version history and diffs are accurate across captures and rollbacks, CLI/MCP/GUI JSONL schemas match, PDF/HTML exports preserve Unicode and escape HTML, and port-qualified locks work.
- [ ] **Verify:**
  - Unit: `pytest tests/test_storage.py tests/test_library_migration.py tests/test_revalidate.py tests/test_utils.py`.

---

## P6: Consolidate Providers and Code-Fence Aware Markdown Splitting

- [ ] **Depends on:** None
- [ ] **Files:** `src/docharvest/providers/base.py`, `src/docharvest/providers/*.py`, `src/docharvest/utils/discovery.py`, `src/docharvest/search/index.py`, `src/docharvest/search/graph.py`, `src/docharvest/security.py`, `frontend/src/components/MarkdownViewer.tsx`
- [ ] **Change:**
  - Move the duplicated BeautifulSoup `extract_links` (fixing segment-safe `path_scope` matching) and `extract_content` pipeline onto `Provider` in `base.py` using declarative class attributes (`CONTENT_SELECTORS`, `EXTRA_CHROME_SELECTORS`, `PROBE_MD`, `CLEAN_PERMALINK_RE`), and route provider sitemap/llms.txt discovery through `utils/discovery.py`.
  - Add one shared code-fence aware Markdown heading/section splitter used by `search/index.py`, `search/graph.py`, `tui/real_engine.py`, and `security.py` (supporting both ```` ``` ```` and `~~~` fences), and update `MarkdownViewer.tsx` to skip fenced blocks when building the TOC.
  - Cache `DocGraph` per domain mtime instead of reparsing every file under `pages/` on every query.
- [ ] **Result:** Removes ~900 lines of duplicated provider code, fixes sitemapindex/gz discovery across providers, and stops `# comments` inside code blocks from polluting search, DocGraph, and TOCs.
- [ ] **Verify:**
  - Unit: `pytest tests/test_providers.py tests/test_providers_new.py tests/test_splitter.py tests/test_search.py tests/test_security_screening.py`.

---

## P7: Unify MCP Installers, Fix Packaging/CI, and Remove Repo Bloat

- [ ] **Depends on:** P3, P5, P6
- [ ] **Files:** `src/docharvest/installers.py`, `src/docharvest/mcpinstall.py` (delete), `build_exe.py`, `Dockerfile`, `docker-compose.yml`, `.github/workflows/ci.yml`, `scripts/generate_release_notes.py`, `brand/tokens.json`, `docs/lib/stats.ts`, `frontend/src/views/InAppDocsView.tsx`, `frontend/src/components/CommandMenu.tsx`, `tests/test_naming_drift.py`, `tests/test_version_drift.py`
- [ ] **Change:**
  - Fold `mcpinstall.py`'s OS-aware `claude-desktop`/`cursor`/`windsurf` paths, `--dry-run`, JSON `--force` guard, and parse-back rollback into `installers.py`, delete `mcpinstall.py`, and point `docharvest init` and `docharvest setup` at the single implementation.
  - Update `build_exe.py` to include `docharvest.mcp.server` and `mcp` dependencies; update `Dockerfile` `ENTRYPOINT` to `["docharvest"]`; update `docker-compose.yml` image tag.
  - Add `docs` `npm run test:run` and `frontend` `batch.test.mts` execution to `.github/workflows/ci.yml`.
  - Replace residual `gitbook-dl` / `gitbook-exports` strings in `manager.py`, `wizard.py`, `bridge.py`, and `generate_release_notes.py`; update `brand/tokens.json`, `docs/SEO_GUIDE.md`, and regenerate `docs/lib/stats.ts`; fix `InAppDocsView.tsx` provider/tool counts and `CommandMenu.tsx` shortcuts; generalize `test_version_drift.py` regex beyond `v11`.
  - Delete stale root artifacts: `repomix-architecture.xml`, `GROWTH_AUDIT.md`, `COMPARABILITY_REPORT.md`, `PATCHES.md`, `SCIENTIFIC_CHANGELOG.md`, `repro_outputs/`, merged `*_SPIKE.md` files, and broken `.github/hooks/impeccable.json` / `.github/agents/impeccable-*.agent.md` (or restore their missing scripts); remove the `repomix-architecture.xml` exemption from `tests/test_naming_drift.py`.
- [ ] **Result:** One MCP installer, working frozen MCP binaries, JS/TS tests enforced in CI, accurate docs/brand metadata, and a clean repository root.
- [ ] **Verify:**
  - Unit: Full `pytest -q`, `cd frontend && npm run lint && npm run build`, `cd docs && npm run lint && npm run test:run`.
