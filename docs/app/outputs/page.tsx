import type { Metadata } from 'next';
import React from 'react';
import { GuideWorkspace } from '@/components/GuideWorkspace';
import styles from '@/components/GuideWorkspace.module.css';
import {
  CAPTURE_COMMAND,
  FRONTMATTER,
  MANIFEST_HEAD,
  OUTPUT_TREE,
  RAG_ROW,
} from '@/data/capture-evidence';
import { LLMS_URL, OG_IMAGE, SITE_ORIGIN } from '@/lib/site';
import { PRODUCT_FACTS } from '@/lib/stats';

const PAGE_URL = `${SITE_ORIGIN}outputs/`;

export const metadata: Metadata = {
  title: 'DocHarvest Output Contract — Markdown, llms.txt, FTS5, RAG JSONL & PDF',
  description:
    'Deterministic output layout produced by DocHarvest: pages/ with 5-field YAML frontmatter, book.md/docs.md, llms.txt, llms-full.txt, SQLite FTS5, semver snapshots, and optional RAG JSONL and PDF exports.',
  alternates: {
    canonical: PAGE_URL,
    types: { 'text/plain': LLMS_URL },
  },
  openGraph: {
    locale: 'en_US',
    title: 'DocHarvest Output Contract — Markdown, llms.txt, FTS5, RAG JSONL & PDF',
    description:
      'Inspect every file DocHarvest writes on disk: deterministic page trees, SHA-256 frontmatter, llms-full.txt, SQLite FTS5, and optional RAG JSONL and PDF exports.',
    url: PAGE_URL,
    siteName: 'DocHarvest',
    type: 'article',
    images: [OG_IMAGE],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'DocHarvest Output Contract — Markdown, llms.txt, FTS5, RAG JSONL & PDF',
    description:
      'pages/ frontmatter, book.md, llms.txt, llms-full.txt, search.db, versions/, and optional RAG JSONL and PDF exports.',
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
      name: 'Output Contract',
      item: PAGE_URL,
    },
  ],
};

const ARTIFACT_SPEC = [
  {
    artifact: 'pages/<relpath>.md',
    when: 'Always (library + local)',
    details:
      'One Markdown file per captured URL with 5 pinned YAML frontmatter fields: source_url, title, crawl_date, content_hash (SHA-256), and site_version.',
  },
  {
    artifact: `${PRODUCT_FACTS.localBookFile} / ${PRODUCT_FACTS.libraryBookFile}`,
    when: 'Always (local / library)',
    details:
      'Single combined handbook with a deterministic Table of Contents. Named book.md in local output and docs.md in the global library.',
  },
  {
    artifact: 'llms.txt',
    when: 'Always',
    details:
      'Compact discovery index with site title, capture timestamp, page count, and ordered page links.',
  },
  {
    artifact: 'llms-full.txt',
    when: 'Always',
    details:
      'Full-content manifest concatenating every page body and hash in deterministic page order.',
  },
  {
    artifact: 'search.db',
    when: 'Library index',
    details:
      'Embedded SQLite FTS5 index with porter unicode61 tokenization and BM25 ranking stored under ~/.docharvest/search.db.',
  },
  {
    artifact: 'versions/v*.md',
    when: 'Library snapshots (default)',
    details:
      'Semver snapshot files inside ~/.docharvest/docs/<domain>/versions/ for docharvest history, docharvest diff, and rollback.',
  },
  {
    artifact: '*_rag.jsonl',
    when: 'With --rag or export_docs',
    details:
      'Line-delimited JSON chunks with domain, source URL, title, and text ready for vector ingestion.',
  },
  {
    artifact: '*_handbook.pdf',
    when: 'With --pdf or export_docs',
    details:
      'Pure-Python printable offline PDF handbook generated via fpdf2 with zero C-library dependencies.',
  },
] as const;

