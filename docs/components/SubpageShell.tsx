'use client';

import React, { useState } from 'react';
import { ArrowLeft, ArrowUpRight } from 'lucide-react';
import { Header } from './Header';
import { InstallModal } from './InstallModal';
import { SiteFooter } from './SiteFooter';

const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || '';

export interface GuideLink {
  href: string;
  code: string;
  title: string;
  summary: string;
}

export const REFERENCE_GUIDES: GuideLink[] = [
  {
    href: '/mcp/',
    code: '01 / MCP',
    title: 'MCP server reference',
    summary: 'All 12 stdio tools, minimal vs full profiles, 2 resource templates, 2 prompts, and client configs.',
  },
  {
    href: '/platforms/',
    code: '02 / PLATFORMS',
    title: 'Supported documentation platforms',
    summary: 'Priority-ranked readers for 8 generators, discovery probes, generic crawler, and --render.',
  },
  {
    href: '/outputs/',
    code: '03 / OUTPUTS',
    title: 'Output contract & exports',
    summary: 'pages/ frontmatter, book.md, llms.txt, llms-full.txt, SQLite FTS5, RAG JSONL, and PDFs.',
  },
  {
    href: '/compare/',
    code: '04 / COMPARE',
    title: 'Local compiler vs cloud reader APIs',
    summary: 'Factual comparison across cost, ownership, provenance, retrieval, and honest scope.',
  },
];

interface SubpageShellProps {
  currentPath: '/mcp/' | '/platforms/' | '/outputs/' | '/compare/';
  breadcrumbLabel: string;
  children: React.ReactNode;
}

export function SubpageShell({ currentPath, breadcrumbLabel, children }: SubpageShellProps) {
  const [installModalOpen, setInstallModalOpen] = useState(false);
  const openInstallModal = () => setInstallModalOpen(true);
  const siblings = REFERENCE_GUIDES.filter((guide) => guide.href !== currentPath);

  return (
    <div className="flex min-h-screen flex-col">
      <Header onOpenInstallModal={openInstallModal} />

      <div className="border-b border-rule bg-bond-2">
        <div className="mx-auto flex w-full max-w-[1200px] flex-wrap items-center justify-between gap-4 px-5 py-3 sm:px-8">
          <nav aria-label="Breadcrumb" className="flex items-center gap-2 font-mono text-xs text-ink-3">
            <a
              href={`${BASE_PATH}/`}
              className="inline-flex min-h-11 cursor-pointer items-center gap-1.5 text-ink-2 underline decoration-rule-strong underline-offset-4 hover:text-match focus-visible:outline-2 focus-visible:outline-match"
            >
              <ArrowLeft aria-hidden="true" className="h-3.5 w-3.5" />
              <span>DocHarvest</span>
            </a>
            <span aria-hidden="true">/</span>
            <span aria-current="page" className="text-ink">
              {breadcrumbLabel}
            </span>
          </nav>

          <div className="flex flex-wrap items-center gap-4 font-mono text-xs">
            {REFERENCE_GUIDES.map((guide) => {
              const active = guide.href === currentPath;
              return (
                <a
                  key={guide.href}
                  href={`${BASE_PATH}${guide.href}`}
                  aria-current={active ? 'page' : undefined}
                  className={
                    'inline-flex min-h-11 cursor-pointer items-center border-b-2 transition-colors focus-visible:outline-2 focus-visible:outline-match ' +
                    (active
                      ? 'border-match text-match'
                      : 'border-transparent text-ink-3 hover:text-ink')
                  }
                >
                  {guide.code.split('/')[1]?.trim() ?? guide.title}
                </a>
              );
            })}
          </div>
        </div>
      </div>

      <main className="flex-1">
        {children}

        <section aria-label="More reference guides" className="border-t border-rule bg-bond-2">
          <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8">
            <div className="flex flex-wrap items-baseline justify-between gap-4">
              <div>
                <p className="sheet-label text-match">More reference guides</p>
                <h2 className="mt-2 text-2xl font-semibold tracking-tight text-ink">
                  Continue reading the technical index
                </h2>
              </div>
              <a
                href={`${BASE_PATH}/`}
                className="sheet-label inline-flex min-h-11 cursor-pointer items-center gap-1.5 text-ink-2 underline decoration-rule-strong underline-offset-4 hover:text-match focus-visible:outline-2 focus-visible:outline-match"
              >
                <span>Back to overview</span>
              </a>
            </div>

            <div className="mt-8 grid gap-px border border-rule-strong bg-rule-strong md:grid-cols-3">
              {siblings.map((guide) => (
                <a
                  key={guide.href}
                  href={`${BASE_PATH}${guide.href}`}
                  className="group flex cursor-pointer flex-col justify-between bg-bond p-6 transition-colors hover:bg-bond-2 focus-visible:outline-2 focus-visible:outline-match"
                >
                  <div>
                    <p className="sheet-label text-match">{guide.code}</p>
                    <h3 className="mt-3 text-lg font-semibold tracking-tight text-ink group-hover:text-match">
                      {guide.title}
                    </h3>
                    <p className="sheet-body mt-2 text-sm">{guide.summary}</p>
                  </div>
                  <span className="sheet-label mt-5 inline-flex items-center gap-1.5 text-ink-2 group-hover:text-match">
                    <span>Open guide</span>
                    <ArrowUpRight aria-hidden="true" className="h-3.5 w-3.5" />
                  </span>
                </a>
              ))}
            </div>
          </div>
        </section>
      </main>

      <SiteFooter />
      <InstallModal isOpen={installModalOpen} onClose={() => setInstallModalOpen(false)} />
    </div>
  );
}

export default SubpageShell;
