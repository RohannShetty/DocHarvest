import type { Metadata } from 'next';
import React from 'react';
import { GuideWorkspace } from '@/components/GuideWorkspace';
import styles from '@/components/GuideWorkspace.module.css';
import { RETRIEVAL_BENCHMARK } from '@/data/benchmark';
import { MCP_PROMPTS, MCP_RESOURCES, MCP_TOOLS } from '@/data/mcpTools';
import { LLMS_URL, OG_IMAGE, SITE_ORIGIN } from '@/lib/site';
import { PRODUCT_FACTS, STATS } from '@/lib/stats';

const PAGE_URL = `${SITE_ORIGIN}compare/`;

export const metadata: Metadata = {
  title: 'DocHarvest vs Cloud Reader APIs — Local Compiler Comparison',
  description:
    'Factual comparison between DocHarvest (MIT, local-first documentation compiler), cloud scraping/reader APIs, and generic crawlers across cost, privacy, provenance, and agent integration.',
  alternates: {
    canonical: PAGE_URL,
    types: { 'text/plain': LLMS_URL },
  },
  openGraph: {
    locale: 'en_US',
    title: 'DocHarvest vs Cloud Reader APIs — Local Compiler Comparison',
    description:
      'Compare local-first compilation against per-page cloud reader APIs and raw web crawlers — verified metrics and honest scope boundaries.',
    url: PAGE_URL,
    siteName: 'DocHarvest',
    type: 'article',
    images: [OG_IMAGE],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'DocHarvest vs Cloud Reader APIs — Local Compiler Comparison',
    description:
      'Zero accounts, zero API keys, SHA-256 provenance, SQLite FTS5 search, and 12 FastMCP stdio tools.',
    creator: '@rohan__shetty',
    images: [OG_IMAGE.url],
  },
};

const BREADCRUMB_LD = {
  '@context': 'https://schema.org',
  '@type': 'BreadcrumbList',
  itemListElement: [
    {
      '@type': 'ListItem',
      position: 1,
      name: 'DocHarvest',
      item: SITE_ORIGIN,
    },
    {
      '@type': 'ListItem',
      position: 2,
      name: 'Compare',
      item: PAGE_URL,
    },
  ],
};

const COMPARISON_ROWS = [
  {
    axis: 'Execution & data residency',
    docharvest: `Captured files stored locally under ${PRODUCT_FACTS.libraryRoot} or ./<domain>-docs/; zero telemetry.`,
    cloud: 'Requests routed through third-party servers; cached/logged remotely.',
    crawler: 'Local files only, usually raw HTML without unified structure.',
  },
  {
    axis: 'Pricing & rate quotas',
    docharvest: 'MIT-licensed, $0, no account, no API key, no per-page credit meter.',
    cloud: 'Per-page or per-token billing tiers and API concurrency limits.',
    crawler: 'Free, but requires custom boilerplate stripping and indexing glue.',
  },
  {
    axis: 'Platform awareness',
    docharvest: `${PRODUCT_FACTS.dedicatedProviders} dedicated doc readers + <url>.md probing + generic fallback.`,
    cloud: 'Generic readability extraction across arbitrary web pages.',
    crawler: 'Manual CSS selectors per site or raw HTML dumps.',
  },
  {
    axis: 'Provenance & diffing',
    docharvest: '5-field frontmatter with SHA-256 content_hash + semver snapshots & diff.',
    cloud: 'Stateless responses; diffing and caching built separately.',
    crawler: 'None unless implemented by hand.',
  },
  {
    axis: 'Agent & RAG interface',
    docharvest: `${MCP_TOOLS.length} FastMCP tools, ${MCP_RESOURCES.length} resource templates, ${MCP_PROMPTS.length} prompts, llms.txt, llms-full.txt, SQLite FTS5, optional RAG JSONL and PDF.`,
    cloud: 'HTTP JSON/Markdown responses; separate ingestion needed for local search.',
    crawler: 'Raw files only.',
  },
  {
    axis: 'Auth / anti-bot gates',
    docharvest: 'Public content only — never bypasses logins, paywalls, or CAPTCHAs.',
    cloud: 'Often marketed as anti-bot proxy infrastructure.',
    crawler: 'Varies by configuration.',
  },
] as const;

