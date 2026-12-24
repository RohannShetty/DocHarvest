# DocHarvest — Repository SEO & Discoverability Guide

**Version:** 2.1.0
**Target Repository:** `RohannShetty/DocHarvest` (Brand: **DocHarvest**)
**Last Updated:** 2026-12-17

> **v2.1 changelog:** Documented the four dedicated static subpages (`/mcp/`, `/platforms/`, `/outputs/`, `/compare/`), `BreadcrumbList` + `TechArticle` + `WebSite` + `SoftwareApplication` JSON-LD, and `llms-full.txt` alongside `llms.txt` (§5). Recorded the May 2026 Google FAQ rich-results deprecation (keeping `FAQPage` JSON-LD for AI answer engines while moving primary SERP focus to static subpages and `SoftwareApplication`/`TechArticle` schema). Updated §3 client/skill counts (`14` documented client configs, `30` specs in `installers._CLIENTS`, `17` skill directories), §4.4 badge palette, and §7 to reflect the live index specimen, crawler-visible `hidden={!selected}` tab panels, and committed walkthrough screenshots.

> Historical screenshot references are not current product evidence. Use the media manifest.

> **v2.0 changelog:** Resolved the "scraper keywords vs compiler positioning" tension with a two-layer keyword strategy (§2). Added the implemented on-site technical SEO layer — sitemap, robots, canonical URL, JSON-LD, OG image, `llms.txt` (§5). Added the canonical metrics table (§3). Recorded the startupbar.co widget decision (§7.4).

---

## 1. Executive Summary

This guide is the canonical SEO configuration for DocHarvest (*Turn Any Documentation Site into LLM-Ready Markdown, Vector Context & Offline Books*). It covers repository discoverability (GitHub metadata, topics, social preview), on-site technical SEO (the Next.js showcase at `docs/`), structured data for rich results, and the engagement mechanics that convert search traffic into installs.

Goals, in priority order: (1) more qualified traffic from high-intent documentation-capture queries, (2) longer on-site dwell via FAQ rich results and in-page flow, (3) zero claim drift between search snippets and on-page copy.

---

## 2. Keyword & Positioning Decision (the "scraper" resolution)

**The tension:** the brand rule says DocHarvest is a *documentation compiler, not a scraper* — but the highest-volume search queries in this space literally contain "scraper" (`documentation scraper`, `mintlify scraper`, `gitbook scraper`).

**The decision (v2.0): two-layer keyword strategy.**

| Layer | Where it appears | Language |
|---|---|---|
| **Discovery layer** | `<meta keywords>`, GitHub topics, ad/search queries, directory tags | Scraper-adjacent terms ARE used — that's where the traffic is. Metadata is invisible on the page, so it cannot contradict on-page positioning. |
| **Positioning layer** | Headlines, body copy, OG text, README, listings | DocHarvest is always a *compiler / harvester*; "scraper" only ever describes alternatives ("cloud scraping APIs charge per page…"). |

**Rule for all future copy:** you may *capture* a scraper query; you may never *self-describe* as a scraper. A HN commenter quoting `meta keywords` at the honest-scope section is expected and harmless — the keywords tag is not rendered content. If this ever feels uncomfortable, the fallback is dropping only `documentation-scraper` from GitHub topics (the highest-cost keyword to lose) and keeping the rest.

### Long-tail queries to win (mapped to on-page sections)

| Query pattern | Landing element |
|---|---|
| "alternative to firecrawl/jina for docs" | FAQ Q2 + `/compare/` subpage |
| "turn docs into llms.txt" | Outputs section + `/outputs/` subpage + `llms.txt` / `llms-full.txt` |
| "cursor mcp documentation server" | Integrations section + `/mcp/` subpage + 14 documented client configs (`30` specs via `docharvest init`) |
| "scrape docs for RAG / chromadb" | `/outputs/` subpage + `RAG_ROW` evidence + `fixture-v1` benchmark |
| "download documentation offline pdf" | `/outputs/` subpage + Desktop GUI walkthrough |
| "watch vendor docs for changes" | Snapshot diffing in `/outputs/` and `/mcp/` (`diff_versions`, `get_changelog`) |

---

## 3. Canonical Metrics (single source for any SEO copy)

