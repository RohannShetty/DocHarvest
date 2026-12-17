import type { Metadata } from 'next';
import React from 'react';
import { SubpageShell } from '@/components/SubpageShell';
import { DOC_FRAMEWORKS } from '@/data/showcaseData';
import { LLMS_URL, OG_IMAGE, SITE_ORIGIN } from '@/lib/site';
import { PRODUCT_FACTS } from '@/lib/stats';

const PAGE_URL = `${SITE_ORIGIN}platforms/`;

export const metadata: Metadata = {
  title: 'Supported Documentation Platforms — 8 Dedicated Readers & Generic Crawler',
  description:
    'How DocHarvest detects and extracts GitBook, Mintlify, Docusaurus, Nextra, VitePress, MkDocs, ReadMe.io, ReadTheDocs, and generic or --render SPA sites.',
  alternates: {
    canonical: PAGE_URL,
    types: { 'text/plain': LLMS_URL },
  },
  openGraph: {
    locale: 'en_US',
    title: 'Supported Documentation Platforms — 8 Dedicated Readers & Generic Crawler',
    description:
      'Priority-ordered platform readers, <url>.md endpoint probing, /llms.txt and /sitemap.xml discovery, and optional Playwright --render for client SPAs.',
    url: PAGE_URL,
    siteName: 'DocHarvest',
    type: 'article',
    images: [OG_IMAGE],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'Supported Documentation Platforms — 8 Dedicated Readers & Generic Crawler',
    description:
      '8 dedicated documentation platform readers plus a same-domain generic crawler and --render SPA mode.',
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
      name: 'Supported Platforms',
      item: PAGE_URL,
    },
  ],
};

const CRAWL_CONTROLS = [
  {
    flag: '--scope <prefix>',
    purpose: 'Restrict crawling to specific URL path prefixes (repeatable, e.g. --scope /docs).',
  },
  {
    flag: '--exclude <pattern>',
    purpose: 'Skip URLs matching path substrings inside the active scope (repeatable).',
  },
  {
    flag: '--max-pages <n>',
    purpose: 'Bound the maximum number of pages captured in a run (omit for unlimited).',
  },
  {
    flag: '--workers <n>',
    purpose: 'Set concurrent fetch workers (default 8).',
  },
  {
    flag: '--versions <list> / --latest-only',
    purpose: 'Filter captured site versions or capture only the latest version.',
  },
  {
    flag: '--render',
    purpose: 'Use optional Playwright Chromium rendering for client-side JavaScript SPAs.',
  },
] as const;

export default function PlatformsPage() {
  return (
    <SubpageShell currentPath="/platforms/" breadcrumbLabel="Platforms">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(BREADCRUMB_LD) }}
      />

      <section className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Reference 02 — Provider Registry</p>
          <h1 className="sheet-display mt-4 max-w-[18ch] text-ink">
            {PRODUCT_FACTS.dedicatedProviders} dedicated readers, one fallback.
          </h1>
          <p className="sheet-body mt-5 max-w-[64ch] text-lg">
            At capture start, <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">ProviderRegistry.detect()</code>{' '}
            inspects the seed URL in priority order from <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">100</code>{' '}
            down to <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">0</code>. Each dedicated reader discovers routes via{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">/llms.txt</code>,{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">/sitemap.xml</code>, or MkDocs{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">search_index.json</code>, probes{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">&lt;url&gt;.md</code> endpoints where available, and strips framework chrome before HTML-to-Markdown conversion.
          </p>
        </div>
      </section>

      <section className="border-b border-rule bg-bond-2">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Priority order</p>
          <h2 className="sheet-head mt-3 text-ink">Registered providers in src/docharvest/providers/</h2>

          <div className="mt-8 overflow-x-auto border-y border-rule-strong">
            <table className="w-full min-w-[760px] border-collapse text-left">
              <caption className="sr-only">DocHarvest provider priorities, strategies, and sample URLs</caption>
              <thead>
                <tr className="border-b border-rule-strong">
                  <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Provider</th>
                  <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Priority</th>
                  <th scope="col" className="sheet-label py-4 pr-6 text-ink-3">Discovery &amp; extraction</th>
                  <th scope="col" className="sheet-label py-4 text-ink-3">Sample site</th>
                </tr>
              </thead>
              <tbody>
                {DOC_FRAMEWORKS.map((framework) => (
                  <tr key={framework.id} className="border-b border-rule last:border-b-0">
                    <th scope="row" className="py-4 pr-4 align-top text-sm font-semibold text-ink">
                      {framework.name}
                    </th>
                    <td className="sheet-num py-4 pr-4 align-top text-sm font-semibold text-match">
                      {framework.detectionPriority}
                    </td>
                    <td className="sheet-body py-4 pr-6 align-top text-sm">{framework.approach}</td>
                    <td className="py-4 align-top font-mono text-xs">
                      <a
                        href={framework.sampleUrl}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-block min-h-11 break-all py-1 text-ink-2 underline decoration-rule-strong underline-offset-4 hover:text-match focus-visible:outline-2 focus-visible:outline-match"
                      >
                        {framework.sampleUrl.replace(/^https?:\/\//, '')}
                      </a>
                    </td>
                  </tr>
                ))}
                <tr>
                  <th scope="row" className="py-4 pr-4 align-top text-sm font-semibold text-ink">
                    Generic HTML / SPA
                  </th>
                  <td className="sheet-num py-4 pr-4 align-top text-sm font-semibold text-ink-2">0</td>
                  <td className="sheet-body py-4 pr-6 align-top text-sm">
                    Same-domain BFS crawl within <code className="bg-bond px-1 py-0.5 font-mono text-[0.85em] text-ink">--scope</code> /{' '}
                    <code className="bg-bond px-1 py-0.5 font-mono text-[0.85em] text-ink">--exclude</code>, extracting main/article containers. Pass{' '}
                    <code className="bg-bond px-1 py-0.5 font-mono text-[0.85em] text-ink">--render</code> when pages require client-side JavaScript execution.
                  </td>
                  <td className="py-4 align-top font-mono text-xs text-ink-2">any public docs URL</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <div className="max-w-[58ch]">
            <p className="sheet-label text-match">Crawl controls</p>
            <h2 className="sheet-head mt-3 text-ink">Keep captures scoped and repeatable.</h2>
            <p className="sheet-body mt-4">
              Every capture runs through the single <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.85em] text-ink">docharvest.api.capture()</code>{' '}
              facade, whether invoked from the CLI, TUI, Desktop GUI, or MCP server.
            </p>
          </div>

          <div className="mt-8 grid gap-px border border-rule-strong bg-rule-strong md:grid-cols-2">
            {CRAWL_CONTROLS.map((item) => (
              <div key={item.flag} className="bg-bond p-6">
                <p className="font-mono text-sm font-semibold text-match">{item.flag}</p>
                <p className="sheet-body mt-2 text-sm">{item.purpose}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </SubpageShell>
  );
}
