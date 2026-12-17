[cite: 2, 3, 4, 5, 6]

---

# Artifact B: `HARNESS_PROMPT.md`

Paste this prompt into your coding agent/harness and replace `{{PACKAGE_ID}}` with one package ID at a time (`WP-A1`, `WP-A2`, `WP-A3`, `WP-A4`, `WP-C1`, `WP-C2`, `WP-B1`, `WP-B2`, `WP-D1`, `WP-D2`).

```markdown
# Strict Refactor Execution Harness — Package `{{PACKAGE_ID}}`

You are executing **ONE** work package (`{{PACKAGE_ID}}`) from `REFACTOR_PLAN.md` in the DocHarvest repository.

## Non-Negotiable Operating Rules (FAIL LOUDLY — NEVER GUESS)

1. **Strict Scope Lock:** You may ONLY create, modify, or delete the exact files listed for `{{PACKAGE_ID}}` in the Package Manifest below (plus directly corresponding test files explicitly listed for that package). Touching ANY file outside `{{PACKAGE_ID}}`'s scope is FORBIDDEN.
2. **Stop-and-Ask Trigger:** If ANY file on disk, existing test, OpenSpec rule, or `.factory/config.json` constraint contradicts the plan or requires a change outside `{{PACKAGE_ID}}`'s file list, **STOP IMMEDIATELY**, report the exact contradiction with `file:line` evidence, and ask the user how to proceed. Do NOT silently work around it, do NOT delete failing tests, and do NOT guess.
3. **100% Backwards Compatibility:** Do NOT break any public API (`docharvest.api` types/signatures), CLI flag/alias (`docharvest`, `gitbook-dl`, `init`, `setup`), MCP tool name/schema, `ApiBridge` JSON dict shape (`{"success": bool, ...}`), or `~/.docharvest/` on-disk layout.
4. **Zero New Dependencies:** Do NOT add any Python or npm dependency. Keep `mcp`, `textual`, and `pywebview` in `[project.dependencies]` of `pyproject.toml`. If a fix appears impossible without a new dependency, STOP and ask the user.
5. **Conservative Boundary Discipline:** Do NOT "improve" passing provider heuristics, TUI visual styles, or `brand/tokens.json` outside what `{{PACKAGE_ID}}` explicitly specifies. Keep prototype features (`DOCHARVEST_CHANGED_ONLY`, `DOCHARVEST_SCREEN`) behind their environment flags.
6. **Pre-Flight Context Check:**
   - Check whether `.factory/config.json` or active `openspec/changes/` exist in the repo; if they impose rules affecting `{{PACKAGE_ID}}`, respect them (or stop and report if they conflict with `{{PACKAGE_ID}}`).
   - If `{{PACKAGE_ID}}` touches packaging, workflows, or MCP registry metadata (`WP-A4`, `WP-D1`, `WP-D2`), you MUST read `server.json`, `pyproject.toml`, and `.github/workflows/*.yml` first.

---

## Package Manifest Lookup (`{{PACKAGE_ID}}`)

Find the exact section matching `{{PACKAGE_ID}}` below. If `{{PACKAGE_ID}}` is not one of the 10 IDs listed, **STOP immediately** and report an invalid `PACKAGE_ID`.

### `WP-A1` — Pure Leaf Primitives (`identity.py`, `io_utils.py`) & Critical `normalize_url` Fix
- **Read first:**
  - `docs/adr/0002-capture-ownership.md`, `GLOSSARY.md`
  - `src/docharvest/providers/base.py`, `src/docharvest/storage/manager.py`, `src/docharvest/output_contract.py`, `src/docharvest/utils/discovery.py`, `src/docharvest/utils/export.py`, `src/docharvest/revalidate.py`, `src/docharvest/search/index.py`
  - `tests/test_engine_url_identity.py`, `tests/test_canonical_identity.py`, `tests/test_imports.py`, `tests/test_storage.py`
- **Create:** `src/docharvest/identity.py`, `src/docharvest/io_utils.py`, `tests/test_identity_and_io_utils.py`
- **Modify:** `src/docharvest/providers/base.py`, `src/docharvest/storage/manager.py`, `src/docharvest/storage/locks.py`, `src/docharvest/storage/versioning.py`, `src/docharvest/output_contract.py`, `src/docharvest/utils/discovery.py`, `src/docharvest/utils/export.py`, `src/docharvest/utils/config.py`, `src/docharvest/installers.py`, `src/docharvest/revalidate.py`, `src/docharvest/search/index.py`, `src/docharvest/search/graph.py`, `src/docharvest/api.py`, `src/docharvest/engine.py`, `src/docharvest/cli.py`, `src/docharvest/gui/bridge.py`, `src/docharvest/mcp/server.py`, `src/docharvest/tui/real_engine.py`
- **Delete:** None.
- **Required Changes:**
  1. Move `normalize_url`, `strip_www_prefix`, `canonical_domain`, `content_probe_url`, `is_md_url`, `same_domain` into `src/docharvest/identity.py` (stdlib only). Fix `normalize_url` to pass `p.query` as the 5th tuple element of `urlunparse((p.scheme, p.netloc, path, "", p.query, ""))`. Re-export all 6 from `providers/base.py`.
  2. Move `atomic_write_text` and create a shared `parse_frontmatter(text)` / `frontmatter_value(fm, key)` into `src/docharvest/io_utils.py` (stdlib only). Re-export `atomic_write_text` from `storage/manager.py`. Replace the 4 duplicate frontmatter parsers (`search/index.py`, `utils/export.py`, `revalidate.py`, `mcp/server.py`).
  3. Add public `StorageManager.domain_dir(domain)` (keeping `_domain_dir` as alias) and switch callers (`api.py`, `gui/bridge.py`, `mcp/server.py`, `tui/real_engine.py`) to `domain_dir()`.
  4. Replace ad-hoc `www.` stripping in `gui/bridge.py`, `mcp/server.py`, `cli.py`, `engine.py` with `canonical_domain()`.
  5. Strip trailing punctuation from bare URLs in `utils/discovery.py` and remove its unused imports.
- **Invariant:** `normalize_url("https://docs.example.com/api?page=2") == "https://docs.example.com/api?page=2"`; `identity.py` and `io_utils.py` import nothing from `docharvest.*`; all legacy import paths remain valid.
- **Acceptance Gates:**
  1. `uv run pytest tests/test_identity_and_io_utils.py tests/test_engine_url_identity.py tests/test_canonical_identity.py tests/test_imports.py -q`
  2. `uv run pytest tests/ -q`

### `WP-A2` — Locking, SQLite FTS5, DocGraph & Config Runtime Hardening
- **Read first:**
  - `src/docharvest/storage/locks.py`, `src/docharvest/search/index.py`, `src/docharvest/search/graph.py`, `src/docharvest/utils/config.py`, `src/docharvest/utils/retry.py`, `src/docharvest/paths.py`
  - `tests/test_storage.py`, `tests/test_search.py`, `tests/test_doc_graph.py`, `tests/test_shell_config.py`, `tests/test_config_writer.py`, `tests/test_utils.py`
  - Also check `tests/` for any `lock`-related test files (`test_domainlock*`, `test_windows_lock*`).
- **Create:** None.
- **Modify:** `src/docharvest/storage/locks.py`, `src/docharvest/search/index.py`, `src/docharvest/search/graph.py`, `src/docharvest/utils/config.py`, `src/docharvest/utils/retry.py`, plus matching regression tests in `tests/test_storage.py`, `tests/test_search.py`, `tests/test_doc_graph.py`, `tests/test_shell_config.py`.
- **Delete:** None.
- **Required Changes:**
  1. `storage/locks.py`: Configure `argtypes` and `restype` (`ctypes.c_void_p` for handle) on `kernel32.OpenProcess`, `GetExitCodeProcess`, `CloseHandle`; add a bounded retry cap when unlinking a stale lock fails in `acquire()` so it raises `LockHeldError` instead of spinning forever.
  2. `search/index.py`: Set `PRAGMA synchronous=NORMAL` and `PRAGMA busy_timeout=5000` in `_get_connection()`.
  3. `search/graph.py`: Require leading `/` in endpoint regex (`r"\b(GET|POST|PUT|DELETE|PATCH)\s+(/[\w\-_{}/]*)"`); deduplicate `(source_id, target_id, relation)` in `add_edge()`; blank fenced code blocks via `splitter.blank_markdown_fences` before extracting endpoints and markdown links; bound `_GRAPH_CACHE` with an LRU limit (e.g., 32 entries using `collections.OrderedDict`).
  4. `utils/config.py`: Resolve dynamic paths via `global_config_path()` / `library_root()` when `GLOBAL_CONFIG_PATH` has not been monkeypatched, preserving test monkeypatch compatibility.
  5. `utils/retry.py`: Only call `load_full_config()` when `retries is None`, keeping graceful error handling.
- **Invariant:** No infinite spin in `DomainLock.acquire()`; x64-safe Windows handle types; SQLite `WAL` + `NORMAL` + `busy_timeout=5000`; zero English-prose endpoints or duplicate edges in `DocGraph`; bounded `_GRAPH_CACHE`.
- **Acceptance Gates:**
  1. `uv run pytest tests/test_storage.py tests/test_search.py tests/test_doc_graph.py tests/test_shell_config.py tests/test_config_writer.py -q`
  2. `uv run pytest tests/ -q`

### `WP-A3` — Capture Pipeline, Output Contract, Revalidation, Screening, Export & Splitter Fixes
- **Read first:**
  - `docs/adr/0002-capture-ownership.md`
  - `src/docharvest/output_contract.py`, `src/docharvest/api.py`, `src/docharvest/engine.py`, `src/docharvest/revalidate.py`, `src/docharvest/security.py`, `src/docharvest/splitter.py`, `src/docharvest/utils/export.py`, `src/docharvest/providers/base.py`
  - `tests/test_shell_output_contract.py`, `tests/test_shell_api.py`, `tests/test_engine_flow.py`, `tests/test_revalidate.py`, `tests/test_security_screening.py`, `tests/test_splitter.py`, `tests/test_export_formats.py`, `tests/test_providers.py`
- **Create:** None.
- **Modify:** `src/docharvest/output_contract.py`, `src/docharvest/api.py`, `src/docharvest/engine.py`, `src/docharvest/revalidate.py`, `src/docharvest/security.py`, `src/docharvest/splitter.py`, `src/docharvest/utils/export.py`, `src/docharvest/providers/base.py`, plus matching regression tests in the read test files above.
- **Delete:** None.
- **Required Changes:**
  1. `output_contract.py`: Compute deterministic collision-disambiguated `relpath` mapping once and use it in `write_page_tree`, `assemble_book`, and `build_manifest`; prune stale `.md` files in `pages/` that are not in the written set (STOP and ask if any existing test intentionally requires keeping pre-existing unrelated `.md` files in `pages/`).
  2. `api.py`: Snapshot only when writing to library (`effective_output_mode in ("both", "library")`); compute library-only `total_kb`; use `derive_site_title(pages, domain)` for library metadata; eliminate duplicate `docs.md` atomic write; fix contradictory `_apply_site_version_filter` warning message to match empty return; avoid duplicate root HTTP probe if engine already reported error detail.
  3. `engine.py`: Size urllib3 pool `pool_maxsize=max(10, workers)` on created sessions and keep `requests.Session` usage thread-safe across workers without breaking injected test sessions; skip `rewrite_markdown_links` for 304 revalidated pages; count blocked/SPA/failed pages in `pages_errored` without redundant extra GET; exempt explicit seed URL language segment from `_LANG_CODES` filter.
  4. `revalidate.py`: Guard `ConditionalSession` shared state with a `threading.Lock` and `.pop()` cached HTTP responses once consumed so full bodies are never retained for the whole run.
  5. `security.py`: Use `finditer` for `_HIDDEN_CHARS` and compute 1-based line column (not document char offset); remove always-true `if kind in _INJECTION_CLASSES`.
  6. `splitter.py`: Default `output_dir` safely when `None` in `split_markdown()`; return UTF-8 byte length; handle `~~~` fences in `extract_topic_context()`.
  7. `utils/export.py`: Pass `self.doc_title` through `_pdf_safe` in `DocPDF.header()`.
  8. `providers/base.py`: Include `\uf0c1` in `CLEAN_PERMALINK_RE` ONLY if `tests/test_providers.py` and `tests/test_providers_new.py` stay green.
- **Invariant:** Zero broken TOC/`llms.txt` links on path collisions; `output_mode="local"` creates zero library snapshots; 304 revalidated pages are never double-rewritten and `ConditionalSession` is thread-safe with bounded RAM; explicit non-English seed URLs are not self-filtered.
- **Acceptance Gates:**
  1. `uv run pytest tests/test_shell_output_contract.py tests/test_shell_api.py tests/test_engine_flow.py tests/test_revalidate.py tests/test_security_screening.py tests/test_splitter.py tests/test_export_formats.py tests/test_providers.py -q`
  2. `uv run pytest tests/ -q`

### `WP-A4` — MCP Server, Installers, GUI Server/Bridge Security & TUI Cancellation Fixes
- **Read first:**
  - `server.json`, `pyproject.toml`, `.github/workflows/ci.yml`
  - `src/docharvest/mcp/server.py`, `src/docharvest/installers.py`, `src/docharvest/gui/server.py`, `src/docharvest/gui/bridge.py`, `src/docharvest/tui/screens/wizard.py`, `src/docharvest/tui/screens/diff.py`, `src/docharvest/tui/real_engine.py`
  - `tests/test_mcp_server.py`, `tests/test_mcp_advanced_tools.py`, `tests/test_tool_profiles.py`, `tests/test_installers.py`, `tests/test_mcpinstall.py`, `tests/test_gui_server.py`, `tests/test_gui_bridge.py`, `tests/test_gui_bridge_safety.py`, `tests/test_bridge_contract.py`, `tests/test_bridge_thread_safety.py`, `tests/test_tui_wizard.py`, `tests/test_tui_diff.py`
- **Create:** None.
- **Modify:** `src/docharvest/mcp/server.py`, `src/docharvest/installers.py`, `src/docharvest/gui/server.py`, `src/docharvest/gui/bridge.py`, `src/docharvest/tui/screens/wizard.py`, `src/docharvest/tui/screens/diff.py`, `src/docharvest/tui/real_engine.py`, plus matching regression tests in the read test files above.
- **Delete:** None.
- **Required Changes:**
  1. `mcp/server.py`: Register `get_book_resource`, `get_manifest_resource`, `search_docset`, and `summarize_library` on `profile_server` inside `main()`; make `_storage`/`_versioning`/`_search` lazy-initialized on first use while preserving monkeypatch compatibility in tests; fix `_page_section_in_book()` to return the full page block (including all `##`/`###` subsections up to next H1/`---`); fix `get_changelog()` `total_versions` for empty/nonexistent domains.
  2. `installers.py`: Fix `_render_yaml()` to merge under an existing `extensions:`/`mcpServers:` block instead of emitting a duplicate top-level YAML key; replace regex `_strip_jsonc()` with a string-literal-aware scanner so `"https://..."` is never corrupted.
  3. `gui/server.py`: Implement real `do_HEAD()` (headers only, never streaming `/api/events`); add `X-DocHarvest-Token` to `Access-Control-Allow-Headers`; allowlist SSE `_SHIM_SCRIPT` dispatch to `onCaptureProgress` and `onCaptureDone`.
  4. `gui/bridge.py`: Use `SearchIndex(base_dir=self._storage.base)` everywhere; confine `export_doc(..., custom_path=...)` against system directories and traversal while honoring `tests/test_gui_bridge_safety.py`; allowlist `func_name` in `_drain_emit_queue()`; eliminate N+1 `list_snapshots` in `list_library()`; read frontmatter `title:` in `get_library_doc()`; clean unused imports.
  5. `tui/`: Wire `threading.Event` `cancel_check` into `CaptureOptions` in `WizardSurface` and set it in `action_cancel_capture()`; fix `DiffSurface._show_excerpt()` ternary precedence for added pages; prevent duplicate heading collapse in `RealEngine.diff_snapshots()`.
- **Invariant:** `docharvest mcp` serves both `docs://` resource templates and both prompts in `minimal` and `full` profiles; YAML/JSONC installers never corrupt existing configs; `HEAD /api/events` never hangs; SSE/bridge JS callbacks are strictly allowlisted; TUI cancel signals the backend crawl.
- **Acceptance Gates:**
  1. `uv run pytest tests/test_mcp_server.py tests/test_mcp_advanced_tools.py tests/test_tool_profiles.py tests/test_installers.py tests/test_mcpinstall.py tests/test_gui_server.py tests/test_gui_bridge.py tests/test_gui_bridge_safety.py tests/test_bridge_contract.py tests/test_bridge_thread_safety.py tests/test_tui_wizard.py tests/test_tui_diff.py -q`
  2. `uv run pytest tests/ -q`

### `WP-C1` — Website (`docs/`) Index Accuracy, AI-Search Crawler Visibility & Bug Fixes
- **Read first:**
  - `docs/CLAIMS.md`, `docs/SEO_GUIDE.md`, `docs/lib/stats.ts`, `docs/data/showcaseData.ts`, `docs/data/capture-evidence.ts`
  - `docs/components/Hero.tsx`, `docs/components/WorkflowPaths.tsx`, `docs/components/Connectivity.tsx`, `docs/components/ProductWalkthrough.tsx`, `docs/components/InstallModal.tsx`, `docs/components/Faq.tsx`, `docs/components/SiteFooter.tsx`, `docs/lib/indexData.ts`, `docs/scripts/sync-stats.mjs`
  - All files in `docs/components/__tests__/`
  - `tests/test_stats_drift.py`, `tests/test_naming_drift.py`, `tests/test_animation_contract.py`, `tests/test_install_modal_opacity.py`
- **Create:** None.
- **Modify:** `docs/components/Hero.tsx`, `docs/components/WorkflowPaths.tsx`, `docs/components/Connectivity.tsx`, `docs/components/ProductWalkthrough.tsx`, `docs/components/InstallModal.tsx`, `docs/components/Faq.tsx`, `docs/components/SiteFooter.tsx`, `docs/data/showcaseData.ts`, `docs/lib/indexData.ts`, `docs/scripts/sync-stats.mjs`, plus `docs/components/__tests__/*` if copy assertions require alignment.
- **Delete:** None.
- **Required Changes:**
  1. `Hero.tsx`: Pass full `indexData.rows` (not `.slice(0, 14)`) into `<IndexSheet mode="specimen">`.
  2. `WorkflowPaths.tsx` & `Connectivity.tsx`: Render ALL tab panels in static HTML using `hidden={!selected}` so non-JS AI crawlers index every panel; fix `"2 resources"` → `"2 resource templates"`; surface the documented client list cleanly without dangling `"listed below"` references.
  3. `ProductWalkthrough.tsx`: Remove the `"Current screenshots are not available in this environment"` apology; render committed `capture_studio.png` and `document_library.png` (using `process.env.NEXT_PUBLIC_BASE_PATH || ''` prefix so `/DocHarvest/assets/...` works on GitHub Pages) alongside the verified capture transcript and frontmatter.
  4. `showcaseData.ts`: Fix all 8 provider `approach` descriptions to match actual `src/docharvest/providers/*.py` behavior; expand `FAQ_ITEMS` answers to 80–130 word self-contained factual prose.
  5. `InstallModal.tsx`: Fix Docker tab command to match `Dockerfile` and `docharvest capture`.
  6. `indexData.ts`: Add `'llms-full.txt'` and `plates.full` to `ManifestCapture`.
  7. `docs/scripts/sync-stats.mjs`: Fix `'FAILED' in line` → `line.includes('FAILED')`.
- **Invariant:** Static `docs/out/index.html` contains all tab panel contents; Hero specimen filters all 251 rows; zero sandbox apology or withdrawn `83%`/`673 pages`/`18.2s` claims remain.
- **Acceptance Gates:**
  1. `cd docs && npm run typecheck && npm run lint && npm run test:run && npm run build`
  2. `uv run pytest tests/ -q`
  3. `node scripts/sync-brand-tokens.mjs --check && node scripts/build-brand-kit.mjs --check`

### `WP-C2` — Dedicated Static SEO Subpages (`/mcp/`, `/platforms/`, `/outputs/`, `/compare/`), Structured Data, `llms.txt`/`llms-full.txt` & Dead Deps Cleanup
- **Read first:**
  - `docs/next.config.ts`, `docs/package.json`, `docs/lib/site.ts`, `docs/lib/stats.ts`, `docs/app/layout.tsx`, `docs/app/page.tsx`, `docs/app/sitemap.ts`, `docs/app/robots.ts`, `docs/public/llms.txt`, `docs/data/mcpTools.ts`, `docs/data/showcaseData.ts`, `docs/components/Header.tsx`, `docs/components/SiteFooter.tsx`
  - All files in `docs/components/__tests__/`
- **Create:** `docs/components/SubpageShell.tsx`, `docs/components/GuidesBand.tsx`, `docs/app/mcp/page.tsx`, `docs/app/platforms/page.tsx`, `docs/app/outputs/page.tsx`, `docs/app/compare/page.tsx`, `docs/public/llms-full.txt`
- **Modify:** `docs/app/page.tsx`, `docs/app/layout.tsx`, `docs/app/sitemap.ts`, `docs/components/Header.tsx`, `docs/components/SiteFooter.tsx`, `docs/public/llms.txt`, `docs/data/mcpTools.ts`, `docs/package.json`, `docs/package-lock.json` (only removing `@octokit/rest` and `framer-motion` — zero new deps!)
- **Delete:** `docs/lib/github.ts`, `docs/components/__tests__/test_lib_github.test.ts` (verify zero remaining imports first; STOP if anything else imports `lib/github`).
- **Required Changes:**
  1. Build static subpages `/mcp/`, `/platforms/`, `/outputs/`, `/compare/` with unique `Metadata` (`title`, `description`, `alternates.canonical`, `openGraph`, `twitter`), `BreadcrumbList` JSON-LD, and strictly factual content sourced from `mcpTools.ts`, `showcaseData.ts`, `capture-evidence.ts`, and `CLAIMS.md`.
  2. Add `<GuidesBand />` (section `08 — Reference guides`) on `/` linking to all 4 subpages so homepage section numbering is contiguous `01`–`10` (`Proof` `07` → `Guides` `08` → `Faq` `09` → `SiteFooter` `10`).
  3. Update `Header.tsx` / `SiteFooter.tsx` so navigation links work cleanly from both `/` and subpages under `basePath: '/DocHarvest'`.
  4. Enrich `docs/app/layout.tsx` JSON-LD (`codeRepository`, `programmingLanguage`, `image`, `sameAs`, `releaseNotes` on `SoftwareApplication`; `datePublished`, `dateModified`, `image`, `publisher` on `TechArticle`; include `Nextra` in description).
  5. Update `docs/app/sitemap.ts` with all 5 canonical URLs and deterministic `lastModified` (`new Date(STATS.statsUpdated)`).
  6. Rewrite `docs/public/llms.txt` (remove withdrawn metrics, fix `full` default MCP profile, link all 4 subpages + `llms-full.txt`) and create `docs/public/llms-full.txt`.
  7. Remove dead `docs/lib/github.ts`, `test_lib_github.test.ts`, and unused `@octokit/rest` + `framer-motion` from `docs/package.json` & lockfile.
- **Invariant:** `docs/out/` exports `/`, `/mcp/`, `/platforms/`, `/outputs/`, `/compare/`, `/sitemap.xml`, `/robots.txt`, `/llms.txt`, `/llms-full.txt`; all 5 routes appear in `out/sitemap.xml`; zero unused `@octokit/rest` or `framer-motion` deps remain.
- **Acceptance Gates:**
  1. `cd docs && npm run typecheck && npm run lint && npm run test:run && npm run build`
  2. `uv run pytest tests/ -q`
  3. `node scripts/sync-brand-tokens.mjs --check && node scripts/build-brand-kit.mjs --check`

### `WP-B1` — Frontend Typed Bridge, `CaptureStudio` Streaming/Batch Hardening & Shared Mermaid Module
- **Read first:**
  - `frontend/src/lib/bridge.ts`, `frontend/src/lib/batch.ts`, `frontend/src/lib/flow.ts`, `frontend/src/hooks/useLibrary.ts`
  - `frontend/src/views/CaptureStudio/index.tsx`, `hooks/useCaptureStream.ts`, `hooks/useCaptureConfig.ts`, `hooks/useBatchQueue.ts`, `components/LiveLogStream.tsx`
  - `frontend/src/components/MarkdownViewer.tsx`, `frontend/src/views/DiffView.tsx`, `frontend/src/App.tsx`
  - `frontend/src/lib/__tests__/batch.test.mts`, `flow.test.mjs`, `frontend/src/views/CaptureStudio/__tests__/streaming.test.mts`
  - `tests/test_batch_run_button.py`, `tests/test_diff_view_snapshots.py`, `tests/test_brand_tokens.py`
- **Create:** `frontend/src/lib/mermaid.ts`
- **Modify:** `frontend/src/lib/bridge.ts`, `frontend/src/lib/flow.ts`, `frontend/src/lib/batch.ts`, `frontend/src/hooks/useLibrary.ts`, `frontend/src/views/CaptureStudio/index.tsx`, `frontend/src/views/CaptureStudio/hooks/useCaptureStream.ts`, `frontend/src/views/CaptureStudio/hooks/useCaptureConfig.ts`, `frontend/src/views/CaptureStudio/hooks/useBatchQueue.ts`, `frontend/src/views/CaptureStudio/components/LiveLogStream.tsx`, `frontend/src/components/MarkdownViewer.tsx`, `frontend/src/views/DiffView.tsx`, `frontend/src/App.tsx`, plus frontend unit tests in `frontend/src/lib/__tests__/` and `CaptureStudio/__tests__/`.
- **Delete:** None.
- **Required Changes:**
  1. Strictly type `bridge.ts` (`pyApi` methods and payloads), allowlist SSE dispatch to `onCaptureProgress`/`onCaptureDone`, and forward `X-DocHarvest-Token` if present.
  2. Add `canonicalDomainFromUrl` in `lib/flow.ts` (preserving `:port`, stripping only leading `^www\.`).
  3. Fix `CaptureStudio`: share `batchRunningRef` with `useCaptureStream` (no listener teardown per tick, no fast-completion batch stall); run rAF flush loop on-demand only when logs are dirty; debounce `refreshLockStatus` and sequence-guard `detect()` + hydrate `max_pages`/`path_scope`/`exclude_paths` in `useCaptureConfig`; start elapsed timer and update `lastDomain` per URL in `useBatchQueue`; fix `LiveLogStream` auto-scroll dependency past 5,000 lines; trim/filter blank URLs before `outcome.total` in `BatchController`.
  4. Extract `loadMermaid`/`initMermaid` into `frontend/src/lib/mermaid.ts`; update `MarkdownViewer` and `DiffView` to import from it; pass `theme` to `DiffView` so DocGraph re-renders on theme toggle; prioritize `selectedDomainProp`, add race guard to `loadDocGraph`, sanitize `\n`/`;`/`#` in Mermaid labels, and use `classifyDiffLine`.
- **Invariant:** Stable single-mount `onCaptureProgress`/`onCaptureDone` listeners; zero idle rAF callbacks; `DiffView` has zero imports from `MarkdownViewer`; strict TS bridge types pass `tsc --noEmit`.
- **Acceptance Gates:**
  1. `cd frontend && npm run lint && npm run typecheck && node --experimental-strip-types --test src/lib/__tests__/batch.test.mts src/lib/__tests__/flow.test.mjs src/views/CaptureStudio/__tests__/streaming.test.mts && npm run build`
  2. `uv run pytest tests/ -q`
  3. `node scripts/sync-brand-tokens.mjs --check && node scripts/build-brand-kit.mjs --check`

### `WP-B2` — Frontend Keyboard, Reader, Library, Settings, Stale Copy Fixes & Bundle Rebuild
- **Read first:**
  - `frontend/src/App.tsx`, `frontend/src/components/CommandMenu.tsx`, `frontend/src/components/MarkdownViewer.tsx`, `frontend/src/components/DocReaderModal.tsx`, `frontend/src/components/OnboardingTour.tsx`
  - `frontend/src/views/LibraryView.tsx`, `frontend/src/views/SettingsView.tsx`, `frontend/src/views/InAppDocsView.tsx`, `frontend/src/views/DiagnosticsView.tsx`
  - `frontend/src/lib/utils.ts`, `frontend/src/components/ui/progress.tsx`, `frontend/src/hooks/useReducedMotion.ts`
  - `tests/test_command_menu_shortcuts.py`, `tests/test_doc_reader_toast.py`, `tests/test_brand_tokens.py`, `tests/test_typo_classes.py`, `tests/test_visual_anchors.py`, `tests/test_version_drift.py`
- **Create:** None.
- **Modify:** `frontend/src/App.tsx`, `frontend/src/components/CommandMenu.tsx`, `frontend/src/components/MarkdownViewer.tsx`, `frontend/src/components/DocReaderModal.tsx`, `frontend/src/components/OnboardingTour.tsx`, `frontend/src/views/LibraryView.tsx`, `frontend/src/views/SettingsView.tsx`, `frontend/src/views/InAppDocsView.tsx`, `frontend/src/views/DiagnosticsView.tsx`, `frontend/src/lib/utils.ts`, `frontend/src/components/ui/progress.tsx`, and rebuilt `src/docharvest/gui/web/**`.
- **Delete:** `frontend/src/hooks/useReducedMotion.ts` (verify zero imports first).
- **Required Changes:**
  1. `App.tsx`: Normalize `e.key.toLowerCase()` for `Ctrl+K`, `Ctrl+T`, `Shift+Ctrl+R`.
  2. `CommandMenu.tsx`: Add Tab 6 (`Documentation` with `<CommandShortcut>6</CommandShortcut>`), fix `pages_count` typo, use platform-neutral folder label (keep `tests/test_command_menu_shortcuts.py` green).
  3. `MarkdownViewer.tsx`: Flush unclosed fences at EOF, support `~~~` fences, wrap list items in `<ul>`/`<ol>`, render safe inline bold/italic/code/link React nodes (zero new deps, zero `dangerouslySetInnerHTML`).
  4. `LibraryView.tsx`: Use Radix `AlertDialog` instead of `confirm()`, report actual succeeded/failed counts in `handleBatchDelete`, platform-neutral folder label.
  5. `SettingsView.tsx`: Align default fallback `workers` from `5` to `8`.
  6. Update stale copy in `InAppDocsView.tsx` (`~/.docharvest/docs/<domain>/`, `docharvest capture`, `APP_VERSION`), `DiagnosticsView.tsx` (remove `"v9 crawler engine"`), `OnboardingTour.tsx` (use `APP_VERSION`, fix active step dot `bg-primary`), and `DocReaderModal.tsx` (ONLY if consistent with `tests/test_doc_reader_toast.py` — STOP if that test pins `"Windows Explorer"`).
  7. Clamp `formatBytes()` in `lib/utils.ts` and `value` in `components/ui/progress.tsx`.
  8. Run `cd frontend && npm run build` so `src/docharvest/gui/web/` is synced.
- **Invariant:** `Shift+Ctrl+R` works; `src/docharvest/gui/web/` matches `frontend/src/`; all Python UI contract tests and brand checks pass.
- **Acceptance Gates:**
  1. `cd frontend && npm run lint && npm run typecheck && node --experimental-strip-types --test src/lib/__tests__/batch.test.mts src/lib/__tests__/flow.test.mjs src/views/CaptureStudio/__tests__/streaming.test.mts && npm run build`
  2. `uv run pytest tests/ -q`
  3. `node scripts/sync-brand-tokens.mjs --check && node scripts/build-brand-kit.mjs --check`

### `WP-D1` — ADRs (0003–0006), `GLOSSARY.md` & Reference Docs Synchronization
- **Read first:**
  - `server.json`, `pyproject.toml`, `.github/workflows/ci.yml`
  - `GLOSSARY.md`, `docs/adr/0001-record-architecture-decisions.md`, `docs/adr/0002-capture-ownership.md`, `docs/factory/PROJECT.md`, `docs/SEO_GUIDE.md`, `docs/CLAIMS.md`
  - `tests/test_factory_docs.py`, `tests/test_stats_drift.py`, `tests/test_naming_drift.py`, `tests/test_growth_docs.py`, `tests/test_readme_contract.py`
- **Create:** `docs/adr/0003-canonical-identity-and-shared-io.md`, `docs/adr/0004-gui-confinement-and-loopback-rpc.md`, `docs/adr/0005-mcp-profiles-and-lazy-lifecycle.md`, `docs/adr/0006-showcase-static-ia-and-ai-search.md`
- **Modify:** `GLOSSARY.md`, `docs/factory/PROJECT.md`, `docs/SEO_GUIDE.md`, `docs/CLAIMS.md`
- **Delete:** None.
- **Required Changes:**
  1. Author ADRs 0003–0006 following `0001`'s exact format (`Status`, `Date`, `Context`, `Decision`, `Consequences`) grounded in the actual post-refactor code.
  2. Update `GLOSSARY.md` with **Resource template**, **Confinement**, and explicit **Rollback** scope (book file only, not page tree/index).
  3. Update `docs/factory/PROJECT.md`, `docs/SEO_GUIDE.md` (v2.1, static subpages, May 2026 FAQ rich-results deprecation, verified metrics & client counts, `llms.txt`/`llms-full.txt`), and `docs/CLAIMS.md` (resolved discrepancies).
- **Invariant:** Every doc contract test passes; zero withdrawn metrics or outdated claims remain in `GLOSSARY.md`, `PROJECT.md`, `SEO_GUIDE.md`, or `CLAIMS.md`.
- **Acceptance Gates:**
  1. `uv run pytest tests/test_factory_docs.py tests/test_stats_drift.py tests/test_naming_drift.py tests/test_growth_docs.py tests/test_readme_contract.py -q`
  2. `uv run pytest tests/ -q`
  3. `cd docs && npm run typecheck && npm run lint && npm run test:run && npm run build`

### `WP-D2` — CI Pipelines, PyPI Bundle Sync & Repository Hygiene
- **Read first:**
  - `server.json`, `pyproject.toml`, `.github/workflows/publish.yml`, `.github/workflows/build-release.yml`, `.github/workflows/ci.yml`, `.github/workflows/pages.yml`
  - `build_exe.py`, `.gitignore`, `scripts/generate_release_notes.py`, `tests/test_command_menu_shortcuts.py`, `tests/test_packaging.py`, `tests/test_registry_manifest.py`, `tests/test_release_notes.py`
- **Create:** None.
- **Modify:** `.github/workflows/publish.yml`, `.github/workflows/build-release.yml`, `.github/workflows/ci.yml`, `build_exe.py`, `.gitignore`, `scripts/generate_release_notes.py`, `tests/test_command_menu_shortcuts.py`
- **Delete:** `.kilo/plans/opencode-provider-plan.md`
- **Required Changes:**
  1. `publish.yml`: Add Node 22 + `cd frontend && npm ci && npm run build` before `uv build`, and verify `docharvest/gui/web/index.html` is present in the built wheel during the smoke test.
  2. `build-release.yml` & `build_exe.py`: Support `DOCHARVEST_SKIP_FRONTEND_BUILD=1` in `build_exe.py` and set it in `build-release.yml` so CI builds the frontend once instead of twice while local `python build_exe.py` still builds it automatically.
  3. `ci.yml`: Add `npm run build` step to the `showcase` job.
  4. Remove `.kilo/plans/opencode-provider-plan.md` and add `.kilo/` to `.gitignore`.
  5. Fix `scripts/generate_release_notes.py` `--write-checksums` using `argparse.BooleanOptionalAction` (default `True`).
  6. Remove unused `import pytest` in `tests/test_command_menu_shortcuts.py`.
- **Invariant:** `server.json` and `pyproject.toml` packaging contracts remain valid; `.kilo/plans/opencode-provider-plan.md` is deleted; all 4 verification suites pass.
- **Acceptance Gates (ALL required):**
  1. `uv run pytest tests/ -q`
  2. `cd frontend && npm run lint && npm run typecheck && node --experimental-strip-types --test src/lib/__tests__/batch.test.mts src/lib/__tests__/flow.test.mjs src/views/CaptureStudio/__tests__/streaming.test.mts && npm run build`
  3. `cd docs && npm run typecheck && npm run lint && npm run test:run && npm run build`
  4. `node scripts/sync-brand-tokens.mjs --check && node scripts/build-brand-kit.mjs --check`

---

## Execution Protocol

1. **Read First:** Read every file listed under **Read first** for `{{PACKAGE_ID}}` BEFORE editing a single byte.
2. **Verify Assumptions:** Confirm line contents, test assertions, and invariants match the plan. If anything contradicts the plan, **STOP AND ASK** immediately.
3. **Implement Minimally:** Apply ONLY the required changes for `{{PACKAGE_ID}}` inside its exact file list. Add focused regression tests for every bug fixed.
4. **Run Acceptance Gates:** Execute EVERY command listed under **Acceptance Gates** for `{{PACKAGE_ID}}` (note: `uv run pytest tests/ -q` takes ~3–4 minutes; budget timeout >= 300s). Do NOT declare done if any command fails or is skipped.
5. **Required Final Report (before declaring done):**
   - `Package ID:` `{{PACKAGE_ID}}`
   - `Files Created / Modified / Deleted:` exact list from `git status --short` (confirming zero out-of-scope edits)
   - `Diff Summary:` concise bullet list of each change and which invariant it satisfies
   - `Acceptance Gate Results:` exact commands run and their verbatim pass/fail summary lines (including pytest pass count & coverage if reported)
   - `Contradictions / Follow-ups:` `None` or explicit list of anything requiring user decision