export default function ComparePage() {
  return (
    <GuideWorkspace currentPath="/compare/" breadcrumbLabel="Compare">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(BREADCRUMB_LD) }}
      />

      <section id="compare-overview" className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Decision guide · Architecture</p>
          <h1 className="sheet-display mt-4 max-w-[18ch] text-ink">
            Decide where to process your docs.
          </h1>
          <p className="mt-4 max-w-[55ch] text-xl font-semibold text-ink">Start with the work you need done, then compare options side by side.</p>
          <p className="sheet-body mt-5 max-w-[64ch] text-lg">
            Cloud reader APIs can handle broader web extraction; pricing and limits vary by vendor.
            DocHarvest solves one narrower job locally: turning supported public documentation and web content
            into versioned, searchable Markdown corpora your coding agents can read over stdio.
          </p>

          <div className={styles.quick}>
            <div><strong><a href="#tradeoffs">Compare trade-offs</a></strong><span>Check scope, local ownership, retrieval, and cost models.</span></div>
            <div><strong><a href="#evidence">Inspect the benchmark</a></strong><span>See what was measured and what it does not prove.</span></div>
          </div>
        </div>
      </section>

      <section id="tradeoffs" className="border-b border-rule bg-bond-2">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Side-by-side</p>
          <h2 className="sheet-head mt-3 text-ink">How the models differ</h2>

          <div className={`${styles.tableScroll} mt-6`} role="region" aria-label="Documentation processing trade-offs" tabIndex={0}>
            <table className="w-full min-w-[780px] border-collapse text-left">
              <caption className="sr-only">Comparison of DocHarvest, cloud reader APIs, and generic crawlers</caption>
              <thead>
                <tr className="border-b border-rule-strong">
                  <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Dimension</th>
                  <th scope="col" className="sheet-label py-4 pr-6 text-match">DocHarvest</th>
                  <th scope="col" className="sheet-label py-4 pr-6 text-ink-3">Cloud reader APIs</th>
                  <th scope="col" className="sheet-label py-4 text-ink-3">Generic HTML crawlers</th>
                </tr>
              </thead>
              <tbody>
                {COMPARISON_ROWS.map((row) => (
                  <tr key={row.axis} className="border-b border-rule last:border-b-0">
                    <th scope="row" className="py-4 pr-4 align-top text-sm font-semibold text-ink">
                      {row.axis}
                    </th>
                    <td className="sheet-body py-4 pr-6 align-top text-sm text-ink">{row.docharvest}</td>
                    <td className="sheet-body py-4 pr-6 align-top text-sm">{row.cloud}</td>
                    <td className="sheet-body py-4 align-top text-sm">{row.crawler}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section id="evidence" className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <div className="grid gap-10 lg:grid-cols-2 lg:gap-14">
            <div className="border border-rule-strong bg-bond-2 p-6 sm:p-8">
              <p className="sheet-label text-match">Verified reference capture</p>
              <h2 className="mt-3 text-2xl font-semibold tracking-tight text-ink">
                {STATS.pagesCaptured} pages in {STATS.captureTimeSec}s (~{STATS.speedPagesPerSec} pages/s)
              </h2>
              <p className="sheet-body mt-4 text-sm">
                Measured locally on <code className="bg-bond px-1 py-0.5 font-mono text-[0.85em] text-ink">https://docs.openalgo.in</code>{' '}
                (GitBook provider, 2026-11-13). This is a single-machine reference measurement, not a
                throughput guarantee.
              </p>
              <p className="sheet-body mt-3 text-sm">
                No token-reduction percentage is claimed. Markdown removes page chrome, but the
                tested output was roughly equal in token count to the readable text itself.
              </p>
            </div>

            <div className="border border-rule-strong bg-bond-2 p-6 sm:p-8">
              <p className="sheet-label text-match">Honest scope &amp; retrieval fixture</p>
              <h2 className="mt-3 text-2xl font-semibold tracking-tight text-ink">
                {RETRIEVAL_BENCHMARK.hitAtK.toFixed(2)} hit@5 · {RETRIEVAL_BENCHMARK.mrr.toFixed(2)} MRR ({RETRIEVAL_BENCHMARK.datasetId})
              </h2>
              <p className="sheet-body mt-4 text-sm">
                Reproducible via <code className="bg-bond px-1 py-0.5 font-mono text-[0.85em] text-ink">{RETRIEVAL_BENCHMARK.command}</code>.
              </p>
              <ul className="sheet-body mt-4 list-disc space-y-2 pl-5 text-sm">
                <li>Built for public documentation, wikis, articles, and knowledge sites you are permitted to read and keep locally. Capture success varies by site.</li>
                <li>Capture requests source URLs; optional browser rendering may fetch permitted resources on the selected site.</li>
                <li>Never bypasses logins, paywalls, rate limits, or CAPTCHAs.</li>
                <li>Not intended for internet-scale crawling across millions of arbitrary URLs.</li>
              </ul>
            </div>
          </div>
        </div>
      </section>
    </GuideWorkspace>
  );
}