**Never write a number in a snippet, topic, listing, or ad that isn't in this table.** Sources: `docs/lib/stats.ts` (site), README (repo), `src/docharvest/api.py` (contract).

| Metric | Canonical value | Source of truth |
|---|---|---|
| Reference capture | **470 pages in 76.4s** (full OpenAlgo capture) | Measured 2026-11-13, `docs/CLAIMS.md` |
| Token reduction | **not claimed** — no reduction vs visible text; 99.6% fewer bytes vs raw HTML markup | Measured 2026-11-13, `docs/CLAIMS.md` |
| Throughput | **~6.2 pages/sec** (470 / 76.4) | Derived from the measured capture |
| Raw-page noise share | **most of a raw page's bytes** (no single number claimed) | Unverified |
| MCP tools | **12** (+2 resource templates, 2 prompts; `full` default, `5` in `minimal`) | `mcp/server.py`, `tool_profiles.py` |
| Documented AI clients | **14** documented configs in README & showcase (`30` specs in `installers._CLIENTS`; `17` skill dirs in README skill matrix) | `README.md`, `installers.py`, `docs/data/showcaseData.ts` |
| Doc platforms | **8 dedicated + generic** | `providers/` |
| Test suite | **generated** — `testsPassing` / `testsCollected` in `docs/lib/stats.ts` | `node docs/scripts/sync-stats.mjs --run` (do not hand-edit) |
| Version | **v11.9.0** | `pyproject.toml` |
| License / price | **MIT / $0** | LICENSE |

---

## 4. GitHub Repository Metadata

### 4.1 Repository Description (154 / 350 chars)

```text
Capture public documentation and articles into local Markdown, llms.txt, JSONL and optional PDF. Search, refresh and inspect source provenance from the CLI, GUI or MCP.
```

### 4.2 GitHub Topic Tags (20 curated — GitHub max is 20)

```text
rag
llms-txt
documentation-scraper
documentation-compiler
mcp-server
ai-agents
offline-docs
pdf-generator
gitbook
mintlify
docusaurus
vitepress
readme-io
nextra
local-ai
vector-database
sqlite-fts5
fpdf2
cli
desktop-app
```

