import React from 'react';
import { ArrowUpRight } from 'lucide-react';
import { MCP_PROMPTS, MCP_RESOURCES, MCP_TOOLS } from '../data/mcpTools';
import { DOC_FRAMEWORKS } from '../data/showcaseData';
import { LLMS_URL, SITE_ORIGIN } from '../lib/site';
import { PRODUCT_FACTS } from '../lib/stats';

const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || '';

const GUIDE_CARDS = [
  {
    href: '/mcp/',
    code: 'Guide 01',
    title: 'MCP server reference',
    meta: `${MCP_TOOLS.length} tools · ${MCP_RESOURCES.length} resource templates · ${MCP_PROMPTS.length} prompts`,
    summary:
      'Complete parameter and return reference for the default full profile and the 5-tool minimal profile, plus client-specific stdio configuration guidance.',
  },
  {
    href: '/platforms/',
    code: 'Guide 02',
    title: 'Supported documentation platforms',
    meta: `${PRODUCT_FACTS.dedicatedProviders} dedicated readers · 1 generic fallback`,
    summary: `How ProviderRegistry ranks ${DOC_FRAMEWORKS.map((f) => f.name).join(', ')}, probes <url>.md exports, and handles JS SPAs with --render.`,
  },
  {
    href: '/outputs/',
    code: 'Guide 03',
    title: 'Output contract & exports',
    meta: `pages/ · ${PRODUCT_FACTS.localBookFile} · llms.txt · llms-full.txt · search.db`,
    summary:
      'Every emitted file on disk, the 5 pinned YAML frontmatter fields, SQLite FTS5 indexing, semver snapshots, and optional RAG JSONL and PDF exports.',
  },
  {
    href: '/compare/',
    code: 'Guide 04',
    title: 'Local compiler vs cloud reader APIs',
    meta: 'MIT · Local storage · Source-linked capture',
    summary:
      'Side-by-side comparison of local ownership, deterministic SHA-256 provenance, retrieval benchmarks, and honest scope boundaries.',
  },
  {
    href: '/compatibility/',
    code: 'Guide 05',
    title: 'Coding agent compatibility',
    meta: 'Installer routes · Manual references · Evidence',
    summary: 'Find your coding client and check configuration formats, skill paths and verification status before connecting.',
  },
] as const;

export function GuidesBand() {
  return (
    <section id="guides" className="border-b border-rule">
      <div className="mx-auto w-full max-w-[1200px] px-5 py-16 sm:px-8 sm:py-24">
        <div className="flex flex-wrap items-end justify-between gap-6">
          <div className="max-w-[58ch]">
            <p className="sheet-label text-match">08 — Reference guides</p>
            <h2 className="sheet-head mt-4 text-ink">Deep dives, one topic per page.</h2>
            <p className="sheet-body mt-4">
              Each surface has its own static reference page and machine-readable manifest, backed by the
              same code and captured outputs.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4 font-mono text-xs">
            <a
              href={LLMS_URL}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-11 cursor-pointer items-center gap-1.5 border border-rule px-3 text-ink-2 transition-colors hover:border-match hover:text-match focus-visible:outline-2 focus-visible:outline-match"
            >
              <span>llms.txt</span>
              <ArrowUpRight aria-hidden="true" className="h-3.5 w-3.5" />
            </a>
            <a
              href={`${SITE_ORIGIN}llms-full.txt`}
              target="_blank"
              rel="noreferrer"
              className="inline-flex min-h-11 cursor-pointer items-center gap-1.5 border border-rule px-3 text-ink-2 transition-colors hover:border-match hover:text-match focus-visible:outline-2 focus-visible:outline-match"
            >
              <span>llms-full.txt</span>
              <ArrowUpRight aria-hidden="true" className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>

        <div className="mt-10 grid gap-px border border-rule-strong bg-rule-strong md:grid-cols-2">
          {GUIDE_CARDS.map((guide) => (
            <a
              key={guide.href}
              href={`${BASE_PATH}${guide.href}`}
              className="group flex cursor-pointer flex-col justify-between bg-bond p-6 transition-colors hover:bg-bond-2 focus-visible:outline-2 focus-visible:outline-match sm:p-8"
            >
              <div>
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <span className="sheet-label text-match">{guide.code}</span>
                  <span className="font-mono text-xs text-ink-3">{guide.meta}</span>
                </div>
                <h3 className="mt-3 text-xl font-semibold tracking-tight text-ink group-hover:text-match">
                  {guide.title}
                </h3>
                <p className="sheet-body mt-3 text-sm">{guide.summary}</p>
              </div>
              <span className="sheet-label mt-6 inline-flex items-center gap-1.5 text-ink-2 group-hover:text-match">
                <span>Read {guide.href}</span>
                <ArrowUpRight aria-hidden="true" className="h-3.5 w-3.5" />
              </span>
            </a>
          ))}
        </div>

        <p className="sheet-label mt-5 text-ink-3">
          Client compatibility directory · {DOC_FRAMEWORKS.length} dedicated readers ·{' '}
          {MCP_TOOLS.length} FastMCP tools
        </p>
      </div>
    </section>
  );
}

export default GuidesBand;
