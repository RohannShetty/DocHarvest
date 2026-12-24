# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [11.9.0] - Unreleased

### Added
- Capture public documentation, articles and wikis within a relevant same-site scope.
- Record discovered, captured, failed, retained, revalidated and removed pages in capture results and reports.
- Revalidate eligible unchanged library pages. Use `--full-refresh` to bypass DocHarvest conditional reuse.
- Capture workbench with single-source and batch jobs, process-session history and a document reader.

### Changed
- Use guarded public requests and bounded retries. Refuse restricted content, disallowed redirects and robots exclusions.
- Preserve prior verified output when a refresh is incomplete. Retry a whole source using its original settings.
- Refresh the visual identity across desktop and website. Replace outdated product screenshots with verified packaged-browser evidence.

### Fixed
- Recover valid VitePress content after empty placeholders.
- Preserve Nextra content when a CSS class references the navbar height.
- Read MkDocs Material landing pages with multiple content sections.
- Keep capture state when navigating between views. Scope cancellation and retry to the selected job.
- Reject missing or escaped Library reader paths.
- Preserve canonical brand asset bytes in Windows checkouts, and detect and repair line-ending drift.
- Resolve GitHub Pages asset paths and use direct static links to avoid missing prefetch requests.
- Isolate browser test profiles from the synthetic application home.

Verification and publication remain separate. See [the claims ledger](docs/CLAIMS.md) for evidence and limits.

## [11.8.0] - 2026-12-22

A local-first compatibility and documentation release with safer client setup
and a rebuilt project showcase.

### Added

- A packaged, source-traceable compatibility registry: 108 client/surface
  records and one shared skill-path entry. It includes all 19 CC Switch entries,
  Kilo Code, and the wider Skillshare discovery inventory without presenting
  discovered clients as live-tested integrations.
- 41 selectable `docharvest init` route IDs (11 additions). Configuration
  writers, native client commands, and manual setup instructions are distinct.
  `docharvest init --catalog` returns the registry as JSON without reading or
  modifying existing client settings.
- A searchable showcase directory with 20 setup recipes, plus detailed Codex,
  Kilo Code, and OpenCode setup pages. These three pages are excluded from
  indexing until their live verification status changes.

### Changed

- Rebuilt the homepage and documentation navigation, using actual product
  captures. Coverage, optional outputs, MCP profiles, privacy, and recorded
  demonstrations are described accurately; metadata and discovery exports
  follow the registry rather than a keyword list.
- Improved desktop and showcase keyboard navigation, dialog focus and Escape
  handling, clipboard feedback, and reduced-motion behavior.

### Fixed

- Kilo Code JSONC edits preserve comments and unrelated settings; TOML and YAML
  edits reject ambiguous configurations and dry runs avoid displaying existing
  credentials.
- Empty captures report a no-content warning without an extra network probe;
  case-insensitive output-name collisions preserve both documents and links.
- Missing TOML parsing support is reported explicitly rather than silently
  ignoring settings.
- The standalone executable bundles the compatibility registry used by the
  read-only catalog and installer selection, along with the bundled DocHarvest skill.

## [11.7.0] - 2026-12-17

Architecture hardening, showcase static subpages, GUI concurrency fixes, and
release documentation synchronization across the Python package, desktop GUI,
and showcase site.

### Added

- **Shared leaf modules.** Extracted `docharvest.identity` (`normalize_url`,
  `canonical_domain`, `domain_dir_name`) and `docharvest.io_utils`
  (`atomic_write_text` and shared file I/O helpers) to eliminate duplicate
  normalization and atomic-write implementations across storage, search, engine,
  and installers.
- **Showcase static subpages and AI discovery.** Added dedicated static routes
  (`/platforms`, `/mcp`, `/outputs`, `/compare`), updated `sitemap.ts` and
  `llms.txt`, and published `docs/public/llms-full.txt` alongside crawler-visible
  walkthrough and connectivity content.
- **Architecture documentation and ADRs.** Added `GLOSSARY.md`,
  `docs/factory/PROJECT.md`, and ADRs `0001` through `0006` under `docs/adr/`.
- **Frontend unit tests.** Added Node test suites covering `BatchController`,
  flow/diff/ring-buffer utilities, and CaptureStudio streaming transitions.

### Changed

- **MCP, GUI, and TUI contracts.** Tightened `MCP` profile setup, GUI bridge
  TypeScript types (`frontend/src/lib/bridge.ts`), `MarkdownViewer` Mermaid
  helpers (`frontend/src/lib/mermaid.ts`), and TUI real-engine/wizard
  cancellation handling.
- **Static showcase data.** Removed runtime GitHub API stats fetching
  (`docs/lib/github.ts`) in favor of build-time `docs/lib/stats.ts` generated by
  `docs/scripts/sync-stats.mjs`.
- **Client and folder copy.** Clarified documented vs. installer-supported MCP
  client counts in `README.md` (`14 Documented · 30 via docharvest init`) and
  `docs/CLAIMS.md`, and replaced `"Opening folder in Explorer..."` in
  `ExportView.tsx` with `"Opening documentation folder..."`.
- **Release and CI workflows.** Updated `.github/workflows/` (`ci.yml`,
  `publish.yml`, `build-release.yml`), `build_exe.py`, and
  `scripts/generate_release_notes.py`.

### Fixed

- **URL normalization and storage paths.** Fixed `normalize_url` to preserve
  explicit non-default ports and handle bare paths cleanly; hardened
  `storage/locks.py`, `api.py`, `engine.py`, `output_contract.py`, `splitter.py`,
  and `revalidate.py`.
- **CaptureStudio batch/streaming race.** Fixed `useBatchQueue` and
  `useCaptureStream` sequencing in the desktop GUI and rebuilt the bundled
  assets under `src/docharvest/gui/web/`.

### Security

- **GUI server and bridge confinement.** Strengthened loopback RPC confinement,
  `ExportView` / `bridge.py` path and method checks, and `security.py` validation.

## [11.6.1] - 2026-12-01

A security, correctness, and packaging release from the Thermos remediation
audit. Capture formats, the storage layout, CLI commands, and MCP tool names are
unchanged; this release closes gaps between the documented contracts and the
shipped behavior.

### Security

- **Loopback RPC hardening.** The GUI bridge now enforces a 22-method allowlist,
  requires a per-process session token for no-Origin POSTs, rejects request
  bodies over 1 MB, and serializes shared bridge state under a lock.
- **Export confinement.** `export_doc` validates the domain and format before
  touching the output root and registers only the exact artifact files it
  wrote. File/folder helpers remain confined to the library.
- **Discovery errors are visible.** URL discovery receives the shared HTTP
  session and no longer swallows every exception.

### Fixed - MCP contracts

- `read_doc` reports a missing requested path or version as `found: false`
  instead of silently returning `docs.md`; version-aware page reads work.
- `export_docs` implements `format="pdf"` and rejects unsupported formats
  explicitly instead of returning Markdown.
- Tools are registered by profile at startup rather than by mutating
  `mcp._tool_manager`. The default profile is `full` (12 tools), matching
  `server.json`, `SKILL.md`, and the bundled skill; `--mcp --profile` forwards
  to the server.
- `find_docs` matches only `domain`, `url`, `title`, and `provider`.

### Fixed - GUI and capture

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

### Fixed - Storage and providers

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

### Changed - Installing and packaging

- The `docharvest setup` JSON installer is folded into `installers.py`; `init`
  and `setup` share one planner/writer with OS-aware Claude Desktop, Cursor, and
  Windsurf paths, dry-run/apply, `--force`, and parse-back rollback.
- `python -m docharvest` now propagates the CLI exit code.
- Release artifacts use the `docharvest-*` names, the Docker entrypoint is
  `docharvest`, and the compose image tag tracks the package version.
- CI now runs the showcase test suite and the frontend node tests.

### Removed

- Stale audit/spike artifacts, the broken `impeccable` hooks/agents, and the
  `repomix-architecture.xml` exception in the naming-drift test.

## [11.6.0] - 2026-11-27

Canonical identity, stable addressing, agency-grade dashboard UI redesign, and
comprehensive brand alignment. This release resolves cross-subsystem addressing
divergences, ensures deterministic page path and manifest synchronization,
eliminates search index and concept graph collisions, hardens markdown chunking
inside code fences, guarantees platform-agnostic Windows CRLF delimiter handling,
and introduces a high-frequency virtualized streaming engine with a tool-grade
React GUI.

### Added - Agency-Grade Dashboard UI Redesign

- **High-Frequency Virtualized Streaming Engine**: Replaced unbuffered React
  state updates with a fixed-capacity mutable `RingBuffer` (5,000 entries) and
  a 60Hz `requestAnimationFrame` flush loop in `useCaptureStream`, paired with a
  zero-dependency 24px virtualized row windowing hook (`useVirtualizer`) with
  CSS `contain: strict`. High-throughput crawls run smoothly with zero UI freeze.
- **Decoupled CaptureStudio Architecture**: Decomposed the legacy 1,274-line
  monolith into modular, single-responsibility components (`UrlCommandBar`,
  `CrawlConfigPanel`, `TelemetryStrip`, `LiveLogStream`, `CompletionBanner`,
  and `index.tsx`), reducing the orchestrator to under 185 lines.
- **Global Library Caching**: Introduced `useLibrary` hook to manage library
  state and mutations, eliminating redundant Python bridge calls and screen
  flicker on tab switches.
- **Tool-Grade Brand & Geometry Discipline**: Strictly enforced `--radius: 0px`,
  the `--bond` neutral surface ladder, hairline dividers, and monospaced tabular
  numbers (`tabular-nums font-mono`) across `LibraryView`, `SearchView`, `DiffView`,
  `SettingsView`, and `AppSidebar`. Replaced decorative `Sparkles` icons and AI
  design clichés with semantic Lucide iconography.
- **Composed Surface Primitives**: Added reusable `EmptyState` and normalized
  zero-radius `Skeleton` components.

### Added - Canonical Domain & Identity Architecture

- **Canonical Domain Resolution**: Introduced `canonical_domain()` in
  `providers.base` with deterministic normalization (scheme stripping, trailing
  slash stripping, lowercase normalization, default port `:80`/`:443` elimination,
  and custom port preservation). Integrated across `StorageManager`,
  `SearchIndex`, `VersionManager`, MCP server, and CLI to eliminate fragmented
  storage directories and split indexes.
- **Deterministic Query-Aware Page Paths**: Upgraded `page_relpath()` in
  `output_contract.py` to deterministically encode URL query parameters using
  `__q_<key>_<val>` conventions, preserving query-differentiated pages (such as
  API versions) without arbitrary `-2` collision suffixes.
- **Synchronized Manifest (`llms.txt`)**: Aligned `build_manifest()` links 1:1
  with disk-written page files, ensuring AI agents and tools can resolve every
  listed page path directly.
- **URL-Aware Page Resolution**: Extended `StorageManager.load_page()` and MCP
  `read_doc` to accept canonical source URLs directly alongside disk-relative
  paths.