export default function OutputsPage() {
  return (
    <GuideWorkspace currentPath="/outputs/" breadcrumbLabel="Output contract">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(BREADCRUMB_LD) }}
      />

      <section id="outputs-overview" className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">File guide · Output contract</p>
          <h1 className="sheet-display mt-4 max-w-[18ch] text-ink">
            Find what your capture wrote.
          </h1>
          <p className="mt-4 max-w-[55ch] text-xl font-semibold text-ink">Know where the files land, then pick the right one for your task.</p>
          <p className="sheet-body mt-5 max-w-[64ch] text-lg">
            By default (<code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">--output both</code>),
            DocHarvest atomically writes both a project-local folder (<code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">./&lt;domain&gt;-docs/</code>)
            and a global library entry (<code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">{PRODUCT_FACTS.libraryRoot}/docs/&lt;domain&gt;/</code>).
            Pass <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">--output library</code> or{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">--output local</code> to write only one target.
          </p>

          <div className={styles.quick}>
            <div><strong><a href="#artifact-reference">Find a file</a></strong><span>Match files to project-local output, the global library, or optional exports.</span></div>
            <div><strong><a href="#specimens">Open a real example</a></strong><span>Read a saved page, manifest, or RAG record.</span></div>
          </div>
        </div>
      </section>

      <section id="artifact-reference" className="border-b border-rule bg-bond-2">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Artifacts</p>
          <h2 className="sheet-head mt-3 text-ink">Which file should I open?</h2>

          <div className={`${styles.tableScroll} mt-6`} role="region" aria-label="Output artifacts and scope" tabIndex={0}>
            <table className="w-full min-w-[740px] border-collapse text-left">
              <caption className="sr-only">DocHarvest output contract artifacts</caption>
              <thead>
                <tr className="border-b border-rule-strong">
                  <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Artifact</th>
                  <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Scope</th>
                  <th scope="col" className="sheet-label py-4 text-ink-3">Contract</th>
                </tr>
              </thead>
              <tbody>
                {ARTIFACT_SPEC.map((row) => (
                  <tr key={row.artifact} className="border-b border-rule last:border-b-0">
                    <th scope="row" className="py-4 pr-4 align-top font-mono text-sm font-semibold text-match">
                      {row.artifact}
                    </th>
                    <td className="py-4 pr-4 align-top font-mono text-xs text-ink-2">{row.when}</td>
                    <td className="sheet-body py-4 align-top text-sm">{row.details}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section id="specimens" className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Captured specimen</p>
          <h2 className="sheet-head mt-3 text-ink">See what a real capture looks like</h2>
          <p className="sheet-body mt-4 max-w-[62ch]">
            Measured outputs from running{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.85em] text-ink">
              {CAPTURE_COMMAND}
            </code>{' '}
            and the companion 20-page export check recorded in <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.85em] text-ink">docs/CLAIMS.md</code>.
          </p>

          <div className="mt-8 grid gap-6 lg:grid-cols-2">
            <details className={styles.disclosure}>
              <summary>Output tree (20-page capture)</summary>
              <pre className="mt-3 overflow-x-auto font-mono text-xs leading-relaxed text-ink">
                {OUTPUT_TREE}
              </pre>
            </details>
            <details className={styles.disclosure}>
              <summary>Pinned YAML frontmatter (5 fields)</summary>
              <pre className="mt-3 overflow-x-auto font-mono text-xs leading-relaxed text-ink">
                {FRONTMATTER}
              </pre>
            </details>
            <details className={styles.disclosure}>
              <summary>llms.txt header</summary>
              <pre className="mt-3 overflow-x-auto font-mono text-xs leading-relaxed text-ink">
                {MANIFEST_HEAD}
              </pre>
            </details>
            <details className={styles.disclosure}>
              <summary>RAG JSONL record</summary>
              <pre className="mt-3 overflow-x-auto font-mono text-xs leading-relaxed text-ink">
                {RAG_ROW}
              </pre>
            </details>
          </div>
        </div>
      </section>
    </GuideWorkspace>
  );
}
