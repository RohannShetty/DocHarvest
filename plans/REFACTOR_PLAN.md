# DocHarvest Architecture, SEO & Hardening Refactor Plan

**Scope:** Four workstreams executed strictly in **A → C → B → D** order:
- **Stream A (Core Python):** Eliminate circular dependencies via pure leaf modules, fix critical correctness/security/concurrency bugs across URL identity, locking, SQLite FTS5, capture pipeline, MCP server, installers, GUI server/bridge, and TUI cancellation.
- **Stream C (Showcase Website — `docs/`):** Fix AI-search crawler visibility, Hero demo bug, factual claims drift, and expand `https://rohannshetty.github.io/DocHarvest/` with four static SEO subpages (`/mcp/`, `/platforms/`, `/outputs/`, `/compare/`) plus accurate `llms.txt` + `llms-full.txt`.
- **Stream B (Desktop/Browser Studio — `frontend/`):** Type the Python↔React bridge, fix the `CaptureStudio` batch/stream race and idle 60fps loop, extract shared Mermaid handling, fix keyboard/reader/library/diff/copy bugs, and rebuild `src/docharvest/gui/web/`.
- **Stream D (ADRs, Glossary, CI & Hygiene):** Update `GLOSSARY.md`, `docs/factory/PROJECT.md`, `docs/SEO_GUIDE.md`, `docs/CLAIMS.md`; add ADRs 0003–0006; harden CI/release workflows (`publish.yml`, `build-release.yml`, `ci.yml`); remove personal/dead repo residue.

**Hard Invariants Across Every Package:**
1. **100% Backwards Compatibility:** Public signatures and shapes for `docharvest.api` (`CaptureOptions`, `CaptureResult`, `CaptureBatchResult`, `CaptureError`), CLI commands/flags (including `gitbook-dl`, `init`, and `setup`), MCP tool names/schemas (`minimal` & `full`), `ApiBridge` JSON responses, and `~/.docharvest/` on-disk layout remain unbroken.
2. **Zero New Dependencies:** No new Python or npm dependencies are added. `mcp`, `textual`, and `pywebview` remain base dependencies in `pyproject.toml`.
3. **Prototype Flags Preserved:** `DOCHARVEST_CHANGED_ONLY=1` and `DOCHARVEST_SCREEN` / `DOCHARVEST_SCREEN_REDACT=1` stay behind their environment flags while their bugs are fixed.
4. **Green Gate Per Package:** Every package is independently shippable and leaves the full Python, Frontend, Docs, and Brand verification gates passing.

---

## Target Architecture

### Python Modular Monolith (`src/docharvest/`)

```text
+-----------------------------------------------------------------------------+
|                           INTERFACE SURFACES                                |
|  cli.py    |   tui/ (EngineProtocol)   |  gui/{app,server,bridge}.py  | mcp/|
|  (CLI)     |   (Textual TUI)           |  (PyWebView + Loopback HTTP) |     |
+-----+------+-------------+-------------+---------------+--------------+--+--+
      |                    |                             |                 |
      |   ALL captures go through api.capture / capture_many (ADR-0002)   |
      v                    v                             v                 v
+-----------------------------------------------------------------------------+
|                     ORCHESTRATION FACADE (api.py)                           |
|  Validation · DomainLock · Pre-snapshot · Version filter · Screen · Publish |
+---------+--------------------------+---------------------------+------------+
          |                          |                           |
          v                          v                           v
+-------------------+   +-------------------------+   +-----------------------+
| CRAWL / EXTRACT   |   | OUTPUT & RETRIEVAL      |   | PERSISTENCE & CONFIG  |
| engine.py         |   | output_contract.py      |   | storage/manager.py    |
| providers/*.py    |   | splitter.py             |   | storage/locks.py      |
| utils/discovery.py|   | search/index.py (FTS5)  |   | storage/versioning.py |
| utils/renderer.py |   | search/graph.py (LRU)   |   | revalidate.py (flag)  |
| utils/retry.py    |   | utils/export.py         |   | utils/config.py       |
| security.py (flag)|   |                         |   | installers.py         |
+---------+---------+   +------------+------------+   +-----------+-----------+
          |                          |                            |
          +--------------------------+----------------------------+
                                     |
                                     v
+-----------------------------------------------------------------------------+
|                     PURE ZERO-CYCLE LEAF PRIMITIVES                         |
|  identity.py       — canonical_domain, normalize_url, content_probe_url,    |
|                      strip_www_prefix, is_md_url, same_domain               |
|  io_utils.py       — atomic_write_text, parse_frontmatter, frontmatter_val  |
|  paths.py          — library_root, global_config_path, project_config_path  |
|  storage/path_names.py — domain_to_path_name                                |
|  brand_tokens.py   — generated tokens (brand/tokens.json)                   |
+-----------------------------------------------------------------------------+