(New in v2.0: `documentation-compiler` and `ai-agents` — the compiler term claims the positioning query, `ai-agents` rides the fastest-growing adjacent topic graph. This replaces the guide's previous 18-tag set.)

### 4.3 Apply via GitHub CLI

```bash
gh repo edit RohannShetty/DocHarvest \
  --description "Capture public documentation and articles into local Markdown, llms.txt, JSONL and optional PDF. Search, refresh and inspect source provenance from the CLI, GUI or MCP." \
  --homepage "https://rohannshetty.github.io/DocHarvest/" \
  --add-topic documentation-compiler \
  --add-topic ai-agents \
  --enable-issues=true \
  --enable-wiki=false \
  --enable-discussions=true
```

(Existing 18 topics stay; the two above are additive.)

### 4.4 Header Badge Palette (README — current set)

| Badge | Message | Color |
|---|---|---|
| Version | `11.9.0` | `#22694e` Spruce |
| License | `MIT` | `#566b63` Moss |
| Python | `3.10+` | `#566b63` Moss |
| Tests | generated by `docs/scripts/sync-stats.mjs` | `#22694e` Spruce |

All four top badges use `style=flat-square&labelColor=142722`, checked by `tests/test_readme_contract.py`. The generated test badge uses the brand token palette. Keep the top row focused on install and test evidence.

---

## 5. On-Site Technical SEO (updated v2.1)

All of the following ship with the Next.js static export (`cd docs && npm run build` → `out/`):

| Artifact | Implementation | What it earns |
|---|---|---|
| **Static subpages** | `/`, `/mcp/`, `/platforms/`, `/outputs/`, `/compare/` (`docs/app/*/page.tsx`) linked via `<GuidesBand />`, `<SubpageShell />`, and `<SiteFooter />` | Dedicated topical landing pages with unique `Metadata`, `canonical`, `openGraph`, and `twitter` tags |
| **sitemap.xml** | `docs/app/sitemap.ts` → emits all 5 routes with `lastModified = new Date(STATS.statsUpdated)` | Full-site crawl eligibility; auto-submitted via `robots.txt` |
| **robots.txt** | `docs/app/robots.ts` → points at `sitemap.xml` | Crawler directive + sitemap discovery |
| **Canonical URLs** | `SITE_ORIGIN` + `CANONICAL_URL` in `docs/lib/site.ts`; absolute `alternates.canonical` per route | Consolidates ranking to `https://rohannshetty.github.io/DocHarvest/...` without `basePath` double-prefixing |
| **SoftwareApplication + WebSite + TechArticle JSON-LD** | Injected in `layout.tsx` `<head>` (`codeRepository`, `programmingLanguage`, `image`, `sameAs`, `releaseNotes`, `datePublished`, `dateModified`, `publisher`) | Rich entity metadata: price ($0), MIT license, Python/TypeScript, version, author, and architecture explanation |
| **BreadcrumbList JSON-LD** | Injected on `/mcp/`, `/platforms/`, `/outputs/`, and `/compare/` | Explicit hierarchy linking every guide back to `https://rohannshetty.github.io/DocHarvest/` |
| **FAQPage JSON-LD** | Generated from `data/showcaseData.ts:FAQ_ITEMS` (80–130 word self-contained answers visible in `Faq.tsx`) | Retained for AI answer engines and semantic parsers after Google's May 2026 FAQ rich-results deprecation removed general SERP FAQ expansion |
| **Crawler-visible tab panels** | `WorkflowPaths.tsx` and `Connectivity.tsx` keep all `[role="tabpanel"]` elements in static HTML via `hidden={!selected}` | Non-JS search and AI crawlers index every workflow command and integration snippet |
| **OG/Twitter image** | `public/assets/og-sheet.png` (1280×640 static PNG from `brand/tokens.json`) wired via `docs/lib/site.ts:OG_IMAGE` | Link shares render with proper `image/png` MIME type on GitHub Pages |
| **`llms.txt` & `llms-full.txt`** | `public/llms.txt` (compact manifest) + `public/llms-full.txt` (single-file complete reference), advertised via `<link rel="alternate" type="text/plain">` | AI-agent discovery and single-request ingestion |

> **May 2026 FAQ rich-results deprecation note:** Following Google's May 2026 deprecation of general `FAQPage` rich results in standard web SERPs, DocHarvest no longer relies on FAQ accordions for Google SERP real estate. `FAQPage` JSON-LD stays synchronized with visible `FAQ_ITEMS` in `Faq.tsx` for AI answer surfaces, while Google organic discovery centers on `/mcp/`, `/platforms/`, `/outputs/`, `/compare/`, `SoftwareApplication`, `TechArticle`, and `BreadcrumbList`.

**Title & meta (v2.1):**
- Root title: `DocHarvest — Documentation Compiler for LLMs, RAG & MCP` (55 chars — fits Google's ~60px truncation; "compiler" is the positioning keyword, "MCP" is the rising query)
- Description: loss-framed, verb-first, front-loaded (see `app/layout.tsx`)
- `og:title` and `twitter:title` match each route's title

**Social preview (`assets/og-sheet.png` & `assets/social-preview.svg`).** `assets/social-preview.svg` and `docs/public/assets/og-sheet.png` are generated from `brand/tokens.json` by `node scripts/build-brand-kit.mjs`. After changing `brand/tokens.json`, regenerate with `node scripts/build-brand-kit.mjs` and verify with `node scripts/build-brand-kit.mjs --check`. Uploading the social card in GitHub **Settings → General → Social preview** remains an owner-only manual step.

---

## 6. OpenGraph Social Preview Asset Specification

Generated from the brand tokens — the spec below is what the generator draws,
not a hand-drawn target. Change `brand/tokens.json` and regenerate.

| Property | Value |
|---|---|
| Canvas | 1280 × 640 px (2:1) |
| Background | `--bond` `#09090B` + dot-grid texture in `--rule` `#27272A`, r=1.4, 40px step |
| Border | `1px` `--rule` `#27272A`, square corners (the brand has zero radii) |
| Accent | `--match` amber `#F59E0B` — the word "context" in the headline, the prompt glyph, the `✓` results |
| Typography | Archivo (headline, 46/700) + Geist Mono (every command, path and count) |
| Source | `assets/social-preview.svg` and `docs/public/assets/social-preview.svg` (logo lockup, headline "Compile any docs portal into context your agent can verify.", terminal running a real capture command) |

---

## 7. Engagement / Time-on-Site Playbook

Traffic without dwell is wasted — these are the mechanics that keep the audience the keywords bring in.

### 7.1 In-page flow (implemented)
- **Hero + live index specimen in one viewport:** loss-framed headline, `docharvest capture` copy-bar, install modal trigger, and interactive `<IndexSheet mode="specimen">` filtering all 251 captured rows from `docs/lib/indexData.ts`.
- **Crawler-visible workflows and integrations:** `WorkflowPaths` (4 tabs) and `Connectivity` (3 integration tabs + 14 documented clients) keep all `[role="tabpanel"]` elements in static HTML via `hidden={!selected}`; walkthrough media follows [the screenshot evidence policy](MEDIA_MANIFEST.md). If the current manifest is unavailable, show verified command/output evidence without product photography.
- **Reference guides, proof, and FAQ:** `<GuidesBand />` (`08 — Reference guides`) links to `/mcp/`, `/platforms/`, `/outputs/`, `/compare/`, `llms.txt`, and `llms-full.txt`; `Proof` surfaces the reproducible `fixture-v1` retrieval check and generated `STATS` suite count; five self-contained 80–130 word `FAQ_ITEMS` address scope, privacy, and local-vs-cloud comparisons.

### 7.2 Completed dwell upgrades (implemented in v2.1)
1. **Anchor-linked section nav in the header** (`Product`, `How it works`, `Outputs`, `Integrations`, `Workflows`, `Guides`, `Docs`) working across both `/` and subpages under `basePath`.
2. **Capture command in the Hero** (`docharvest capture https://docs.example.com`) with one-click copy and install modal.
3. **Real capture artifacts on the site** (`docs/data/capture-evidence.ts`, `/outputs/`, `llms.txt`, and `llms-full.txt`).

### 7.3 Performance posture
Static export, zero client-side data fetching, fonts self-hosted via `next/font`. Core Web Vitals headroom is large; keep it that way — any new third-party script needs the §7.4 justification bar.

### 7.4 Third-party widget decision (recorded 2026-09-23)
**`startupbar.co` widget: REMOVE.** The loader creates a third-party iframe and sends page path, referrer, and a session identifier to `startupbar.co`. It also reserves viewport space and uses a maximum z-index. Removing it keeps the showcase aligned with the product's local-first, no-telemetry positioning and avoids an avoidable layout/performance dependency.

---

## 8. Verification & Invalidation Criteria

1. **Canonical metrics rule:** every number in any SEO surface must exist in §3 and `docs/lib/stats.ts`. Confirm zero withdrawn token-reduction multiples or superseded capture numbers appear in `docs/`, `README.md`, or `marketing/` (`tests/test_stats_drift.py` and `tests/test_readme_contract.py` enforce the published surfaces).
2. **Positioning rule:** `grep -rn "we scrape\|our scraper" docs/ README.md` — expect zero hits (scraper terms only in metadata/topics/alternative descriptions).
3. **Description length:** `python -c "assert len('<description>') <= 350"`.
4. **Topic tags:** ≤ 20, lowercase, hyphenated.
5. **Structured data:** validate `out/index.html` and subpage JSON-LD after each build; `FAQPage` entries must match visible `FAQ_ITEMS` text in `Faq.tsx` for AI answer engines (note Google's May 2026 FAQ rich-results deprecation for general SERPs).
6. **Showcase build & tests:** run `cd docs && npm run typecheck && npm run lint && npm run test:run && npm run build`.
7. **Static routes, sitemap & manifests:** after `npm run build`, confirm `out/index.html`, `out/mcp/index.html`, `out/platforms/index.html`, `out/outputs/index.html`, `out/compare/index.html`, `out/sitemap.xml` (containing all 5 routes), `out/robots.txt`, `out/llms.txt`, and `out/llms-full.txt` exist.
8. **OG image:** confirm `out/assets/og-sheet.png` exists and `layout.tsx` / subpage references resolve against `https://rohannshetty.github.io/DocHarvest/`.
