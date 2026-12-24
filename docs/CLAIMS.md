# Claims ledger — DocHarvest

Every factual claim the showcase or README makes must appear here with the command, file
or test that verified it. Benchmark measurements were recorded 2026-11-13 at tag v11.5.1
(commit `9ab8d45`) and identity, contract, and discrepancy statuses were synchronized for
**v11.8.0** (historical measurements retain their original dates). Where a doc disagreed with the code, the code wins and the resolution is
recorded under **Discrepancies**.

Reproduce with the repo virtualenv (`.venv/Scripts/python.exe`) and
`DOCHARVEST_HOME=D:/gd-new/.work/dh-home` for any command that writes to the library —
`~/.docharvest` is not writable in this sandbox. The demo library only affects where files
land, never the product behaviour.

## 11.9.0 verification

These checks record the reviewed implementation lanes, integrated source regression, and actual qualifying runs. The [final review CI #94](https://github.com/RohannShetty/DocHarvest/actions/runs/51646850575) passed all 13 jobs. Its qualified source was 143995adea98854806adf1d499ea3e4e2b3f618a. The tag-built release executable has its own smoke and staged-byte verification.

| Claim | Evidence and limit |
|---|---|
| Public same-site capture and fallback | Provider lane: 142 focused tests passed. FMHY, Nextra and MkDocs content recovered in bounded response replay. Site access and discovery limits can produce incomplete results. |
| Full first capture and conditional refresh | Controlled HTTP fixture: first capture three pages, next three HTTP 304 responses, full refresh zero 304s, later reuse three 304s. Native Markdown or rendered pages may require fresh fetches. |
| Partial output and removal | An incomplete refresh preserves prior verified active output and records actual result paths and counts. Explicit same-scope 404/410 can confirm removal; incomplete discovery cannot. |
| Public network controls | Same-site and robots checks, guarded redirects and no ambient credentials. DNS and browser checks are defense-in-depth, not a complete network sandbox. Eligible transient requests retry within limits. Manual retry repeats the whole source. |
| Capture workbench and reader | GUI lane: 76 targeted Python tests, 38 frontend tests, typecheck, lint with zero errors, production build. Installed-wheel Windows GUI companion completed the actual capture, cancellation, reload, retry, reader, layout and theme checks in CI #94. |
| Integrated source regression | 1,181 Python tests passed, 6 skipped, 78.15% coverage (70% required). Desktop typecheck and production build passed. Website typecheck, lint, 84 tests and 14-page static build passed. |
| Local wheel | Built and installed 11.9.0 in an isolated environment. Package bytes match the tracked 48 desktop web files. A real two-page loopback HTTP capture produced the report and consolidated Markdown. Windows installed-wheel browser companion passed its GUI journey; Windows onefile CLI also passed version/help and a real two-page synthetic capture in CI #94. Native interactive desktop GUI qualification is not claimed. |
| Cross-platform asset integrity | A Windows-style Git checkout preserves generated brand SVG bytes as LF. The regression verifies that CRLF drift is detected and repaired. Actual Windows and Linux Python matrices passed in CI #94. Browser qualification is recorded separately. |
| Website base path | GitHub Pages export under /DocHarvest: all 389 local HTML references across nine public routes resolve to existing static files or directories. Plain internal links avoid unavailable RSC prefetch requests. Actual hosted Edge smoke passed all 27 page-width checks under /DocHarvest with zero HTTP errors in CI #94. |
| Current product screenshots | Two unchanged PNGs from successful packaged Windows GUI companion acceptance in [CI #93](https://github.com/RohannShetty/DocHarvest/actions/runs/51645296746), manifest records source, fixture and wheel hashes. |

The final integrated source, installed package, browser and media results are separate release gates. Older benchmark values are historical.

## Historical evidence through v11.8.0

The sections below record earlier releases and dated measurements. They do not qualify the current candidate.

## 1. Identity and install

| Claim | Verified by | Result | Date |
|---|---|---|---|
| Version is 11.8.0 | `pyproject.toml:7`, `src/docharvest/__init__.py`, `docs/lib/version.ts`, `frontend/src/lib/version.ts`, `docs/package.json`, `frontend/package.json`, `server.json` | all seven say `11.8.0` (`tests/test_version_drift.py` enforces sync) | 2026-12-22 |
| Installed CLI reports the same version | `docharvest --version` | `DocHarvest 11.8.0 (package: docharvest)` | 2026-12-22 |
| Editable install points at this checkout | `.venv/Scripts/python.exe -c "import docharvest; print(docharvest.__file__)"` | `D:\gd-new\src\docharvest\__init__.py` | 2026-11-13 |
| Historical v11.5.1 release binaries | `gh release view v11.5.1` | `docharvest-windows-latest.exe` 45,621,657 B, `docharvest-ubuntu-latest` 64,385,768 B, `docharvest-macos-latest` 42,582,992 B, `SHA256SUMS.txt` 277 B; published 2026-11-13T17:39:21Z | 2026-11-13 |
| `uvx docharvest` works | not verified | **UNVERIFIED** — the sandbox denies the uv cache and `uv tools` lock (`EPERM`); no claim may be made | 2026-11-13 |

## 2. Documentation providers

Nine registered classes, eight dedicated plus the generic fallback: `GitBookProvider`
(`src/docharvest/providers/gitbook.py:51`), `MintlifyProvider`
(`src/docharvest/providers/mintlify.py:20`), `DocusaurusProvider` (`docusaurus.py:23`),
`NextraProvider` (`nextra.py:31`), `VitePressProvider` (`vitepress.py:31`),
`MkDocsProvider` (`mkdocs.py:32`), `ReadMeProvider` (`readme.py:31`),
`ReadTheDocsProvider` (`readthedocs.py:23`), `GenericProvider` (`generic.py:20`).
All registered with `@ProviderRegistry.register` and resolved by
`ProviderRegistry.detect()` (`src/docharvest/providers/base.py:233`).

Live detection (`detect_provider()` against real sites, 2026-11-13):

| Site | Result |
|---|---|
| https://docs.openalgo.in (root) | gitbook |
| https://docs.openalgo.in/v/v2.0/api-reference | **generic** (deep path not recognised) |
| https://reactnative.dev/docs/getting-started | docusaurus |
| https://nextra.site/docs | nextra |
| https://mintlify.com/docs | mintlify |
| https://vitepress.dev/guide/what-is-vitepress | vitepress |
| https://squidfunk.github.io/mkdocs-material/ | mkdocs |
| https://fastapi.tiangolo.com | mkdocs |
| https://docs.readme.com/reference | readme |
| https://docs.readthedocs.io/en/stable/ | readthedocs |
| https://example.com | generic (fallback works) |
| https://docs.anthropic.com (root and `/en/docs`) | **generic** — Mintlify is not detected on this site |
| https://swr.vercel.app (root and deep link) | **generic** — the site no longer looks like Nextra |
| https://www.mkdocs.org/ | **generic** — the project's own site is not built with MkDocs |

Conclusion: "eight dedicated readers plus a generic fallback" is true at the code and
class level. It is **not** true that every sample URL on the showcase resolves to its named
reader; see Discrepancies.

## 3. CLI surface

`docharvest --help` and every subcommand `--help` were captured to `.work/cli-help.txt`
(157 lines). Fourteen subcommands exist: `capture` (aliases `dl`, `crawl`), `setup`,
`search`, `list` (`ls`), `history`, `diff`, `split`, `config`, `init`, `bench`, `mcp`,
`skill`, `gui`, `tui`, plus `--version`.

`capture` flags: `--file`, `--scope` (repeatable), `--exclude` (repeatable), `--max-pages`,
`--workers` (default 8), `--latest-only`, `--versions`, `--output {both,library,local}`,
`-o/--output-dir`, `--no-snapshot`, `--preset`, `--render`, `--rag`, `--pdf`.

`mcp` has `--profile {minimal,full}` and defaults to full (the 12-tool surface
advertised by `server.json` / `SKILL.md`); `--profile minimal` trims to the core
retrieval tools. `init` takes `--client`,
`--url`, `--dry-run`, `--force`; `setup` has a different, smaller client set. `bench` takes
`--dataset`, `--k`, `--json`.

## 4. MCP server

In-process introspection (`src/docharvest/mcp/server.py`) on 2026-11-13:

- **12 tools** registered: `download_docs` (:266), `search_docs` (:339), `list_domains`
  (:387), `find_docs` (:409), `read_doc` (:441), `get_doc` (:551), `diff_versions` (:595),
  `list_versions` (:635), `export_docs` (:660), `get_changelog` (:747), `query_doc_graph`
  (:776), `get_related_concepts` (final tool).
- **minimal profile = 5 tools** (the first five), **full profile = 12**.
- **2 prompts**: `search_docset` (`:873`), `summarize_library` (`:882`).
- **2 resource templates**, not 2 resources: `docs://{domain}/book` (`:841`) and
  `docs://{domain}/manifest` (`:846`). The registry exposes them as templates; the concrete
  resource list is empty until a domain is expanded.

Live call with a real capture (`ToolManager.call_tool('search_docs', {'query': 'plugin',
'domain': 'docusaurus.io'})`): returned the real hit
`https://docusaurus.io/docs/2.x/advanced/plugins#creating-plugins`, title "Creating plugins",
section heading "Creating plugins". `list_domains` returned `docusaurus.io` (10 pages,
497.7 KB, latest 1.0.0, first scraped 2026-11-13T23:20:10).

Environment note: without `DOCHARVEST_HOME`, `SearchIndex.__init__` raises
`sqlite3.OperationalError: unable to open database file` at
`src/docharvest/search/index.py:107` (WAL pragma) because `~/.docharvest` is unwritable here.

## 5. Output contract

Real capture of `https://docusaurus.io/docs` (20 pages, `.work/capture-demo`):

| Artifact | Measured |
|---|---|
| `llms.txt` | 5,327 B |
| `llms-full.txt` | 120,753 B |
| `book.md` (TOC + `# Introduction` + source/capture stamp) | 119,107 B |
| `pages/` tree | per-page markdown, e.g. `pages/docs/2.x/advanced/plugins.md` 5,320 B |
| `<domain>_handbook.pdf` | 139,536 B, 82 pages |
| `docs.md` in the library copy | present (`~/.docharvest/docs/<domain>/docs.md`) |
| RAG JSONL | `docusaurus.io_rag.jsonl` 86,870 B **only** with `--output both` (`--rag`); `--output local` warns `No page data ... no JSONL written` |

Every page's YAML frontmatter has exactly five fields: `source_url`, `title`, `crawl_date`,
`content_hash` (SHA-256), `site_version`.

## 6. GUI

`DOCHARVEST_HOME=... docharvest gui --browser --port 8799` serves HTTP 200 from
127.0.0.1:8799; the shell is `<html lang="dark" class="dark">`, title `DocHarvest
v11.5.1`, with a pre-paint theme script (persisted light theme honoured, dark default).
Eight view modules exist in `frontend/src/views/`: CaptureStudio, Library, Search, Diff,
Export, Diagnostics, Settings, InAppDocs.

**No GUI screenshot was captured.** Playwright is not installed, headless Edge aborts with
`FATAL mojo platform_channel.cc:187 Access is denied`, and the desktop window cannot be
driven from inside this sandbox. The desktop (pywebview) window itself is therefore
unverified in this environment; only the browser mode was confirmed.

## 7. Agent skill and client support

- `docharvest skill list` reports exactly **1 bundled skill**: `docharvest` ->
  `src/docharvest/skills/docharvest/SKILL.md`.
- `src/docharvest/installers.py` exposes **41 selectable init route IDs** via `client_names()`: 30 existing routes and 11 additions. Automatic writers, client commands, and manual routes are separate modes; this is not a live verification count.
- The README skill matrix documents **17 skill directories** across 17 named environments. The canonical catalog contains 108 client/surface records and one shared skill-path entry; discovery is not live verification.
- The README and showcase (`docs/data/showcaseData.ts:DOC_HARVEST_CLIENTS`) document **14 client configs** (`STATS.harnesses = 14`).
- `init --client` and `setup --client` accept different sets; `init` covers 41 route IDs, and `setup` accepts a short list (claude-code, claude-desktop, cursor, vscode, windsurf,
  auto).

## 8. Performance and token measurement (2026-11-13)

**Capture.** Full local capture of `https://docs.openalgo.in`: **470 pages in 76,427 ms**
(about 6.2 pages/s), provider gitbook, output `.work/bench-openalgo` (4.6 MB `book.md`,
76,281 B `llms.txt`). Earlier higher-throughput / larger-page-count reference claims could
not be reproduced on this machine and are withdrawn.

**Retrieval fixture.** `python benchmarks/run.py --dataset fixtures --k 5` ->
`hit@5 1.0`, `MRR 1.0`, `answer_containment@5 1.0`, corpus hash
`f6ea24a7b9ea2ec2322515eedd154b21bb18f481be9c7515adb65cc5a9778130`, generated
2026-11-13T17:48:36Z, Python 3.11.16, Windows 10.0.26200. This is an offline fixture, not
a speed test.

**Token reduction — prior token-reduction multiple does not reproduce.** Three measurements on the
OpenAlgo capture:

| Method | Sample | Result |
|---|---|---|
| Raw HTML bytes / 4 vs markdown tokens | 10 pages | 99.6% (1,512,804 vs 6,495 tokens) — inflated by inline scripts |
| Visible text (scripts/styles removed) vs markdown | 10 pages | 39.6% (10,747 vs 6,495) — high variance |
| Visible text vs markdown, evenly spaced | 60 pages | **-1.6%** (178,880 vs 181,784) — no reduction |

Conclusion: markdown removes markup and chrome but is approximately the same token size as
the page's readable text. The unverified token-reduction multiple was removed from the README and
SEO guide; `docs/lib/stats.ts` now publishes `reductionPct: 0` and the measured capture
numbers. No token-reduction multiple should be quoted until a defensible method exists.

## 9. Test suite

Published test counts in `docs/lib/stats.ts` and the README badge are generated by
`node docs/scripts/sync-stats.mjs --run` (at `2026-12-01`: `1045` collected, `1044` passing,
`0` failing, `1` skipped).

Baseline recorded at v11.5.1 (2026-11-13): `1001` collected, `1001` passed, `0` failed,
`0` skipped (`157.653 s` initial; `175.22 s` after branch edits).

Note: `tests/` asserts the default `~/.docharvest` home path in one test, so full-suite
runs should not rely on an altered `DOCHARVEST_HOME` unless the environment prevents
writing to `~/.docharvest`.

## 10. Licence, dependencies, network and telemetry

- Licence MIT (`pyproject.toml:10`); Python `>=3.10` (`:30`), classifiers 3.10-3.13.
- Base dependencies (`pyproject.toml`): requests>=2.28.0, beautifulsoup4>=4.11.0,
  markdownify>=0.11.0, lxml>=4.9.0, mcp>=1.2.0, textual>=0.60, pyperclip>=1.8.0,
  pywebview>=6.2.1, fpdf2>=2.8.8. Extras: `render`/`js` -> playwright>=1.40.0; `dev` ->
  pytest and plugins; `mcp` is a no-op kept for compatibility.
- No telemetry: grep over `src/` for telemetry/analytics/posthog/sentry/mixpanel/amplitude
  returns nothing; no update check or PyPI call. Hardcoded URLs are fixtures
  (`fixture.test`, `docs.example.com`, `example.com`, `api.other.dev`), the sitemap
  namespace, and localhost GUI ports.
- The GUI and MCP entry points expose local interfaces, and capture writes into the local library. Capture fetches remote source content; optional browser rendering can also load third-party resources. No DocHarvest cloud account or service is required.

## 11. Discrepancies (code wins)

1. **README metrics & token claim — RESOLVED:** Replaced old throughput and token-reduction
   claims with `470 pages / 76.4 s / 5 files per capture`, explicitly withdrawing any
   token-reduction multiple. Enforced by `tests/test_readme_contract.py`.
2. **README client count & resource templates — RESOLVED / CLARIFIED:** The MCP sentence now
   says `2 resource templates and 2 prompts`. The README has **14** client config examples, separate from the **41** selectable init route IDs exported by `src/docharvest/installers.py:client_names()`.
3. **`docs/SEO_GUIDE.md` §3 metrics — RESOLVED:** Carries the measured `470 pages in 76.4s`
   capture, `reductionPct: 0` / no token-reduction claim, and unverified raw-page noise wording.
4. **`docs/SEO_GUIDE.md` §3 client counts & §7 stale metric strip — RESOLVED (WP-D1):**
   In the v2.1 SEO audit, §3 distinguished `14` documented client configs, the then-current `30` installer IDs, and `17` skill directories; §7 replaces the obsolete simulated-terminal / withdrawn
   metric strip copy with the live Hero index specimen, `hidden={!selected}` crawler-visible
   tab panels, walkthrough screenshots, and static subpages.
5. **Showcase `"2 resources"` copy — RESOLVED (WP-C1):** `Proof.tsx`, `Connectivity.tsx`,
   `showcaseData.ts`, `GuidesBand.tsx`, `docs/app/mcp/page.tsx`, and `docs/public/llms.txt`
   all now say `2 resource templates` (verified by `docs/components/__tests__/agent-showcase.test.tsx`).
6. **Showcase `SupportedPlatforms` sample URLs & approaches — RESOLVED (WP-C1):**
   `docs/data/showcaseData.ts:DOC_FRAMEWORKS` updated so sample URLs (`docs.openalgo.in`,
   `mintlify.com/docs`, `nextra.site/docs`, `squidfunk.github.io/mkdocs-material/`, etc.)
   and all 8 `approach` strings accurately reflect `src/docharvest/providers/*.py`
   (verified by `docs/components/__tests__/agent-showcase.test.tsx`).
7. **Historical showcase visibility (WP-C1/C2; not current visual evidence):**
   `Hero.tsx` passes all 251 `indexData.rows` (no `.slice(0, 14)`); `WorkflowPaths.tsx` and
   `Connectivity.tsx` keep all tab panels in static HTML (`hidden={!selected}`);
   older screenshots were used at that historical point. Current product media is governed by
   `docs/MEDIA_MANIFEST.md` and the screenshot integrity test; unavailable means no current
   product screenshots. Static subpages `/mcp/`, `/platforms/`, `/outputs/`, `/compare/`
   and `llms-full.txt` are published and included in `docs/app/sitemap.ts`.
8. **`docs/data/benchmark.ts` date (`2026-10-27`) — OPEN (non-blocking):** Predates the
   2026-11-13 OpenAlgo capture measurement, though the underlying fixture (`fixture-v1`,
   `hit@5 1.0`, `MRR 1.0`) remains reproducible via `uv run python benchmarks/run.py --dataset fixtures --k 5`.
9. **`sync-stats.mjs` `--input` / `--run` — RESOLVED (WP-C1):** Fixed `'FAILED' in line`
   to `line.includes('FAILED')` in `docs/scripts/sync-stats.mjs`.
10. **Archival internal planning docs — UNPUBLISHED:** `docs/MARKETING_PLAN.md`,
    `docs/RESEARCH_MULTI_AGENT.md`, `docs/CONSULTANT_REVIEW.md`, and
    `docs/FEATURE_AUDIT_ROADMAP.md` are internal historical planning/review documents that
    predate the 2026-11-13 audit; they are not published on the showcase site (`docs/out/`) or `README.md`.

### Harness catalog coverage

`docs/data/harnesses.json` lists 108 client records and one shared-path Universal
entry (not a client). The 19 CC Switch and 85 Skillshare discovery entries overlap. The 41 selectable init route IDs are a separate count, not the number of live-tested clients. The package contains one bundled skill.
`docharvest init --catalog` prints the packaged registry JSON to stdout without
reading or changing client configuration.
Route modes distinguish discovery, documented setup, conventional writers, and
deep links. The catalog makes no live DocHarvest verification claim.
`python scripts/sync-harnesses.py --check` verifies generated catalog consistency.

## 12. Still unverified — do not publish

- `uvx docharvest` and the standalone executables on a clean machine.
- Desktop (pywebview) window, its native chrome, and live pywebview screenshots.
- Any token-reduction percentage; prior token-reduction figures are withdrawn.
- Any precise percentage range for raw-page noise bytes (direction holds, exact range unmeasured).
- Behaviour behind logins/CAPTCHAs and JS-rendered sites (`--render` needs Playwright,
  which is not installed in this environment).

**Historical sandbox limits for the v11.5.1 audit (not product limits).** Files under `docs/` can be
edited through the audited file tools but not by `node`/shell writes, and `docs/media/`
cannot be created here. Consequently: `sync-stats.mjs --run` cannot rewrite
`docs/lib/stats.ts` (values were applied by hand from the measurements above), `next
build` and `vitest` cannot run (vitest worker spawn is denied — `EPERM`, errno -4048),
and no fresh screenshot or screen recording could be produced. Python `pytest` and
`tsc --noEmit` both run. These are environment constraints; the site and package are
unaffected on a normal machine.
