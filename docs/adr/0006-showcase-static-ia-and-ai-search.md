# 0006 — Showcase static information architecture and AI search visibility

- Status: Accepted
- Date: 2026-12-17

## Context

The public showcase (`docs/`) exports statically (`output: 'export'`, `trailingSlash: true`) to GitHub Pages under `basePath: '/DocHarvest'`.

Keeping the entire site on one landing page caused several structural issues:

- Dense reference material (all 12 MCP tools, 8 platform readers, 5-part output contract, and cloud API comparison) competed on one `/` URL, limiting topical focus for search engines and AI retrievers.
- Interactive tab components (`WorkflowPaths`, `Connectivity`) unmounted inactive tab panels, hiding alternative workflow commands and non-MCP integration snippets from non-JS crawlers and static HTML indexers.
- Relative metadata URLs risked double-prefixing `/DocHarvest/DocHarvest/` under `basePath`, extensionless `opengraph-image.tsx` routes serve as `application/octet-stream` on GitHub Pages, and hardcoded stat literals previously drifted from the repository test suite and measured captures.

## Decision

Structure `docs/` as a multi-page static export optimized for both human inspection and non-JS AI retrieval:

- **Dedicated static subpages:** Add `/mcp/`, `/platforms/`, `/outputs/`, and `/compare/` (`docs/app/*/page.tsx`) alongside `/`, linked via `<GuidesBand />` (`08 — Reference guides`), `<SubpageShell />`, `<Header />`, and `<SiteFooter />` using `NEXT_PUBLIC_BASE_PATH` for internal links and absolute `SITE_ORIGIN` URLs from `docs/lib/site.ts` for canonical tags and sitemaps.
- **Static DOM visibility:** `WorkflowPaths` and `Connectivity` render every tab panel into static HTML using `hidden={!selected}` so crawlers index all workflows and all three integration paths without running JavaScript.
- **Structured data and machine manifests:** `docs/app/layout.tsx` emits `SoftwareApplication`, `WebSite`, `TechArticle`, and `FAQPage` JSON-LD plus `<link rel="alternate" type="text/plain">` to `llms.txt`; each subpage emits `BreadcrumbList` JSON-LD and unique `Metadata`; `docs/public/llms.txt` and `docs/public/llms-full.txt` provide compact and full-reference agent manifests; `docs/app/sitemap.ts` lists all 5 routes with `lastModified = new Date(STATS.statsUpdated)`.
- **Static assets and single-source stats:** Social preview metadata uses the generated static PNG `assets/og-sheet.png` (from `brand/tokens.json` via `scripts/build-brand-kit.mjs`). All metrics and test counts live in `docs/lib/stats.ts` (`docs/scripts/sync-stats.mjs`), `docs/data/benchmark.ts`, and `docs/data/capture-evidence.ts`, guarded by `tests/test_stats_drift.py`.

## Consequences

- `docs/out/` exports `/`, `/mcp/`, `/platforms/`, `/outputs/`, `/compare/`, `sitemap.xml`, `robots.txt`, `llms.txt`, and `llms-full.txt` with zero client-side data fetching.
- Non-JS crawlers and AI answer engines can read every workflow, integration snippet, tool parameter, platform rule, and output artifact directly from static HTML or `llms-full.txt`.
- Adding or renaming a showcase route requires updating `docs/app/sitemap.ts`, `SubpageShell.tsx`, `GuidesBand.tsx`, `SiteFooter.tsx`, and `docs/public/llms.txt`.
- `npm run build` in `docs/` (`next build`) must pass alongside `typecheck`, `lint`, and `test:run` because static export issues (such as `basePath` links or metadata generation) only surface at build time.
