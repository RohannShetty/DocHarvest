'use client';

import { useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from 'react';
import { Check, Copy } from 'lucide-react';
import Image from 'next/image';
import Link from 'next/link';
import { Header } from './Header';
import { IndexSheet } from './IndexSheet';
import { InstallModal } from './InstallModal';
import { SiteFooter } from './SiteFooter';
import { WORKFLOW_PATHS } from './WorkflowPaths';
import { FAQ_ITEMS } from '../data/showcaseData';
import { formatBytes, isoDate, type IndexData, type ManifestCapture } from '../lib/indexData';
import styles from './DocHarvestHome.module.css';

const repo = 'https://github.com/RohannShetty/DocHarvest';
const basePath = process.env.NEXT_PUBLIC_BASE_PATH ?? (process.env.GITHUB_ACTIONS === 'true' ? '/DocHarvest' : '');
const guides = [
  { path: 'outputs', title: 'Outputs', detail: 'From a Markdown page to the local search index, plus optional PDF and RAG exports.' },
  { path: 'mcp', title: 'MCP reference', detail: 'Connect an agent and give it tools to search and read your local library.' },
  { path: 'compatibility', title: 'Client compatibility', detail: 'Check installer routes, documented MCP and skill paths, and their evidence.' },
  { path: 'platforms', title: 'Supported sites', detail: 'See the dedicated readers, generic fallback, and when client-rendered docs need extra setup.' },
  { path: 'compare', title: 'Local vs. hosted', detail: 'Compare keeping a local corpus with reading pages through a hosted API.' },
] as const;

const steps = [
  { title: 'Capture the URL', text: 'Point DocHarvest at a public docs site. It follows the documentation within the scope you choose.' },
  { title: 'Keep the Markdown', text: 'Read one file per page, a combined book, and a manifest. Each captured page keeps a link to its source.' },
  { title: 'Use it in your agent', text: 'Give the agent the files directly, install the bundled skill, or connect the local MCP server.' },
] as const;

function WorkflowChooser() {
  const panelId = useId();
  const [active, setActive] = useState(0);
  const buttons = useRef<Array<HTMLButtonElement | null>>([]);

  function navigate(event: ReactKeyboardEvent<HTMLButtonElement>) {
    const count = WORKFLOW_PATHS.length;
    const next = event.key === 'ArrowRight' ? (active + 1) % count
      : event.key === 'ArrowLeft' ? (active + count - 1) % count
      : event.key === 'Home' ? 0
      : event.key === 'End' ? count - 1
      : -1;
    if (next < 0) return;
    event.preventDefault();
    setActive(next);
    buttons.current[next]?.focus();
  }

  return (
    <section id="workflows" className={styles.section} aria-labelledby="workflows-title">
      <div className={styles.wrap}>
        <div className={styles.sectionHeader}>
          <p className={styles.label}>Workflows</p>
          <h2 id="workflows-title">Choose how you’ll use the library.</h2>
          <p>Start with a command or a desktop app. Add agent tools when you need them.</p>
        </div>
        <div className={styles.chooser}>
          <div className={styles.tabs} role="tablist" aria-label="Workflows">
            {WORKFLOW_PATHS.map((path, index) => (
              <button key={path.id} ref={(button) => { buttons.current[index] = button; }}
                type="button" role="tab" id={`${panelId}-tab-${path.id}`}
                aria-selected={index === active} aria-controls={`${panelId}-panel-${path.id}`}
                tabIndex={index === active ? 0 : -1} onClick={() => setActive(index)} onKeyDown={navigate}
              >{path.label}</button>
            ))}
          </div>
          {WORKFLOW_PATHS.map((path, index) => (
            <div key={path.id} className={styles.workflowPanel} role="tabpanel" id={`${panelId}-panel-${path.id}`}
              aria-labelledby={`${panelId}-tab-${path.id}`} hidden={active !== index}
              tabIndex={active === index ? 0 : undefined}
            >
              <h3>{path.title}</h3>
              <p>{path.body}</p>
              <code>{path.command}</code>
              <a href={path.href}>{path.linkLabel}</a>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function HomeFaq() {
  return (
    <section id="faq" className={styles.section} aria-labelledby="faq-title">
      <div className={styles.wrap}>
        <div className={styles.sectionHeader}>
          <p className={styles.label}>FAQ</p>
          <h2 id="faq-title">Before you start.</h2>
        </div>
        <div className={styles.questions}>
          {FAQ_ITEMS.map((entry) => <details key={entry.question}>
            <summary>{entry.question}</summary>
            <p>{entry.answer}</p>
          </details>)}
        </div>
      </div>
    </section>
  );
}

export function DocHarvestHome({ indexData, sample }: { indexData: IndexData; sample?: ManifestCapture }) {
  const [installOpen, setInstallOpen] = useState(false);
  const [copyStatus, setCopyStatus] = useState<'idle' | 'copied' | 'failed'>('idle');
  const sourceUrl = sample?.sourceUrl;
  const page = sample?.plates.page;
  const command = `docharvest capture ${sourceUrl ?? 'https://docs.example.com'}`;
  const excerpt = page?.excerpt?.split('\n').slice(0, 9).join('\n');
  const sourcePage = excerpt?.match(/^source_url: "(https:\/\/[^"]+)"$/m)?.[1];

  function openInstall() { setInstallOpen(true); }
  function closeInstall() { setInstallOpen(false); }

  async function copyCapture() {
    try {
      await navigator.clipboard.writeText(command);
      setCopyStatus('copied');
    } catch {
      setCopyStatus('failed');
    }
  }

  return (
    <div className={styles.home}>
      <a className={styles.skip} href="#main-content">Skip to content</a>
      <Header onOpenInstallModal={openInstall} />
      <main id="main-content" tabIndex={-1}>
        <section id="product" className={styles.hero} aria-labelledby="home-title">
          <div className={styles.heroGrid}>
            <div className={styles.intro}>
              <p className={styles.label}>Local documentation compiler</p>
              <h1 id="home-title">Turn docs into files your agent can cite.</h1>
              <p className={styles.lede}>Capture public documentation as source-linked Markdown, then search it or use it with your coding agent. The library stays on your machine.</p>
              <div className={styles.actions}>
                <button type="button" className={styles.primary} onClick={openInstall}>Install DocHarvest</button>
                <a className={styles.secondary} href="#how-it-works">How it works</a>
              </div>
              <p className={styles.quiet}>Open source · MIT · No account required</p>
            </div>

            <figure className={styles.specimen}>
              <figcaption className={styles.specimenTitle}>
                <span>Captured example</span>
                {sample?.captured ? <time dateTime={sample.captured}>{isoDate(sample.captured)}</time> : null}
              </figcaption>
              <div className={styles.command}>
                <code>{command}</code>
                <button type="button" onClick={copyCapture} aria-label="Copy capture command">
                  {copyStatus === 'copied' ? <Check aria-hidden="true" size={16} /> : <Copy aria-hidden="true" size={16} />}
                  {copyStatus === 'copied' ? 'Copied' : 'Copy'}
                </button>
              </div>
              <span className={styles.srOnly} role="status">
                {copyStatus === 'copied' ? 'Capture command copied.' : copyStatus === 'failed' ? 'Clipboard unavailable. You can select the command and copy it manually.' : ''}
              </span>
              {copyStatus === 'failed' ? <p className={styles.copyError}>Select the command to copy it manually.</p> : null}

              {page && excerpt ? <div className={styles.plate}>
                <p className={styles.file}>pages/{page.file}</p>
                <pre aria-label="Captured Markdown excerpt"><code>{excerpt}</code></pre>
              </div> : null}
              <div className={styles.plateFoot}>
                <p><strong>Agent input:</strong> use this file directly, or read it through MCP.</p>
                {sourcePage ? <a href={sourcePage}>Open source page</a> : null}
              </div>
            </figure>
          </div>
        </section>

        <section id="how-it-works" className={styles.section} aria-labelledby="flow-title">
          <div className={styles.wrap}>
            <div className={styles.sectionHeader}>
              <p className={styles.label}>How it works</p>
              <h2 id="flow-title">From a public URL to a local library.</h2>
            </div>
            <ol className={styles.flow}>
              {steps.map((step) => <li key={step.title}><h3>{step.title}</h3><p>{step.text}</p></li>)}
            </ol>
          </div>
        </section>

        <WorkflowChooser />

        <section className={styles.section} aria-labelledby="compatibility-title">
          <div className={styles.wrap}>
            <div className={styles.sectionHeader}>
              <p className={styles.label}>Agent compatibility</p>
              <h2 id="compatibility-title">Find the right setup for your client.</h2>
              <p>Browse the configuration recipes for Codex, Kilo Code and OpenCode, plus directory entries for Pi, Claude Code and other coding clients. Installer evidence and live client verification are different things.</p>
            </div>
            <Link className={styles.secondary} href="/compatibility/">Explore the compatibility directory</Link>
          </div>
        </section>

        <section id="walkthrough" className={styles.section} aria-labelledby="sample-title">
          <div className={styles.wrap}>
            <div className={styles.sectionHeader}>
              <p className={styles.label}>Captured evidence</p>
              <h2 id="sample-title">Search what DocHarvest actually wrote.</h2>
              <p>This filter searches checked-in capture samples. It does not crawl the web or send your search to a server.</p>
            </div>
            <details className={styles.screens}>
              <summary>See Capture Studio and the Document Library</summary>
              <div className={styles.screenGrid}>
                <figure>
                  <Image src={`${basePath}/assets/capture_studio.png`} alt="Capture Studio showing the detected provider and capture progress" width={1024} height={576} />
                  <figcaption>Capture Studio</figcaption>
                </figure>
                <figure>
                  <Image src={`${basePath}/assets/document_library.png`} alt="Document Library listing captures with search and export actions" width={1024} height={512} />
                  <figcaption>Document Library</figcaption>
                </figure>
              </div>
            </details>
            <div className={styles.results}>
              <IndexSheet rows={indexData.rows} provenance={indexData.provenance} mode="specimen" />
            </div>
          </div>
        </section>

        <section id="guides" className={styles.section} aria-labelledby="guides-title">
          <div className={styles.wrap}>
            <div className={styles.sectionHeader}>
              <p className={styles.label}>Reference guides</p>
              <h2 id="guides-title">What you need next.</h2>
            </div>
            <ul className={styles.guides}>
              {guides.map((guide) => <li key={guide.path} id={guide.path === 'mcp' ? 'integrations' : guide.path === 'compare' ? undefined : guide.path}>
                <Link href={`/${guide.path}/`}>
                  <strong>{guide.title}</strong>
                  <span>{guide.detail}</span>
                </Link>
              </li>)}
            </ul>
            <div id="proof" className={styles.evidence}>{sample?.bytes['book.md'] != null ? <p>The Pi sample’s combined book is {formatBytes(sample.bytes['book.md'])}. File size varies with the source and capture settings.</p> : null}<a href={`${repo}/blob/master/docs/CLAIMS.md`}>How product claims are checked</a></div>
          </div>
        </section>

        <HomeFaq />
      </main>
      <SiteFooter />
      <div onKeyDown={(event) => { if (event.key === '/') event.stopPropagation(); }}><InstallModal isOpen={installOpen} onClose={closeInstall} /></div>
    </div>
  );
}
