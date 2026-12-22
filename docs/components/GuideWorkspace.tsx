'use client';

import { useState, type ReactNode } from 'react';
import { Header } from './Header';
import { InstallModal } from './InstallModal';
import { SiteFooter } from './SiteFooter';
import styles from './GuideWorkspace.module.css';

type GuidePath = '/mcp/' | '/platforms/' | '/outputs/' | '/compare/';
const BASE = process.env.NEXT_PUBLIC_BASE_PATH ?? '';

const guides = [
  { href: '/compatibility/', label: 'Compatibility', task: 'Find your client', sections: [] },
  { href: '/mcp/', label: 'MCP', task: 'Connect an agent', sections: [['connect', 'Connect a client'], ['resources', 'Resources & prompts'], ['tool-reference', 'Tool reference']] },
  { href: '/platforms/', label: 'Platforms', task: 'Capture a docs site', sections: [['crawl-controls', 'Scope a capture'], ['provider-reference', 'Supported readers']] },
  { href: '/outputs/', label: 'Outputs', task: 'Inspect your files', sections: [['artifact-reference', 'Find an artifact'], ['specimens', 'Read a real capture']] },
  { href: '/compare/', label: 'Compare', task: 'Choose an approach', sections: [['tradeoffs', 'Compare approaches'], ['evidence', 'Check the evidence']] },
] as const;

export function GuideWorkspace({ currentPath, breadcrumbLabel, children }: {
  currentPath: GuidePath;
  breadcrumbLabel: string;
  children: ReactNode;
}) {
  const [install, setInstall] = useState(false);
  const current = guides.find((guide) => guide.href === currentPath) ?? guides[0];
  const other = guides.filter((guide) => guide.href !== currentPath);

  return (
    <div className={styles.frame}>
      <a className={styles.skip} href="#guide-main">Skip to this guide</a>
      <Header onOpenInstallModal={() => setInstall(true)} />
      <div className={styles.bar}>
        <div className={styles.barInner}>
          <nav className={styles.breadcrumb} aria-label="Breadcrumb">
            <a href={`${BASE}/`}>DocHarvest</a>
            <span aria-hidden="true">/</span>
            <span aria-current="page">{breadcrumbLabel}</span>
          </nav>
          <nav className={styles.switcher} aria-label="Product guides">
            {guides.map((guide) => (
              <a key={guide.href} aria-current={guide.href === currentPath ? 'page' : undefined} href={`${BASE}${guide.href}`}>
                {guide.label}
              </a>
            ))}
          </nav>
        </div>
      </div>
      <div className={styles.grid}>
        <nav className={styles.outline} aria-label="On this page">
          <div className={styles.outlineInner}>
            <p>On this page</p>
            <a href="#guide-main">Overview</a>
            {current.sections.map(([id, label]) => <a key={id} href={`#${id}`}>{label}</a>)}
          </div>
        </nav>
        <main id="guide-main" tabIndex={-1} className={styles.article}>
          {children}
          <section className={styles.more} aria-labelledby="more-guides-title">
            <h2 id="more-guides-title">Keep exploring</h2>
            <ul>
              {other.map((guide) => (
                <li key={guide.href}>
                  <a href={`${BASE}${guide.href}`}>
                    <span>{guide.label}</span><strong>{guide.task}</strong>
                  </a>
                </li>
              ))}
            </ul>
          </section>
        </main>
      </div>
      <SiteFooter />
      <InstallModal isOpen={install} onClose={() => setInstall(false)} />
    </div>
  );
}

export function GuideCode({ label, value }: { label: string; value: string }) {
  const [copyState, setCopyState] = useState<'ready' | 'copied' | 'failed'>('ready');

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
      setCopyState('copied');
    } catch {
      setCopyState('failed');
    }
  }

  return (
    <div className={styles.code}>
      <div className={styles.codeBar}>
        <span>{label}</span>
        <button type="button" onClick={copy} aria-label={`Copy ${label}`}>
          {copyState === 'copied' ? 'Copied' : 'Copy'}
        </button>
      </div>
      <pre tabIndex={0} aria-label={label}><code>{value}</code></pre>
      <p role="status" className={copyState === 'failed' ? styles.copyNotice : 'sr-only'}>
        {copyState === 'copied' ? `${label} copied.` : copyState === 'failed' ? 'Could not access the clipboard. You can select and copy the text directly.' : ''}
      </p>
    </div>
  );
}