- **Collision-Free Search Sections**: Disambiguated duplicate markdown headings
  in SQLite FTS5 search indexing via ordinal slugging (`#heading`, `#heading__2`),
  preventing silent section deletion on `UNIQUE(url, section_heading)` constraints.
- **Concept Graph Direct ID Lookup**: Added direct `node.id` matching to
  `DocGraph.query()` and `get_related_concepts()`, with duplicate heading node
  disambiguation and cross-file endpoint reference tracking (`referenced_in`).
- **Seed Version Materialization**: Standardized snapshot semver normalization
  with consistent `"v"` prefixing (`v1.0.0`), enabling diffing against initial
  seed versions before subsequent snapshots are captured.

### Fixed - Robustness & Parsing

- **Code-Fence Aware Markdown Chunking**: Fixed heading splitter in `splitter.py`
  and MCP `_extract_topic_bounded` by tracking code fences (```` ``` ```` / `~~~`).
  Python and shell comments (`# comment`) inside code blocks are no longer
  mistaken for section headings.
- **Windows CRLF Delimiter Normalization**: Hardened `_parse_pages_from_text()`
  in `api.py` with multi-line regex accepting `\r?\n` line endings, preventing
  multi-page document collapse on Windows systems.
- **Brand & CLI Alignment**: Aligned all user-facing CLI strings, help texts,
  and error messages to `docharvest`, while retaining `gitbook-dl` as a
  first-class backward-compatible command alias in `pyproject.toml`.

### Changed - Version & Tooling

- Canonical version bumped across all packages, frontend GUI assets, showcase
  docs, and test suites to `11.6.0` with zero drift verified.

## [11.5.1] - 2026-11-13

A web-platform correctness release. No CLI, capture-facade, or MCP contract
changes: the crawled output, storage layout, and tool schemas are identical to
11.5.0. The GUI bundle is rebuilt from the fixed sources, and dark stays the
pinned default with light as the explicit opt-out.

### Fixed - Web UI (frontend)

- **Fixed: native UI follows the theme.** color-scheme is now set on the
  document and mirrored into the color-scheme meta tag, so form controls,
  select popups and scrollbars no longer render as a light island inside the
  dark UI.
- **Fixed: Enter is IME-safe.** The capture, search, diff and domain-rename
  inputs all submit through one helper that cancels the implicit form
  submission first and then ignores Enter while an input method editor is still
  composing (isComposing / keyCode 229). Previously a candidate-selection Enter
  could start a capture or search mid-word.
- **Fixed: scrollbars are visible again.** Both themes now declare the standard
  scrollbar-color / scrollbar-width pair, with a thumb that clears the 3:1
  non-text contrast floor (dark 4.25:1, light 3.56:1). The WebKit
  pseudo-elements are scoped to browsers that do not support scrollbar-color,
  so one styling path wins instead of two competing ones.
- **Fixed: cross-tab theme sync.** A theme change made in another tab is picked
  up via the window storage event, so the pinned theme and the in-page toggle
  cannot disagree after a second tab writes the preference.

### Fixed - Showcase (docs)

- **Fixed: the documentation site** gets the same scrollbar and color-scheme
  treatment, with theme-aware thumbs derived from the brand tokens.

### Fixed - Release tooling

- **Fixed: generate_release_notes.py** joins wrapped changelog summary lines
  into one paragraph instead of emitting a broken sentence per line.

## [11.5.0] - 2026-11-13

The three direction spikes are now part of the product: flag-first ingest
screening (on by default), opt-in incremental refresh, and a dry-run-first MCP
installer. No breaking CLI or capture-facade changes.

### Added — Ingest screening (flag-first)

- Captured content is screened at the normalize boundary for prompt-injection
  shapes (instruction overrides, fake role markers, hidden characters,
  exfiltration directives) and credential-shaped strings. Findings surface as
  `CaptureResult.warnings`, a `## Security findings` section in `llms.txt`, and
  an additive `security_flags` key on MCP `read_doc`.
- **Content is never rewritten by default.** `DOCHARVEST_SCREEN=off` disables
  the pass; `DOCHARVEST_SCREEN_REDACT=1` opts into masking credentials only.
  The scanner is heuristic — flags are a warning, not a verdict.

### Added — Incremental refresh (opt-in)

- `DOCHARVEST_CHANGED_ONLY=1` sends `If-None-Match` / `If-Modified-Since` for
  pages fetched in a previous capture and reuses cached bytes on `304`, so an
  unchanged site transfers no page bodies. The cache lives under
  `<library>/cache/<domain>/` and never inside the capture artifacts. Off by
  default; render mode bypasses it.

### Added — One-command MCP installer

- `docharvest setup --client <claude-code|claude-desktop|cursor|vscode|windsurf|auto>`
  writes the JSON `mcpServers.docharvest` entry (VS Code uses `servers` +
  `stdio`). Dry-run is the default; `--apply` writes, `--force` replaces an
  existing entry. Writes are atomic, parse-back verified, and byte-identical
  rollback on any failure. `--client auto` reports only. No network access.
- `docharvest init` is unchanged for compatibility; the new safe surface is
  `setup` (see `MCP_INSTALLER_SPIKE.md`).

### Changed

- MCP responses may carry `security_flags`; consumers that ignore unknown keys
  are unaffected.
- The fixture HTTP server now emits ETags and counts requests/304s for the
  incremental-refresh tests.

### Notes

- The screening scanner and the incremental cache are prototypes promoted with
  tests; see `SECURITY_SCREENING_SPIKE.md` and `INCREMENTAL_REFRESH_SPIKE.md`
  for threat model, known limits, and the follow-up build plans (family B/C
  installers, cache dedupe, `init`/`setup` unification).

## [11.4.0] - 2026-11-12

Security hardening, a single-owner persistence model, scoped search indexing, and a
first-class batch-capture surface. No breaking CLI or capture-facade changes
(`CaptureOptions`/`CaptureResult` are unchanged; `capture_many` is additive).

### Security

- **GUI bridge confined to the library.** `read_file`, `open_file`, and `open_folder` now resolve through a shared containment check rooted at the library base. Absolute paths outside it are rejected, relative paths are limited to known domain names, and the Windows Explorer call no longer interpolates a path into a shell string.
- **`StorageManager.load_page` cannot escape `pages/`.** Paths are resolved and checked against the pages root, closing the MCP `read_doc` prompt-injection traversal primitive.
- **Mermaid runs in strict mode and is loaded lazily.** Diagram HTML/click handlers are no longer emitted unsanitized; the ~1.6 MB library loads only when a diagram is present. DOMPurify and KaTeX advisories are cleared via overrides.
- **Showcase Next.js bumped to 16.4.6**, clearing the critical Next 16 RCE advisories.

### Fixed — Concurrency and Liveness

- The GUI cancel path clears only its own or stale locks (`force=False`); it can no longer delete a live lock owned by another window, TUI, or CLI capture.
- Windows `OpenProcess` access-denied is treated as "alive", and probe errors as "unknown" (also alive), so a live lock cannot be stolen. Lock release retries a Windows `PermissionError` briefly instead of silently leaking the lock under thread contention.
- `www.` stripping is prefix-only (`strip_www_prefix`), so `a.www.example.com` no longer collides with `a.example.com`.

### Changed — Persistence and Search

- **The facade owns persistence.** `engine.stream_download` no longer constructs its own `StorageManager`, writes `docs.md`, or indexes FTS; the engine returns structured `{pages, provider, discovered, failed}` data and the facade publishes/searches once.
- FTS5 maintenance is scoped to the captured domain (rows are deleted from the external-content index explicitly) instead of rebuilding and re-tokenizing the whole library; the duplicate MCP re-index after a capture is gone.
- `publish()` builds the book and full manifest once per capture instead of once per output root.
- Render mode reuses one Playwright browser for the whole capture and renders sequentially (the sync API is thread-bound); non-render captures stay parallel.
- GUI domain payload carries the book once and reads only 512 bytes per page for titles.

### Added

- **`capture_many(urls, options)`** facade plus `docharvest capture <url...>` and `capture --file urls.txt`. Batches run sequentially, record per-item failures, stop cleanly on cancel, and exit non-zero if any item failed.
- Coverage measurement in CI (`--cov=src/docharvest`, `fail_under = 70`, measured 71% baseline), Python 3.13 in the test matrix and classifiers, a showcase typecheck/lint CI job, pip caching, `npm ci` everywhere, and a `requirements.txt` ↔ `pyproject.toml` drift test.

### Tests

- Added `cancel_check` coverage (pre-crawl, plumbed to the engine, engine error propagation), `DomainLock` thread-contention tests, storage `load_page` traversal tests, MCP `read_doc` traversal and event-loop non-blocking tests, publish byte-equality, and search scoping regressions.

## [11.3.2] - 2026-10-27

Reliable capture queues, safer local browser access, GUI preferences, and documentation updates. No breaking CLI or capture-facade changes.

### Fixed — Capture and Library Flows

- Batch capture now waits for each worker's completion before starting the next URL, including when completion arrives before the start acknowledgement. Each queued URL receives the configured capture options.
- Rejected starts and failed captures are counted separately from successful completions. Cancellation stops the queue; a stalled worker stops the batch without falsely freeing its busy state.
- Cancel and reset retain a live worker's slot and domain locks. Start/cancel/reset state transitions are synchronized to prevent overlapping capture workers.
- Version selection cannot deselect the last explicit version and accidentally request all versions. Library select-all checks domain membership rather than matching selection counts.
- Refined Capture Studio hierarchy and control alignment, corrected semantic icon colors, improved icon-button labels, and distinguished added diff lines. Tab shortcuts no longer switch views while typing in form controls.

### Security — Standalone Browser GUI

- Replaced wildcard CORS with explicit local origins and Host validation. Foreign and opaque origins, including `Origin: null`, cannot invoke local bridge methods or subscribe to capture events. The existing local Vite development proxy remains supported.
- Early rejected requests drain small request bodies with a size limit and socket timeout, preventing Windows connection resets from discarding the intended HTTP error response.
- The browser GUI remains a local desktop companion, not an authenticated service for network deployment.

### Changed — Tests and Packaging

- Added dependency-free frontend regression tests for batch ordering, fast completion, rejected starts, cancellation, stalls, configured options, version selection, library selection, and diff classification.
- Added backend regression coverage for origin/Host rejection, Windows delayed-body responses, worker lifecycle, and domain-lock preservation. Refreshed the bundled GUI and synchronized release versions.
- PyPI automation now runs on version-tag pushes (or manual dispatch), avoiding duplicate uploads when the binary workflow subsequently creates the GitHub release.
- Run `uv run pytest -q -p no:cacheprovider` for Python tests and `node --experimental-strip-types --test src/lib/__tests__/flow.test.mjs src/lib/__tests__/batch.test.mts` from `frontend/` for frontend flow tests. Browser visual and end-to-end acceptance remain separate manual checks.

### ⚙️ GUI Preferences Surface

- **New Preferences tab (`frontend/src/views/SettingsView.tsx`, `Ctrl+8`).** Edits persisted capture configuration — workers, timeout, max pages, retries, minimum content, output mode, snapshot, SPA rendering, path scope, and exclude paths — plus a read-only view of config file locations and `[presets.*]` tables. Capture Studio still supplies its own per-run options; saving preferences does not populate its controls automatically.
- **Config bridge (`ApiBridge.get_config` / `save_config`).** Exposes the merged config and writes it back to the global (`~/.docharvest/config.toml`) or project (`./docharvest.toml`) file. Only capture-related keys are accepted, so the GUI cannot write arbitrary keys.
- **TOML writer (`utils.config.save_config_values`).** Line-preserving merge: comments, presets, and unknown keys survive, and a key that already lives in a legacy `[download]` / `[output]` / `[capture]` table is updated in place instead of shadowed by a duplicate in `[defaults]`.

### Changed — Universal Scraper Framing, Dynamic OpenGraph & 17-Harness SEO

- **Universal Extraction Framing**: Refactored `SupportedPlatforms.tsx` to communicate that DocHarvest is a universal documentation compiler and crawler for any technical website, API portal, developer hub, or SPA, framing dedicated detectors as native AST extraction optimizations with a universal fallback.
- **Dynamic OpenGraph Preview Card**: Implemented Next.js dynamic static OpenGraph image generator at `docs/app/opengraph-image.tsx` using `next/og`, showcasing live metrics (`930+ Tests Passing`, `12 FastMCP Tools`, `17 Agent Harnesses`, `~83% Token Reduction`).
- **Comprehensive Agent Harness SEO Meta**: Expanded `layout.tsx` metadata with high-intent search keywords covering all 17 agent harnesses (Cursor, Claude Code, Windsurf, VS Code / Cline, Roo Code, Copilot Workspace, Antigravity, Gemini CLI, Oh My Pi, OpenCode, Codex, JetBrains, Zed, Continue, Kilo, Grok, Trae, Mistral Vibe) and universal doc scraping queries.
- **Honest Test Stats Drift Guard**: Re-verified test sync drift guards and published claim consistency (`tests/test_stats_drift.py` and `tests/test_naming_drift.py` passing cleanly).

## [11.3.1] - 2026-10-14

### 🛡️ Browser Fallback Grace & Full Test Suite Stabilization

A stabilization and hardening release ensuring zero hard browser dependencies and complete test suite synchronization across all surfaces.

### Fixed & Hardened

- **Zero-dependency browser fallback.** `src/docharvest/gui/server.py` now gracefully falls back to the user's system default browser via standard Python `webbrowser` without requiring Zen Browser or Google Chrome binaries to be pre-installed.
- **Version drift guards synchronized.** Re-aligned canonical version references across 18+ surfaces, including tests (`test_version_drift.py`, `test_gui_bridge.py`, `test_imports.py`), frontend components (`bridge.ts`, `version.ts`, `index.html`), docs constants, and the MCP registry manifest (`server.json`).
- **Retired naming guard allowlist.** Added `RELEASE_NOTES.md` to historical naming drift exemption allowlist in `tests/test_naming_drift.py`.
- **Git ignore anchoring.** Anchored root design and context notes (`/DESIGN.md`) in `.gitignore` so OpenSpec change designs and artifacts remain properly tracked in version control.
- **Full test suite pass rate.** Re-verified the entire 930-test suite with zero failures (`930 passed, 0 failing`), and refreshed published stats and badges.
- **Audit deliverables.** Standardized benchmark comparability reports, execution traces, and scientific changelog.

## [11.3.0] - 2026-10-06

### 🧭 Brand System: one brand, generated everywhere

No feature change. This release exists because the product and its documentation
had quietly become four different brands, and a brand kit drawn by hand would
only have documented the drift.

### Added

- **`brand/brand-kit.svg`** — the identity board: mark, construction, product
  surface, essence, colour, type, physical application, image direction and
  system detail on one generated 3×3 sheet. It is drawn from `brand/tokens.json`,
  so it cannot disagree with the product it documents.
- **`scripts/build-brand-kit.mjs`** — draws every asset from the tokens and the
  geometry table in `docs/brand/BRAND.md` §3.2: `assets/logo.svg`,
  `assets/logo-icon.svg`, `docs/app/icon.svg`, the `docs/public/assets/` copies,
  and `assets/social-preview.svg` (version read from `pyproject.toml`). Runs with
  `--check` in CI.
- **`src/docharvest/brand_tokens.py`** — generated from the same JSON for the
  surfaces that have no CSS: the CLI/TUI and the PyWebView window chrome.
- **`tests/test_brand_assets.py`** — 41 guards over the drawn assets: the mark is
  the documented geometry, the two marks are byte-identical across surfaces, no
  asset uses a colour outside the palette, no asset grows a gradient or glow,
  and the social card's headline cannot run under its terminal panel.
- **OpenSpec SDD integration** — spec-driven development workflows via
  `@fission-ai/openspec` added to the repository. Includes `openspec/` project
  structure, slash command adapters and skills for Antigravity, Claude Code,
  Cursor, Gemini CLI, GitHub Copilot, Codex, OpenCode, and Oh My Pi. Documented
  in `AGENTS.md`. Run `npx @fission-ai/openspec list` for active changes.

### Fixed

- **Two logos, one product.** `assets/logo.svg` — the mark the README ships — was
  still the old hand-drawn cyan/indigo/emerald gradient with a rounded tile and a
  glow, while `docs/app/icon.svg` carried the real zinc-and-amber glyph. The
  README, the avatars and the favicon were visibly different brands. Both marks
  are now drawn from one geometry table.
- **The social card was off-brand.** `assets/social-preview.svg` still used
  Inter + JetBrains Mono, a gradient headline, emerald/pink terminal output and
  rounded corners — none of it in the brand. It is now set in Archivo + Geist
  Mono on the bond, with one amber, square corners, and the package version read
  from `pyproject.toml` so it cannot advertise a dead release.
- **The TUI ran a private palette.** `tui/theme.py` hand-copied the colours and
  had drifted from the tokens (`#111113` vs `#101013`, `#71717a` vs `#8A8A93`,
  `#f85149`/`#3fb950` vs the brand's `#EF4444`/`#34D399`) and set type in Inter
  and JetBrains Mono instead of Archivo and Geist Mono. It now reads the
  generated module and names only roles.
- **The window flashed the wrong colour.** The PyWebView chrome was hard-coded to
  `#090d16`, an off-brand navy; the native backdrop is now `token("bond")`.
- **The TUI carried the retired name.** Theme names `gb-dark`/`gb-light` and the
  app class `GitbookDownloaderApp` still said `gitbook`. They are now
  `docharvest-dark`/`docharvest-light` and `DocHarvestApp` (no shim). The
  `gitbook-dl` command alias is unchanged and still resolves.
- **Test count re-synced.** Published test badge updated to 929 passing
  (regenerated via `node docs/scripts/sync-stats.mjs --run`).

> The `gitbook-dl` alias, `~/.gitbook-downloader/` and the historical CHANGELOG
> entries keep the old name on purpose: they are migration facts, not branding.


## [11.2.0] - 2026-09-28

### Added

- Full-content `llms-full.txt` is emitted beside `llms.txt` for every local and library capture, with deterministic page order and SHA-256 content hashes.
- `search_docs(..., max_tokens=...)` bounds returned snippets by an approximate response budget.
- MCP tool profiles: the default `minimal` schema and explicit `docharvest mcp --profile full` compatibility mode.
- Local growth handoff documents for tool profiles and owner-run promotion actions.
- External registry, directory, launch, sponsor, social, and translation publication remains owner-run; no external mutations were performed in this checkout.

### Fixed

- Showcase build no longer fails typecheck on a red suite: `STATS` is `as const`, so comparing `testsFailing` against `0` raised TS2367 as soon as a real run reported a non-zero count. The value is widened to `number` before comparison.
- `sync-brand-tokens.mjs --check` normalizes line endings before comparing, so a CRLF checkout on `windows-latest` no longer reports the generated stylesheets as stale.
- Four contract tests asserted against deliberately untracked files (`marketing/`, `PRODUCT.md`, `docs/superpowers/`), so they passed in a local working copy and failed in CI. They now guard the tracked surfaces that actually ship.

## [11.1.1] - 2026-09-28

### 🧾 Claim Integrity & Link Correction Patch

No new features. This release exists because several public numbers and links had drifted away
from reality, and a developer tool that overstates itself has no credibility to spend.

### Fixed

- **Test count is now generated, not typed.** The showcase advertised "765 tests passing"
  (`docs/lib/stats.ts`, README badge) while the real suite had grown past 800 — with four
  failures. README body said 686, `docs/HANDOFF.md` said 740. `docs/scripts/sync-stats.mjs` now
  produces those numbers from a real pytest run, `docs/lib/stats.ts` carries the collection date,
  the Pages workflow regenerates them on every deploy, and the site publishes failures as failures
  rather than rounding them away. `tests/test_stats_drift.py` guards the contract.
- **Four failing tests fixed, CI green again.** The Index Sheet redesign removed the hero's tab
  panels and its `@keyframes fadeIn`, but left three tests asserting the removed component — and
  `InstallModal.tsx` still used `animate-fadeIn`, so the install modal's entrance animation had
  been dead. The keyframe and utility are restored in `docs/app/globals.css`, the stale contract
  tests are rewritten against the current architecture, and `tests/test_animation_contract.py` now
  fails any custom `animate-*` class that has no definition.
- **Links point at DocHarvest.** `pyproject.toml` `[project.urls]` advertised the retired
  `RohannShetty/gitbook-downloader` repository and the PyPI description linked to
  `rohannshetty.github.io/gitbook-downloader/`, which 404s. Homepage is now the showcase,
  Repository/Source/Issues/Changelog are the DocHarvest repo, and `PROFILE_README.md`,
  `PRODUCT.md`, `docs/HANDOFF.md` and `marketing/MCP_DIRECTORY_LISTING.md` were corrected too.
- **Docs reconciled**: removed the duplicated "No API key" paragraph in the README, corrected
  `PRODUCT.md` (10 → 12 MCP tools, GitHub Pages path), and replaced the undated coverage claim
  with the command that measures it.

### Added

- **`server.json`** — the official MCP registry manifest (`io.github.RohannShetty/docharvest`,
  PyPI `gitbook-downloader`, stdio), validated against the published registry schema by
  `scripts/check-registry-manifest.py`, plus the `mcp-name:` ownership token in `README.md` that
  the registry requires before it accepts a publish. `tests/test_registry_manifest.py` keeps the
  manifest, package, README token and directory copy in agreement.
- **`marketing/REGISTRY_SUBMISSION.md`** — where DocHarvest is (and is not) listed, the canonical
  name/package/URL fields, the publish sequence, and the identifiers that must *not* be renamed.
- **A footer that answers "what next?"** on the showcase: docs, changelog, license, issues, PyPI,
  releases, star and contact, with the previously broken README anchor corrected.

### Changed

- **The distribution is now `docharvest`.** `pip install docharvest`, `uvx docharvest mcp`.
  `gitbook-downloader` is retired: it keeps its published versions, but no new release will
  appear under that name, and the last one there says so. This is a rename of the *package*, not a
  rewrite — the CLI (`docharvest`), the flags, the output formats and the library layout are
  otherwise unchanged.
- **Version bump to 11.1.1** across the Python package, CLI fallback, Desktop GUI bundle
  (rebuilt), Frontend/Showcase constants, lockfiles and regression suites.

### ⚠️ Breaking changes (11.1.1)

Renaming a package reaches further than the name on the box. Four identifiers changed, and four
deliberately did not:

| | Change | Impact |
| :--- | :--- | :--- |
| PyPI distribution | `gitbook-downloader` → **`docharvest`** | Update `pip install` / `uvx` / requirements pins. The old name's final release points here. |
| Import path | `gitbook_downloader` → **`docharvest`** | `from docharvest.api import capture`. No shim: update imports. |
| Library directory | `~/.gitbook-downloader/` → **`~/.docharvest/`** | Moved automatically on first use, contents intact (`docharvest/paths.py`). Nothing is deleted; if both locations hold captures, both are left alone and the tool says so. |
| Environment variable | `GITBOOK_DOWNLOADER_HOME` → **`DOCHARVEST_HOME`** | The old variable is no longer read. If it is still set, a warning is printed instead of silently using a different library. |
| Config file | `./gitbook-downloader.toml` → **`./docharvest.toml`** | Rename the file in repositories that carry one. |
| CLI | `docharvest` (unchanged) | `gitbook-dl` still works. The `gitbook-downloader` console script is gone with the package name. |

`docs/CHANGELOG.md` entries before this release keep the names that were true when they were
written — rewriting history would make them unreadable.

- **Version bump to 11.1.1** across the Python package, CLI fallback, Desktop GUI bundle
  (rebuilt), Frontend/Showcase constants, lockfiles and regression suites.

### 🎨 One brand, two surfaces (desktop GUI + website)

The desktop GUI and the showcase site had no design language in common. The site spoke
`--bond` / `--rule` / `--ink` / `--match` on Tailwind v4 with square corners; the GUI spoke
shadcn's slate defaults on Tailwind v3 with `0.625rem` corners, a cyan text selection,
gradient buttons, emerald glows and glassmorphism panels. Neither surface could have been
mistaken for the same product.

- **`brand/tokens.json` is now the single source of truth.** `scripts/sync-brand-tokens.mjs`
  generates `docs/app/brand-tokens.css` (website) and `frontend/src/styles/brand-tokens.css`
  (GUI — including the shadcn semantic layer as HSL triplets, so `bg-primary/10` keeps its
  opacity). `tests/test_brand_tokens.py` fails if either surface stops consuming the tokens,
  hard-codes a palette colour or a raw hex, drops below the type floor, or if the two surfaces
  disagree on a value.
- **The desktop GUI is themed from the brand, not from slate.** Neutral zinc ramp, amber
  `--primary`, `--radius: 0px`, flat hairline surfaces. 313 hard-coded palette utilities (cyan,
  emerald, purple, sky, rose, slate, amber) became semantic tokens; the one-colour-per-icon
  habit, the emerald `pulse-glow`, two duplicated glass blocks and the cyan selection colour are
  gone. No component names a colour any more.
- **Type is shared.** The GUI now bundles Archivo + Geist Mono — the two families the website
  self-hosts — instead of loading Plus Jakarta Sans from a Google CDN it never actually applied,
  so the desktop app renders identically with no network.
- **Two real bugs surfaced while unifying:** Tailwind was silently discarding the opacity half of
  every `bg-primary/10`-style utility (the config had no `<alpha-value>` placeholder, so
  translucent panels rendered solid), and `rounded-xl` / `rounded-2xl` were still drawing real
  12px corners even though the brand is square.
- **The GUI has a linter for the first time.** ESLint 10 flat config with typescript-eslint and
  react-hooks. It found 119 problems on first run: 60 dead imports and unused state were removed,
  5 pre-existing errors fixed, and the remaining pre-existing debt (`no-explicit-any`,
  cascading-render effects) is tracked as warnings with the reasons written down. `npm run lint`
  and `npm run typecheck` pass, and CI now runs both plus the GUI build in a new `gui` job, with a
  separate `brand-tokens` job that fails if the generated stylesheets are stale.
- **Mermaid diagrams follow the live theme** (neutral surfaces, one amber accent) instead of a
  hard-coded cyan/blue/indigo palette, and diagrams now switch correctly with light/dark.
- **`docs/brand/BRAND.md` → v2.0**: real token names and values, the application status-colour
  layer, the desktop-GUI rules (roles not hues, square corners, flat surfaces, functional motion,
  visible focus), the shared type scale and the 12px minimum.

## [11.1.0] - 2026-09-19

### 🚀 Autonomous Multi-Agent Swarm Orchestration, Universal Skill Switcher & Zero-Dependency GUI Fallback

Major feature release adding interactive multi-agent autonomous swarm tools, a universal 17+ harness skill installer, empirical AST token reduction benchmarks, zero-dependency browser GUI fallback, comprehensive architectural research reports, and multi-channel developer marketing plans.

### Added

- **Universal Agent Skill & 17+ Harness Matrix** (`docs/components/AgentSkillSwitcher.tsx`):
  Interactive switcher and 1-click install command generator supporting 17 AI IDEs, CLI harnesses, and extensions (Universal `.agents`, Cursor, Claude Code/Desktop, Windsurf, Oh My Pi, VS Code / Cline, Gemini CLI, Codex, OpenCode, Zed, Continue.dev, Kilo, Mistral Vibe, etc.).
- **Autonomous Multi-Agent Simulation Engine** (`docs/components/MultiAgentSimulation.tsx`):
  Interactive 3-stage visual swarm console demonstrating how autonomous agents (Crawler -> Synthesis -> Audit) coordinate DocHarvest MCP tools (`download_docs`, `search_docs`, `read_doc`, `query_doc_graph`) with live telemetry and verified stdio logs.
- **AST Token Reduction Benchmark** (`docs/components/TokenBenchmark.tsx`):
  Side-by-side visual token meter comparing raw HTML soup (42,480 tokens) vs DocHarvest AST-cleaned Markdown (7,240 tokens), empirically proving ~83% token savings.
- **Zero-Dependency Native WebView Fallback** (`src/gitbook_downloader/gui/app.py`, `src/gitbook_downloader/cli.py`):
  Automatic graceful fallback to the embedded HTTP/SSE browser interface when native Edge WebView2 runtime is missing or fails to initialize, eliminating OS runtime dependencies across all Windows, Linux, and macOS systems.
- **Interactive DocGraph & Version Explorer** (`frontend/src/views/DiffView.tsx`):
  Interactive AST concept graph visualizer for browsing pages, headings, endpoints, and code symbols with dynamic Mermaid topology diagrams and entity relationship inspector in the Desktop GUI.
- **Multi-Agent Research Report** (`docs/RESEARCH_MULTI_AGENT.md`):
  Comprehensive analysis of `DomainLock` lease mechanics, SQLite WAL multi-reader concurrency, asynchronous non-blocking workers, and subagent swarm topologies.
- **Multi-Channel Skill Posting & Marketing Plan** (`docs/MARKETING_PLAN.md`):
  Actionable go-to-market plan for agent registries, Hacker News Show HN, Reddit (`r/LocalLLaMA`), X/Twitter launch threads, and LangChain/LlamaIndex/crewAI framework connectors.
- **Feature Audit & Strategic Roadmap** (`docs/FEATURE_AUDIT_ROADMAP.md`):
  Complete audit of all 10 subsystems, competitive gap analysis against 6 alternatives, and a 5-phase enhancement roadmap.

### Changed



- **Version bump to 11.1.0** across core Python package, CLI fallbacks, Desktop GUI constants, Next.js showcase, and regression suites.

## [11.0.10] - 2026-09-18

### 🌐 Standalone Browser GUI & Real-Time Event Bridge

Adds first-class support for running the DocHarvest Desktop GUI in any standard web browser (with automated detection and launch for Zen Browser, Google Chrome, Mozilla Firefox, or the system default), backed by an in-browser `window.pywebview` JS Proxy shim and Server-Sent Events (SSE) streaming.

### Added

- **Standalone Browser GUI Server** (`src/gitbook_downloader/gui/server.py`):
  Lightweight multi-threaded HTTP server that serves the production GUI application assets, automatically injects a transparent `window.pywebview` Proxy shim, and bridges all native desktop GUI APIs to Python's `ApiBridge` without requiring WebView2 or C-runtime dependencies.
- **Automated Zen Browser Detection & Launch**:
  `find_zen_browser()` scans standard installation directories across Windows (`Program Files`, `AppData`, `LocalAppData`), macOS, and Linux to locate and launch the Zen Browser executable directly.
- **Server-Sent Events (SSE) Progress Bridge**:
  `/api/events` endpoint streams live crawl discovery, download counts, and completion statuses directly from Python background threads into browser JavaScript callbacks (`window.onCaptureProgress`, `window.onCaptureDone`).
- **CLI Browser Flags**:
  Added `--browser` (`-b`) and `--port` (`-p`) flags to `docharvest gui` / `gitbook-dl gui` (e.g. `docharvest gui --browser zen --port 4173`).
- **External Event Listener Hooks**:
  Added `add_event_listener` and `remove_event_listener` to `ApiBridge` (`src/gitbook_downloader/gui/bridge.py`) so external servers can subscribe to internal GUI event dispatching.
- **The Index Sheet Showcase Redesign**:
  Updated the Next.js showcase web application with The Index Sheet design system, live capture statistics, and responsive tabbed architecture.

### Changed

- **Version bump to 11.0.10** across all Python modules, frontend constants, showcase packages, test suites, and documentation files.

## [11.0.9] - 2026-09-16

### 🧠 Universal MCP Skill: One Skill for Every MCP-Capable Agent Harness

Documentation release. Confirms and documents that the bundled `docharvest`
skill is a universal integration: the FastMCP v2 server speaks standard MCP
over stdio, so a single harness-neutral `SKILL.md` serves every agent harness
that supports MCP. No tool name, signature, or configuration key changed.

### Changed

- **The bundled skill is harness-neutral**
  (`src/gitbook_downloader/skills/docharvest/SKILL.md`, mirrored at
  `.omp/skills/docharvest/SKILL.md`): the MCP-fallback step no longer tells every
  harness to run `/mcp reload` against `./.omp/mcp.json`. It now states that the
  skill depends only on standard MCP over stdio — portable across Cursor,
  Claude Code/Desktop, VS Code, Windsurf, OpenCode, Codex, and Oh My Pi — gives
  the `docharvest skill install docharvest -o <harness-skills-dir>` command for
  each documented layout, and defers the reload step to the user's own harness,
  naming Oh My Pi's command as the example.
- **README agent-skills section** states the universal MCP skill claim (one
  `SKILL.md`, any MCP-capable harness), the install directories, the one-level
  layout rule, and `--force`.
- **Showcase release feed** (`docs/lib/github.ts` offline fixture) carries the
  same summary, so the website "What's New" block matches the changelog.
- **Version bump to 11.0.9** in `pyproject.toml`, `uv.lock`,
  `src/gitbook_downloader/__init__.py`, `cli.py`, the frontend and showcase
  version constants, both `package.json` manifests, and the prebuilt GUI bundle
  (`cd frontend && npm run build`).

## [11.0.8] - 2026-09-16

### 📦 Packaging Hotfix: GUI and TUI Assets Were Missing From the Wheel

Fixes a ship blocker: `docharvest gui` and `docharvest tui` did not work for
anyone who installed from PyPI. Backwards compatible with 11.0.x.

### Fixed

- **The desktop GUI and terminal UI now ship their assets**
  (`pyproject.toml`): `tool.setuptools.package-data` declared only `py.typed`
  and `skills/*/SKILL.md`, so setuptools left every other non-Python file out of
  **both** the wheel and the sdist. Installed from PyPI, the GUI exited 1 with
  `GUI web assets not found at …/gui/web/index.html` and the TUI could not load
  its `CSS_PATH` stylesheet. Affected every release up to and including 11.0.7 —
  only the standalone PyInstaller executable worked, because `build_exe.py` adds
  those directories explicitly. Now declared:
  - `gui/web/*.html` and `gui/web/assets/*` — the prebuilt desktop UI (62 files)
  - `tui/*.tcss` — the Textual stylesheet
  - `py.typed` — declared since an earlier release but **absent from the source
    tree**, so the declaration was inert; the file now exists and ships.

  Wheel contents went from 58 to 122 entries; the sdist from 127 to 193.

- **`tests/test_packaging.py`** guards the gap in both directions: every
  non-Python file under `src/gitbook_downloader` must be matched by a declared
  `package-data` pattern, and every declared pattern must match a real file. A
  new runtime asset that nobody declares now fails the suite instead of shipping
  broken. Both guards were verified to fail when the declarations are removed.

## [11.0.7] - 2026-09-16

### 🧠 Agent Skills, Non-Blocking Captures & Correct Retrieval

Makes DocHarvest a first-class citizen of agent harnesses and fixes the tool
call and retrieval defects reported against the MCP surface. Backwards
compatible with 11.0.x: no public function signature, tool name, or configuration
key was removed.

### Added

- **Bundled agent skill + installer** (`src/gitbook_downloader/skills/`): the
  `docharvest` skill now ships *inside the package* and is exposed through a new
  `docharvest skill list` / `docharvest skill install <name> -o <harness-skills-dir>`
  command, so any harness directory layout can be served from one canonical,
  versioned copy. The skill is also committed at `.omp/skills/docharvest/SKILL.md`
  next to `.omp/mcp.json`, making the OMP setup zero-config.

### Fixed

- **`download_docs` no longer blocks the MCP server** (`src/gitbook_downloader/mcp/server.py`):
  the synchronous capture facade is now dispatched with `asyncio.to_thread`, so a
  crawl no longer stalls every other request — including the client's own startup
  `tools/list`.
- **Search hits point at real pages** (`src/gitbook_downloader/search/index.py`):
  when a granular page tree exists it is indexed per page using each page's
  `source_url` frontmatter, instead of anchoring every section to the domain root.
  Hits such as `https://docs.example.com/#installation` — which addressed no page
  and made equal headings from different pages silently replace each other on the
  `(url, section_heading)` constraint — become
  `https://docs.example.com/guides/install#installation`. Libraries without a page
  tree keep the previous book-anchored behaviour.
- **Concept graph covers the whole corpus** (`src/gitbook_downloader/search/graph.py`):
  the page walk is recursive (18 of 388 files were being read on a real corpus, so
  `query_doc_graph` reported no matches for documented topics) and node ids are
  directory-relative, so pages sharing a file stem no longer merge into one node.
- **Re-captures no longer mint empty versions** (`src/gitbook_downloader/storage/versioning.py`):
  snapshot comparison ignores the generated `> Captured: …` line, so a
  byte-identical re-crawl of an unchanged site reuses the existing version id
  instead of adding a new version file whose content differed only by a timestamp.
  The comparison is scoped to the generated header (its first lines) on purpose:
  a captured page may legitimately quote `> Captured:`, and rewriting body text
  would corrupt both the comparison and the stored content.
- **Single snapshot per capture** (`src/gitbook_downloader/engine.py`): the engine
  no longer snapshots again after saving. Two snapshot sites per capture meant one
  crawl minted two version files — the second holding content identical to the
  first apart from the generated capture timestamp — while the `version_id`
  reported by `download_docs` still named the pre-capture state, so the newest
  version file and the live `docs.md` never agreed.

  > Known remaining overlap (not addressed here, and unchanged by this release):
  > `engine.stream_download` still persists via its own `save_doc` and then
  > `api.capture` publishes and saves again, so a single library-mode capture
  > records **two** `update_history` rows. Both writes are intentional today
  > (the engine is a self-contained downloader and the facade re-saves the
  > output-contract book), so deduplicating them is a storage-ownership change
  > rather than a patch.
- **`host:port` domains work on Windows** (`src/gitbook_downloader/storage/manager.py`):
  a local docs server (`http://localhost:3000/docs`) could not be stored at all —
  `mkdir("…/docs/localhost:3000")` raised `NotADirectoryError`, and the lock file
  silently became an NTFS alternate-data-stream write on a file named `localhost`.
  New `domain_to_path_name()` maps illegal characters, trailing dots/spaces and
  reserved device names to a safe path segment, and is idempotent so
  `list_domains` (which re-derives the key from the directory name) round-trips;
  ordinary hostnames are byte-for-byte unchanged, so existing libraries do not
  move. The same sanitisation now covers exported file names in the CLI, GUI and
  MCP surfaces.
- **Book-only libraries still index** (`src/gitbook_downloader/api.py`): a failure
  to resolve `pages/` no longer aborts the whole indexing pass — the pass falls
  back to the book content instead of skipping the domain.
- **`read_doc(topic=…)` prefers a named section** (`src/gitbook_downloader/mcp/server.py`):
  selection is ranked heading-exact → heading-contains → body-mention, with the
  most focused heading first inside that tier, so asking for `OAuth` returns the
  `## OAuth Model` section rather than an earlier changelog bullet that mentions it.
- **Search re-index failures reach the caller** (`src/gitbook_downloader/mcp/server.py`):
  an indexing failure is appended to the `download_docs` `warnings` list instead of
  being logged only, so stale search results are visible rather than silent.
- **`serverInfo.version` reports the release** (`src/gitbook_downloader/mcp/server.py`):
  the server advertises `__version__`, applied only when the resolved MCP class
  accepts the parameter so both `mcp` 1.x and 2.x keep working.
- **Documented Oh My Pi configuration corrected** (`README.md`): the client block
  advertised `~/.omp/config.json` with the key `mcp_servers`; OMP reads
  `.omp/mcp.json` (project) or `~/.omp/agent/mcp.json` (user) with the key
  `mcpServers`, and the block now includes the `timeout: 0` needed for full-site crawls.

### Changed

- **`.gitignore`** now re-includes both places the skill ships. A bare `skills/`
  rule matches at **any** depth, so as well as hiding `.omp/skills/` it also hid
  `src/gitbook_downloader/skills/` — the canonical, packaged copy. That second
  hit meant the skill would have shipped in no wheel and no clone while every
  local test still passed, because the files simply existed on disk; CI caught it.
  Both trees are re-included and scoped so build byproducts (`__pycache__`) and
  unrelated local skills stay private.
- **`tests/test_skills.py`** gains shipping guards: a shipped skill file that is
  gitignored, or present on disk but untracked by git, now fails the suite.

## [11.0.6] - 2026-09-05

### 🔍 Search Robustness, Topic Ranking & Export Correctness Patch

Version 11.0.6 is a focused patch release for the MCP tool surface: user search queries are FTS5-escaped so dotted or special-character input can no longer crash search, `read_doc` topic extraction now prefers exact heading matches over sections that merely contain the phrase, and zero-record JSONL exports fail explicitly instead of writing empty files. Backwards compatible with 11.0.x.

### Fixed

- **FTS5-escaped search queries** (`src/gitbook_downloader/search/index.py`): user queries are escaped via the new `_fts_escape()` before reaching the FTS5 `MATCH` expression, so dotted/special tokens (e.g. `2.0.0.9`) are matched as quoted literal phrases **per token** instead of raising `fts5: syntax error`. Plain-word queries keep the implicit-AND behavior, valid `prefix*` queries still work, embedded double quotes are stripped, and orphaned `AND`/`OR`/`NOT` operators are dropped so malformed input degrades gracefully. All search paths (`search_docs`, CLI, GUI bridge) funnel through `SearchIndex.search()`, so they all inherit the escaping.
- **`read_doc(topic=...)` exact-heading matches rank first** (`src/gitbook_downloader/mcp/server.py`): sections whose normalized heading equals the requested topic are selected before sections that merely contain the phrase in body or heading — single-page GitBook sites now return the real section instead of the Table of Contents.
- **Zero-record JSONL exports fail explicitly** (`src/gitbook_downloader/mcp/server.py`, `src/gitbook_downloader/utils/export.py`): `export_to_jsonl()` now returns the record written count, and `export_docs` returns an explicit error telling the user to re-capture when a domain has no stored pages (captured before granular page storage) — no more silent 0-byte export files.

## [11.0.5] - 2026-09-05

### 🔧 MCP Out of the Box, Search-Index Hygiene & Theme-Consistency Patch

Version 11.0.5 is a focused patch release: it ships the MCP SDK as a base dependency so `uvx gitbook-downloader mcp` works with zero extras, lands search-index and snapshot hygiene fixes, and polishes light-mode contrast across the showcase and the GUI. Backwards compatible with 11.0.x.

### Changed

- **MCP SDK is now a base dependency** (`pyproject.toml`): `mcp>=1.2.0` installs with the core package, so `pip install gitbook-downloader` and `uvx gitbook-downloader mcp` both give a working MCP server out of the box. The `[mcp]` extra is kept as a backward-compatibility no-op so existing install instructions keep resolving.
- **Search index hardening** (`src/gitbook_downloader/search/index.py`):
  - Titles and headings are normalized before indexing (zero-width marks, BOM, and control characters stripped) so FTS5 queries match reliably.
  - Insert errors are logged via `logger.warning` instead of failing silently.
  - Per-domain page counts in the `domains` bookkeeping table are real `COUNT(DISTINCT url)` values.
  - New `SearchIndex.remove_domain()` is the supported way to purge stale or orphaned domains from the index.
- **Identical snapshots are skipped** (`src/gitbook_downloader/storage/versioning.py`): re-capturing an unchanged site no longer inflates `versions/` — `VersionManager.snapshot()` returns the existing latest version when the content is byte-identical.
- **`list_domains` filters orphaned index entries** (`src/gitbook_downloader/mcp/server.py`): domains whose storage no longer exists on disk are omitted, so agents never surface phantom docsets.
- **MCP module docstring corrected to list all 12 tools** (`src/gitbook_downloader/mcp/server.py`).
- **Version consistency sweep to `11.0.5`**: `pyproject.toml`, `src/gitbook_downloader/__init__.py`, the CLI direct-script fallback, the GUI bundle (`frontend/`), the showcase (`docs/lib/version.ts`), the README badge, and the TUI header badge are all aligned.

### Fixed

- **CLI `--rag` now actually writes the JSONL export** (`src/gitbook_downloader/cli.py`): the post-capture RAG export produced no file; it now writes `<domain>_rag.jsonl` via `export_to_jsonl`.
- **Graceful `mcp` failure handling** (`src/gitbook_downloader/cli.py`): `gitbook-dl mcp` with a missing MCP SDK prints a friendly install hint instead of a traceback.
- **Showcase light-mode contrast** (`docs/app/globals.css`, `docs/components/`): Export Studio, MCP, Agent Ecosystem, and Install panels are readable in light mode — code islands render via `--code` tokens in both themes, copy buttons and labels got contrast fixes, and the `dark:` variant is re-keyed to the in-app theme toggle via `@custom-variant` instead of `prefers-color-scheme`.
- **GUI Mermaid diagrams re-theme on toggle** (`frontend/src/components/MarkdownViewer.tsx`): diagrams re-render with the active theme, the theme choice persists across restarts (`docharvest_theme` in localStorage), and a conflicting dark-mode icon color was dropped for correct light-mode badge contrast.
- **Stale TUI version badge** (`src/gitbook_downloader/tui/widgets.py`): the header now derives the version from `__version__` instead of a hardcoded literal.

## [11.0.4] - 2026-09-04

### 🚀 Advanced Agent MCP Suite, Granular Storage Loaders & AST-Safe Context Chunker

Version 11.0.4 modernizes the offline agent interface and documentation chunking capabilities:
- Integrates `find_docs` to resolve library/framework names to indexed domains.
- Integrates `read_doc` for AI coding agents to perform AST-safe page and topic reads with token bounding.
- Implements `extract_topic_context` in the splitter, ensuring fenced code blocks, tables, and callouts are never broken mid-element.
- Exposes `load_page` and `list_pages` on `StorageManager` for granular file access without loading monolithic documents into memory.
- Adds comprehensive TDD unit and regression test coverage.

### Added

- **`find_docs` MCP tool** (`src/gitbook_downloader/mcp/server.py`): resolves library queries and aliases (e.g. `"react"`, `"zustand"`) against local library domains and titles.
- **`read_doc` MCP tool** (`src/gitbook_downloader/mcp/server.py`): provides bounded, topic-filtered or page-level context reading for agents without truncating code fences.
- **`extract_topic_context` helper** (`src/gitbook_downloader/splitter.py`): extracts header-bounded Markdown sections and clamps to token budgets without breaking code blocks.
- **`load_page` and `list_pages`** (`src/gitbook_downloader/storage/manager.py`): allows individual page retrieval and page-tree inspection directly from `pages/`.
- **TDD Test Suite** (`tests/test_mcp_advanced_tools.py`): 4 new unit tests covering topic extraction, fence preservation, page tree loaders, and MCP tool execution.

## [11.0.3] - 2026-08-30

### 🛠️ Critical Bug Fixes, Visual Polish, Thread-Safety Hardening & Centralized Marketing Stats

Version 11.0.3 is a focused stability release: it removes 7 user-reported P0 functional bugs, hardens the GUI bridge against a Windows WebView2 race, centralizes the version constant and marketing stats, applies Direction A (Tightened dark) visual polish to the showcase, and lands 17 new regression tests. Backwards compatible with 11.0.x.

### Fixed

- **Invisible install command on showcase** (`docs/components/InstallModal.tsx`): the install panel rendered at `text-cyan/10` (effectively transparent). Bumped to `text-cyan/90` so the command is now readable.
- **PDF export toast printed `undefined`** (`frontend/src/components/DocReaderModal.tsx`): the modal read `res.file` but the Python bridge returns `res.path`. The toast now shows the real file path.
- **DiffView always showed a fake `["1.0.0"]` snapshot list**:
  - `src/gitbook_downloader/gui/bridge.py` `list_library()` now includes a real `snapshots: list[str]` field populated from `VersionManager.list_snapshots()`.
  - `frontend/src/views/DiffView.tsx` removes the hardcoded fallback and shows an empty state when no snapshots exist.
- **Capture Studio Batch tab had no Run button**: the URL queue was decorative. Added a `Run Batch` button (and a matching `Cancel Batch` button) that calls `pyApi.startCapture` once per URL sequentially, reusing the existing `ProgressEvent` pipeline.
- **CLI `--rag` and `--pdf` post-capture exports had a broken path ternary** (`src/gitbook_downloader/cli.py:215-219, 230-234`): the right-hand branch was dead because of `or result.local_path` precedence. Rewrote as straight `if exports_dir.exists(): ... else: ...` blocks.
- **Hardcoded `User-Agent: gitbook-downloader/9.0.0`** in the bridge `detect()` method: now uses `f"gitbook-downloader/{__version__}"`.
- **Stale CLI `--fast-ast` flag** (`src/gitbook_downloader/cli.py:524-525`): registered but never read, with no slow alternative. Removed from argparse entirely.
- **CommandMenu showed fake `Tab 1..Tab 6` shortcuts** that did not match the real bindings. Replaced with the real shortcuts (`Ctrl+K` command palette, `1..5` tab switch, `Ctrl+T` theme toggle, `Ctrl+R` refresh diagnostics) and added a `KEYBINDINGS` constants object.

### Changed

- **Centralized version source of truth** at `11.0.3`:
  - `src/gitbook_downloader/__version__` is the canonical source.
  - `src/gitbook_downloader/cli.py` direct-script fallback aligned.
  - `src/gitbook_downloader/gui/bridge.py` `User-Agent` and `getSystemInfo` now use the live `__version__`.
  - `frontend/src/lib/bridge.ts` `getSystemInfo` fallback aligned.
  - `README.md` version badge updated.
  - `docs/lib/version.ts` `VERSION` constant updated.
  - `frontend/index.html` GUI window title updated.
- **Centralized marketing stats** at `docs/lib/stats.ts`:
  - New `STATS` object exports `agentsShipped`, `harnesses`, `pagesCaptured`, `reductionPct`, `speedPagesPerSec`, `captureTimeSec`.
  - `Hero.tsx` (4 sites), `AgentEcosystemShowcase.tsx` (2 sites), `PersonaShowcase.tsx` (1 site), `ExportStudioPreview.tsx` (`total_pages` + `harvest_timestamp`) now read from `STATS`.
- **Defined missing `animate-fadeIn` keyframe** in `docs/app/globals.css`. The keyframe was referenced 4× in `Hero.tsx` but never defined. Existing `prefers-reduced-motion` media query still neutralizes the animation for users who request it.
- **Unified spacing scale** across the showcase: `gap-3 → gap-4`, `py-20 → py-16` (and `py-12 → py-8` where consistent). 21 substitutions across 11 components.
- **Hero direction-A polish**: dropped the two decorative radial glows, collapsed the redundant `STATUS:` / `TIME:` labels into a single dot-separated line, reduced hero gradient overlay opacity.
- **CLI command canonicalization** (`README.md`): the `docharvest capture` verb is the primary form; `crawl` is documented as a documented alias.
- **Removed dead `open_local_folder` alias** from `src/gitbook_downloader/gui/bridge.py` (never called from the TS surface, never typed in the frontend).
- **Hardened `_emit_to_js` against the Windows WebView2 message-loop race** (`src/gitbook_downloader/gui/bridge.py`): the bridge now enqueues emit calls on a `queue.Queue` consumed by a dedicated `ApiBridge.emit-drain` daemon thread. The drain thread is the only caller of `window.evaluate_js` and is started automatically by `set_window()` and stopped in `cleanup()`.
- **CLI banner dedupe**: extracted a `_banner(title, char, width)` helper that returns `(top_rule, title_line, bottom_rule)`. Replaced 8 inline `print("─" * 60)` / `print("=" * 50)` blocks across `cmd_capture`, `cmd_search`, `cmd_list`, `cmd_history`, `cmd_diff`, and `cmd_config` with `_banner()` calls.
- **Fixed `bg-border-border/60` Tailwind typo** in 8 component files (AgentEcosystemShowcase, DocTypeSelector, ExportStudioPreview, FeatureMatrix, GithubReleaseFeed, McpShowcase, OutputContract, PersonaShowcase). Now `bg-border/60` everywhere.
- **CommandMenu Global Shortcuts group**: added a new disabled `CommandGroup` documenting the 3 real global bindings (`Ctrl+K`, `Ctrl+T`, `Ctrl+R`) so the user can discover them via the in-app command palette.
- **GUI shell parity**: `frontend/src/views/CaptureStudio.tsx` spacing tokens aligned to the showcase's 4-step scale. `frontend/src/components/CommandMenu.tsx` shortcut chips use the cyan accent to match the showcase.

### Added

- **17 new regression tests** covering every P0/P1/P2 fix and every hygiene refactor. New test modules:
  - `tests/test_version_drift.py` — version constant drift across 5 files.
  - `tests/test_stats_drift.py` — STATS-only source of truth across 16 components.
  - `tests/test_install_modal_opacity.py` — install text opacity regression.
  - `tests/test_doc_reader_toast.py` — PDF toast reads `res.path`.
  - `tests/test_diff_view_snapshots.py` — DiffView + bridge `snapshots` field.
  - `tests/test_batch_run_button.py` — Batch Run + Cancel Batch buttons.
  - `tests/test_cli_rag_pdf_paths.py` — straight `if exports_dir.exists()`.
  - `tests/test_command_menu_shortcuts.py` — no fake `Tab N`, real bindings.
  - `tests/test_fast_ast_removed.py` — `--fast-ast` not in argparse / help.
  - `tests/test_visual_anchors.py` — Hero, InstallModal, Batch, DiffView anchors.
  - `tests/test_typo_classes.py` — `bg-border-border`, `text-cyan/10` banned; `animate-fadeIn` keyframe defined in `globals.css`.
  - `tests/test_bridge_contract.py` — every Python method has a TS counterpart; `list_library` includes `snapshots: list[str]`.
  - `tests/test_cli_banner.py` — `_banner()` helper used in every command.
  - `tests/test_bridge_dead_alias.py` — `open_local_folder` removed from both Python and TS sides.
  - `tests/test_bridge_thread_safety.py` — 50-burst queue dispatcher delivery + drain-thread lifecycle smoke.

### Verified

- 661/661 tests pass on Windows + Python 3.13.
- `gitbook-dl --version` reports `gitbook-downloader 11.0.3`.
- End-to-end capture: `gitbook-dl capture https://docs.readthedocs.io/en/stable/ --max-pages 3` produced a 3-page harvest with library + local outputs, banner via `_banner()` renders correctly.
- User-Agent verified at runtime: `gitbook-downloader/11.0.3`.
- Showcase builds with zero errors / zero warnings (`docs/`).
- `list_library()` returns real `snapshots: list[str]` for every domain (e.g. `["1.0.0"]` for a fresh capture, ordered newest-first).

---

## [11.0.2] - 2026-08-30

### 🎨 Showcase UI/UX Overhaul & Centralized Version Constant
Version 11.0.2 polishes the marketing showcase and tightens version-bump hygiene.

- **Showcase UI/UX overhaul & light/dark contrast fixes**:
  - `Hero`, `Header`, `Footer`, `FeatureMatrix`, `PersonaShowcase`, `InstallModal`,
    `DocTypeSelector`, `ExportStudioPreview`, `McpShowcase`, `OutputContract`,
    `FaqSection`, `AgentEcosystemShowcase`, `GithubReleaseFeed` rewritten for
    improved light/dark theme contrast and motion consistency.
- **Live GitHub release markdown parser**: `GithubReleaseFeed.tsx` now parses
    release bodies as structured markdown (headings, bullet lists, code) instead
    of plain text.
- **Centralized showcase version source of truth**:
  - Added `docs/lib/version.ts` exporting `VERSION` and `DOWNLOAD_URLS`.
  - `Hero`, `Header`, `InstallModal`, `Footer`, and `FeatureMatrix` now import
    `VERSION` instead of hardcoding `11.0.1` inline literals.
- **GUI window title**: `src/gitbook_downloader/gui/web/index.html` title
    synchronized to `DocHarvest v11.0.2`.
- **Showcase test infra scaffold (untracked, not yet active)**:
  - `docs/components/__tests__/tokens.test.tsx` will fail against the current
    showcase palette (`text-cyan-*`, `bg-zinc-*`) — design intentionally keeps
    the marketing-page palette shades. See `_tokens_codemod.mjs` for the
    planned semantic-token migration. Not wired into CI.
  - `docs/lib/github.ts` mock release data and `ExportStudioPreview.tsx`
    preview string both still cite v11.0.1 — these are snapshot fixtures
    describing historical captures, not the live version.
  - Vitest suite is not executed for this release; runtime behavior is
    covered by the existing engine/facade/TUI integration smoke checks.

---

## [11.0.1] - 2026-08-28

### 🛠️ Fixed & Improved: Playwright Error Handling, Capability Check & Badge Synchronization

- **Loud Playwright Rendering Diagnostics & Error Propagation**:
  - Fixed an issue in `engine.py` where Playwright missing errors were caught silently during `--render` mode, causing unexpected fallback to static scraping.
  - When `--render` is active and Playwright/Chromium is unavailable, the engine now immediately reports the missing dependency and provides the exact installation command.
- **Context-Aware SPA Warnings in `api.py`**:
  - Differentiated zero-page capture warnings when `--render` is active versus when static capture is attempted, preventing recursive "try --render" suggestions when `--render` was already used.
- **Dynamic Render Capability Check in Desktop GUI**:
  - Added `is_render_available` method to the PyWebView API bridge and client.
  - Toggling `Headless SPA (ON)` now verifies local Playwright availability in real time and prompts with actionable installation steps if needed.
- **Engine Badge & Version Consistency**:
  - Synchronized `CaptureStudio.tsx`, `AppSidebar.tsx`, `AboutModal.tsx`, `OnboardingTour.tsx`, and `bridge.ts` to `v11.0.1`.

---

## [11.0.0] - 2026-08-28

### 🚀 Major Architectural Rehaul: Impeccable shadcn/ui Desktop, MCP v2 Protocol, Semantic DocGraph & 8 Verified Providers

Version 11.0.0 represents a ground-up upgrade of DocHarvest:
- **Impeccable shadcn/ui Desktop GUI**:
  - React 18 + Vite 6 + Tailwind CSS desktop app with PyWebView 6 bridge.
  - Interactive **Onboarding Tour** (`OnboardingTour.tsx`) stored in persistent localStorage.
  - Full **In-App Documentation Portal** (`InAppDocsView.tsx`) covering architecture, CLI flags, and MCP setup.
  - Advanced **Markdown Viewer** (`MarkdownViewer.tsx`) featuring syntax-highlighted code blocks, Mermaid diagram rendering, dynamic Table of Contents sidebar with scrollspy, and reading time estimation.
  - Native **Headless SPA (`ON`/`OFF`)** toggle and smart detection banner with 1-click SPA mode.
- **Model Context Protocol (MCP v2) Compliance**:
  - Upgraded `gitbook_downloader.mcp.server` with 10 native tools.
  - Added **MCP Resources** (`docs://{domain}/book`, `docs://{domain}/manifest`).
  - Added **MCP Prompts** (`prompt://search-docset`, `prompt://summarize-library`).
  - Dynamic runtime compatibility for both `mcp<2` (`FastMCP`) and `mcp>=2.1` (`MCPServer`).
- **Semantic DocGraph Intelligence**:
  - Built `DocGraph` engine (`src/gitbook_downloader/search/graph.py`) for non-linear conceptual navigation (`query_doc_graph`, `get_related_concepts`).
  - Extracts page hierarchy, API endpoints, code symbols, and cross-links with minimal token consumption.
- **8 Dedicated Platform Providers**:
  - Full provider hierarchy: `GitBook` (100) → `Mintlify` (90) → `Docusaurus` (80) → `Nextra` (75) → `VitePress` (72) → `MkDocs` (70) → `ReadMe` (65) → `ReadTheDocs` (60) → `Generic` (0).
- **Loud SPA Diagnostics & Headless Rendering**:
  - Opt-in Playwright rendering (`--render`) for JavaScript-rendered SPAs (e.g. `omp.sh/docs`).
  - Upgraded wait strategy to monitor `networkidle` state and DOM text population inside `<main>` / `<article>` / `#root`.
  - Loud failure diagnostics detecting empty shells and anti-bot challenge interstitials (Cloudflare/DataDome).
- **Single-Binary Packaging Pipeline**:
  - Standardized on unified `docharvest` binaries across Windows, Linux, and macOS in `build_exe.py` and GitHub Actions.
- **14-Client IDE Integration**:
  - Verified JSON configs for Claude Code, Cursor, Windsurf, VS Code (`servers` key), Zed, JetBrains, Cline, Continue.dev, Kiro, OpenCode, Pi / Oh My Pi, Antigravity, and Codex CLI.

---

## [10.0.1] - 2026-08-23

### 🛠️ Quality & UI Polish Hotfix: Binary Naming, Project Rename & About Telemetry

Version 10.0.1 resolves key UI state discrepancies, completes the standalone executable renaming (`docharvest.exe`), adds project renaming inside the Document Library, and introduces an interactive About section with full creator attribution.

### Fixed & Improved in v10.0.1
- 🏷️ **Universal Brand & Binary Propagation**:
  - Standalone build pipeline (`build_exe.py`) updated to produce `docharvest.exe` (primary) alongside `gitbook-dl.exe` for backwards compatibility.
  - Added `docharvest` CLI command entry point in `pyproject.toml` (`[project.scripts]`).
  - Desktop GUI window title, sidebar header, and Capture Studio badges updated to `DocHarvest v10.0.1` and `v10.0 Engine`.
  - `.github/workflows/build-release.yml` now stages and publishes both `docharvest-*` and `gitbook-dl-*` cross-platform binaries.
- ⚡ **Document Library Badge Race Condition Fixed**:
  - Eliminated the tick-0 mock fallback in `frontend/src/lib/bridge.ts` that caused the count badge to flash `(1)` before the WebView2 Python bridge attached.
  - Cleaned the sidebar navigation item badge for a distraction-free library view.
- ✏️ **Project Rename Feature in Document Library**:
  - Added `StorageManager.rename_domain` and `SearchIndex.rename_domain` to safely update directory paths, metadata JSON, and SQLite FTS5 search index entries.
  - Added a **Rename (✏️)** action button on library cards and an interactive rename modal dialog in `frontend/src/views/LibraryView.tsx`.
- ❤️ **Interactive About Modal & Creator Attribution**:
  - Added `frontend/src/components/AboutModal.tsx` displaying engine specifications (AST + FastMCP + fpdf2), runtime telemetry, GitHub/Showcase links, and **"Made with ❤️ by Rohan Shetty"**.
  - Accessible via the sidebar footer heart trigger and the `Ctrl+K` command menu.

---

## [10.0.0] - 2026-08-23

### 🌾 The DocHarvest Rebrand, GitHub Pages Showcase Site & Release Automation

Version 10.0.0 marks the official rebranding to **DocHarvest** (*Turn Any Documentation Site into LLM-Ready Markdown, Vector Context & Offline Books*), introducing a modern React + shadcn/ui showcase landing site, single-job release automation with structured markdown release notes, and a complete multi-channel distribution kit.

### Added & Improved in v10.0.0
- 🏷️ **DocHarvest Brand Identity & Marketing Engine**:
  - Transitioned project identity from legacy single-purpose downloader to the comprehensive **DocHarvest** AI knowledge engineering platform.
  - Canonical `.agents/product-marketing.md` established across all three core ICPs (AI/RAG engineers, offline developers, and DevOps/archival teams).
- 🌐 **React + shadcn/ui GitHub Pages Showcase Site**:
  - Fully responsive landing page in `docs/` built with React 18, Vite, Tailwind CSS, and shadcn/ui design tokens.
  - Interactive Doc-Type selector (GitBook, Mintlify, Docusaurus, Nextra, ReadMe, VitePress), live terminal simulator, and direct binary download matrix.
  - Automated `.github/workflows/pages.yml` deployment workflow.
- 🔧 **Single-Job Release Workflow & Automated Notes Generation**:
  - Refactored `.github/workflows/build-release.yml` to decouple binary builds from release publishing.
  - Added `scripts/generate_release_notes.py` for automated categorization (Features, Fixes, Architecture, Downloads, and SHA-256 checksums), eliminating duplicate changelog links on GitHub.
- 📢 **Comprehensive Social Launch Kit & Distribution Strategy**:
  - Multi-platform launch templates for X/Twitter, Reddit (`r/LocalLLaMA`, `r/Python`, `r/selfhosted`, `r/OpenAI`), Hacker News (Show HN), and Dev.to under `marketing/`.
  - Detailed `docs/SEO_GUIDE.md` for GitHub repository topics, description, and OpenGraph social preview assets.

---

## [9.0.1] - 2026-08-23

### 🛡️ Engine Hardening, SPA Fast Crawling, Self-Recovering Locks & Premium UI Overhaul

Version 9.0.1 delivers robust multi-process lock safety with automatic dead-process PID detection, high-performance auto-scoping for single-page documentation apps (e.g. `pi.dev`), real-time discovery telemetry, and an overhauled premium Shadcn UI design contract with motion transitions.

### Added & Improved in v9.0.1
- 🔒 **Self-Recovering Domain Locks & Cross-Platform PID Liveness**:
  - Implemented cross-platform OS process validation (`is_process_running(pid)` with Windows `OpenProcess`/`GetExitCodeProcess` and POSIX `os.kill(pid, 0)`).
  - Automatically reclaims abandoned lock files if the owning process crashes or terminates unexpectedly.
  - Added `StorageManager.list_active_locks()`, `StorageManager.clear_all_locks()`, and `atexit` auto-cleanup handlers.
- 🧭 **Intelligent Path-Scope Auto-Inference for Single-Page Apps (SPAs)**:
  - When capturing targets without sitemaps/llms.txt (such as `https://pi.dev/docs/latest`), the crawler automatically bounds discovery to the URL's subpath prefix, preventing runaway crawls into marketing homepages, news, and external assets.
  - `_bfs_crawl` now emits live discovery events (`phase: "discovered"`) in real time to the GUI telemetry terminal.
- ⚡ **Cooperative Non-Blocking Cancellation & Zombie Thread Elimination**:
  - Implemented cooperative `cancel_check: Callable[[], bool]` across `stream_download` and `_bfs_crawl`.
  - Immediate `ThreadPoolExecutor.shutdown(wait=False, cancel_futures=True)` on cancel request, releasing system resources without hung threads.
- 🔌 **Socket Connection Timeouts**:
  - Injected `DEFAULT_CONNECT_TIMEOUT = 5.0s` into `TimeoutHTTPAdapter` to eliminate hung TCP socket handshakes.
- 🎨 **Premium Shadcn Desktop GUI & Motion Overhaul**:
  - Redesigned **Capture Studio** with glowing status indicators, animated radial progress gauge with live speed metrics (pages/sec), and filterable real-time terminal logs.
  - Added prominent **Active Storage Lock Banner** with one-click **Unlock & Force Reset** action.
  - Upgraded **Document Library**, **Export Studio**, **Snapshot Diff**, **Search Studio**, and **Diagnostics** views with refined glassmorphism cards and micro-interactions.

---

## [9.0.0] - 2026-08-23

### 🚀 Major Stable Release: Modern shadcn/ui Desktop Architecture, AI RAG Pipeline & Universal Scoper

Version 9.0 marks the official stable release of **GitBook Downloader v9**, featuring a complete frontend re-engineering with **React 18 + Vite + Tailwind CSS + shadcn/ui**, pure Python PDF generation via `fpdf2`, native Windows Explorer integration, automated documentation-root scoping for subpage URLs (e.g. `ui.shadcn.com/docs/installation`), and AI-ready vector JSONL RAG export pipelines.

### Added & Improved in v9.0 Stable
- 🎨 **shadcn/ui Design System**:
  - Re-architected desktop frontend using Radix UI primitives and shadcn zinc dark/light tokens.
  - Collapsible sidebar with active indicators, badge telemetry, and theme switching.
  - Universal `Ctrl+K` / `Cmd+K` Command Palette for rapid view switching and document lookup.
  - Light/Dark theme-adaptive Sonner toast notification system.
- ⚡ **Pure Python PDF Generation Engine (`fpdf2`)**:
  - Zero C/GTK+ external dependencies: generates true binary `%PDF-` document books with syntax-highlighted code blocks, clean typography, headers, and footers directly from markdown.
- 📁 **Native Windows Explorer & System Reader Integration**:
  - Added direct Windows Explorer highlighting (`explorer.exe /select,"<path>"`) and system-associated document viewing for exported PDFs, Markdown files, and JSONL datasets.
  - Added in-app split Document Reader with live page browsing, filtering, and single-click markdown copying.
- 🔍 **Universal Doc-Root Auto-Expansion Engine**:
  - When given sub-page URLs (such as `https://ui.shadcn.com/docs/installation`), the engine automatically detects and expands to the documentation root (`/docs`), capturing all related documentation pages unless an explicit `--path-scope` is requested.
- 📦 **RAG & AI Vector Dataset Export Studio**:
  - Direct export of offline documentation sets into structured JSONL format tailored for LangChain, LlamaIndex, OpenAI embeddings, and ChromaDB.
- 🛡️ **Zero-Crash Worker Lifecycle & Thread Safety**:
  - Safe stop/cancel/restart state machine preventing "capture is already running" race conditions.
  - 100% test coverage with 484 unit and integration tests.

---

## [9.0.0-beta.1] - 2026-08-23

### ⚡ v9.0 Beta Release: React + shadcn/ui Desktop Architecture & RAG Export Studio

Version 9.0 Beta introduces a complete frontend rewrite powered by **React 18 + Vite + Tailwind CSS + shadcn/ui** running inside Edge WebView2, featuring a collapsible sidebar, universal `Ctrl+K` command palette, batch capture queue, in-app split Markdown reader with Table of Contents, RAG/AI vector JSONL export studio, and zero-runtime standalone Windows packaging.

### Added
- **Complete shadcn/ui React Frontend Architecture (`./frontend`)**:
  - Rebuilt desktop interface using Radix UI primitives and shadcn zinc design tokens.
  - **Collapsible Modern Sidebar (`AppSidebar`)**: Sleek navigation with active status indicators, badge counts, theme switcher, and command menu shortcuts.
  - **Global Command Menu (`Ctrl+K` / `Cmd+K`)**: Fast keyboard-driven navigation across views, direct library doc opening, and storage actions.
  - **Batch Capture Queue**: Queue multiple documentation websites to crawl sequentially in the background.
  - **Export Studio**: One-click export of captured documentation sets directly to **JSONL** (formatted for LangChain, LlamaIndex, OpenAI embeddings, ChromaDB), **PDF**, or concatenated **book.md**.
  - **Interactive Split Document Reader**: In-app reader modal with page filtering, table of contents, char count telemetry, and copy-to-clipboard.
  - **Sonner Toast System**: Toast alerts for in-flight crawler notifications and file exports.
- **Python Bridge Extensions (`src/gitbook_downloader/gui/bridge.py`)**:
  - Added `export_doc(domain, format_type, custom_path)` supporting `.md`, `.pdf`, and `.jsonl`.
- **Automated Frontend Build Pipeline (`build_exe.py`)**:
  - `build_exe.py` automatically runs Vite compilation before PyInstaller packaging for seamless standalone distribution.

---

## [8.0.0] - 2026-08-23

### 🚀 Major Release: Modern Windows Desktop GUI Application & Standalone Executable

Version 8.0 transforms **GitBook Downloader** from a command-line utility into a modern **Windows Desktop GUI Software Application** powered by Edge WebView2 (`pywebview`), featuring 60fps motion animations, a glowing radial progress gauge, live crawl streaming logs, in-app Markdown reader, instant full-text search studio, snapshot diff visualizer, and standalone single-file executable distribution.

[Historical GitBook Downloader v8 Capture Studio image](https://github.com/RohannShetty/DocHarvest/blob/a053dc02160e4c4ae2a3018cd5a1b6632d6c341b/assets/capture_studio.png)

### Added

- **Modern Desktop GUI Application (Edge WebView2 Runtime)**:
  - Native hardware-accelerated Windows application window (`gitbook-dl` or double-clicking the `.exe`).
  - Dark glassmorphic design system (`#090d16` canvas, frosted glass blur, electric cyan `#06b6d4` & hyper sapphire `#3b82f6` accents, custom light/dark theme toggle).
  - **Dynamic 60fps Motion Progress**:
    - Animated SVG radial circular gauge displaying real-time percentage completion.
    - Animated striped linear progress meter with glowing sweep head.
    - 4 live telemetry stat cards: Discovered URLs, Downloaded Pages, Failed/Skipped Pages, and Elapsed Time counter.
    - **100% Completed Emerald State**: Dynamic shift to vibrant emerald green (`#10b981`) upon crawl completion with glowing completion badges.
  - **Live Syntax-Highlighted Crawl Terminal**:
    - Color-coded live stream (`[DISCOVERED]`, `[DOWNLOADED]`, `[ERROR]`, `[COMPLETE]`) with auto-scroll lock, copy-to-clipboard, and clear controls.
  - **Active In-Flight Cancellation**:
    - Dedicated "Cancel Capture" button and `Esc` keyboard shortcut to immediately abort running crawls safely without data corruption.
  - **Document Library Explorer & Reader**:
    - Real-time catalog of all captured documentation sites, page counts, disk sizes, snapshot histories, and crawl dates.
    - In-app split-screen Markdown Reader modal supporting both full `book.md` viewing and individual page navigation.
    - Instant "Open in Windows Explorer" folder integration.
  - **Search Studio**:
    - Fast SQLite FTS5 documentation search across all downloaded doc sets with keyword match highlighting and relevancy ranking.
  - **Snapshot Diff Visualizer**:
    - Side-by-side and unified version diffing between snapshots.
  - **Diagnostics & Telemetry**:
    - Crawl performance metrics, provider detection evidence rules, and system environment reporting.
- **Multi-Page Stream Parsing**:
  - Added `_parse_pages_from_text` in normalization to reconstruct individual `CapturedPage` instances from streamed multi-page scrapes (e.g. 360+ pages from OpenAlgo).
- **Standalone Windows Executable (`dist/gitbook-dl.exe`)**:
  - Single 23.5 MB self-contained binary bundling Python 3, PyWebView, WebView2 bridge, and all frontend assets with zero external dependencies.
  - **Dual-Mode Launcher**: Bare invocation / double-click opens the Desktop GUI; CLI arguments (e.g. `gitbook-dl capture <url>`) run in headless console mode.

### Changed

- **Direct Enter-to-Download**: Pressing `Enter` in the URL bar initiates provider detection and starts the download immediately.
- **Automatic Library Refresh**: Library catalog and FTS search indexes are automatically updated and populated immediately upon capture completion.
- **Version bump**: Upgraded project version to `v8.0.0` across all metadata, CLI, TUI, and GUI runtime bridges.

---

## [7.0.1] - 2026-08-23

### Fixed

- Fixed character-encoding crashes on Windows PowerShell and Command Prompt when printing Unicode page titles.
- Hardened provider detection fallback when sites return plain text or custom headers.
- Fixed CLI `--preset` argument handling for custom configuration profiles.

---

## [7.0.0] - 2026-08-22

### Added

- **Capture facade** — `gitbook_downloader.api.capture(url, options)` is the single entry point shared by CLI, TUI, GUI, and MCP server.
- **Output contract writer** — Every capture produces four artifacts: a page tree with YAML frontmatter (source URL, title, crawl date, SHA-256 hash, site version), a combined `book.md` with table of contents, and an `llms.txt` manifest.
- **Textual TUI** — Terminal UI with wizard, library browser, search, snapshot diff, and diagnostics screens.
- **TOML presets** — `[defaults]` and `[presets.<name>]` in `gitbook-downloader.toml`.
- **MCP server** — Route all AI agent queries directly through `api.capture`.

---

## [6.0.0] - 2026-07-16

### Added

- Multi-provider architecture with priority-based auto-detection: GitBook, Mintlify, Docusaurus, ReadTheDocs, and generic HTML fallback.
- Per-domain storage under `~/.gitbook-downloader/docs/<domain>/`.
- Automatic snapshots before re-download, plus diff between snapshots.
- Full-text search over the library (SQLite FTS5, BM25 ranking).
- MCP server with eight async tools for AI assistants.
- JSONL export for RAG pipelines.
