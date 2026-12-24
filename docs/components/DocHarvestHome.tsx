'use client';

import { useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from 'react';
import { Check, Copy } from 'lucide-react';
import Image from 'next/image';
import { StaticLink } from '@/components/StaticLink';
import { Header } from './Header';
import { IndexSheet } from './IndexSheet';
import { InstallModal } from './InstallModal';
import { SiteFooter } from './SiteFooter';
import { WORKFLOW_PATHS } from './WorkflowPaths';
import { FAQ_ITEMS } from '../data/showcaseData';
import { VERSION } from '../lib/version';
import { formatBytes, isoDate, type IndexData, type ManifestCapture } from '../lib/indexData';
import styles from './DocHarvestHome.module.css';

const repo = 'https://github.com/RohannShetty/DocHarvest';
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || '';
const guides = [
  { path: 'outputs', title: 'Outputs', detail: 'From a Markdown page to the local search index, plus optional PDF and RAG exports.' },
  { path: 'mcp', title: 'MCP reference', detail: 'Connect an agent and give it tools to search and read your local library.' },
  { path: 'compatibility', title: 'Client compatibility', detail: 'Check installer routes, documented MCP and skill paths, and their evidence.' },
  { path: 'platforms', title: 'Supported sites', detail: 'See the dedicated readers, generic fallback, and when client-rendered docs need extra setup.' },
  { path: 'compare', title: 'Local vs. hosted', detail: 'Compare keeping a local corpus with reading pages through a hosted API.' },
] as const;

const steps = [
  { title: 'Source', detail: 'Choose a public URL', text: 'Enter the public site you are allowed to capture. Set a limit or scope if you need one.' },
  { title: 'Capture', detail: 'Collect and clean', text: 'Dedicated readers or the generic fallback discover pages and turn successful fetches into Markdown.' },
  { title: 'Verify', detail: 'Keep evidence', text: 'Captured pages retain their source URL and content hash. Review warnings and missing pages before relying on a corpus.' },
  { title: 'Library', detail: 'Read, search, reuse', text: 'Open the page files and combined book directly, use local search, or connect the bundled skill or MCP server.' },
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
              <p className={styles.eyebrow}>Documentation, kept local</p>
              <h1 id="home-title">Turn public web content into files your agent can cite.</h1>
              <p className={styles.lede}>Bring public documentation, wikis, articles and knowledge sites into a source-linked library. Read, search, compare, and share context with your coding agent without a hosted scraping account.</p>
              <div className={styles.actions}>
                <button type="button" className={styles.primary} onClick={openInstall}>Install DocHarvest</button>
                <a className={styles.secondary} href="#how-it-works">How it works</a>
              </div>
              <p className={styles.quiet}>MIT licensed · No DocHarvest account required</p>
            </div>

            <figure className={styles.specimen}>
              <figcaption className={styles.specimenTitle}>
                <span>Recorded capture <small>Historical sample</small></span>
                {sample?.captured ? <time dateTime={sample.captured}>{isoDate(sample.captured)}</time> : null}
              </figcaption>
              <div className={styles.pathStrip} aria-label="Illustrative capture path">
                <span>Source</span><span>Capture</span><span>Verify</span><span>Library</span>
              </div>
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
                <p><strong>Source-linked output.</strong> Use the file directly, or read it through MCP. Example data, not a live capture.</p>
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
              {steps.map((step) => <li key={step.title}><span className={styles.stageDot} aria-hidden="true" /><span className={styles.stageName}>{step.title}</span><h3>{step.detail}</h3><p>{step.text}</p></li>)}
            </ol>
          </div>
        </section>

        <section className={styles.scopeBand} aria-labelledby="scope-title">
          <div className={styles.wrap}>
            <div className={styles.scopeGrid}>
              <h2 id="scope-title">A useful capture is an honest one.</h2>
              <div>
                <p>Capture public pages available within your chosen scope. Some sites need optional browser rendering; access restrictions, unreachable pages and website changes can prevent a complete result.</p>
                <ul className={styles.scopeNotes}>
                  <li>Check the source URLs and warnings before using the library.</li>
                  <li>Keep versioned snapshots and compare changed content when a new capture succeeds.</li>
                  <li>No login, paywall or CAPTCHA bypass.</li>
                </ul>
                <StaticLink href="/platforms/" className={styles.textLink}>Read the capture boundaries and supported readers</StaticLink>
              </div>
            </div>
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
            <StaticLink className={styles.secondary} href="/compatibility/">Explore the compatibility directory</StaticLink>
          </div>
        </section>

        <section id="walkthrough" className={styles.section} aria-labelledby="sample-title">
          <div className={styles.wrap}>
            <div className={styles.sectionHeader}>
              <p className={styles.label}>Captured evidence</p>
              <h2 id="sample-title">Search what DocHarvest actually wrote.</h2>
              <p>This filter searches checked-in capture samples. It does not crawl the web or send your search to a server.</p>
            </div>
            <div className={styles.productShots} aria-label="Verified product captures">
              <figure>
                <a href={basePath + '/assets/product/capture-complete.png'} aria-label="Open full-size capture workbench screenshot">
                  <Image src={basePath + '/assets/product/capture-complete.png'} alt="DocHarvest capture workbench showing two saved synthetic pages" width={1366} height={900} unoptimized />
                </a>
                <figcaption><strong>Capture workbench.</strong> Completed synthetic capture with actual saved, fetched and failed counts.</figcaption>
              </figure>
              <figure>
                <a href={basePath + '/assets/product/reader-source.png'} aria-label="Open full-size source-linked reader screenshot">
                  <Image src={basePath + '/assets/product/reader-source.png'} alt="DocHarvest document reader showing source URL and stored content hash" width={1366} height={900} unoptimized />
                </a>
                <figcaption><strong>Source-linked reader.</strong> Inspect a saved page, its original URL and content hash.</figcaption>
              </figure>
              <p className={styles.shotNote}>Actual {VERSION} packaged browser companion, recorded using a synthetic loopback fixture. No private data or simulated screenshot.</p>
            </div>
            <div className={styles.evidenceStrip}>
              <div>
                <strong>Capture Studio → Library</strong>
                <p>Capture from the app or CLI, then inspect the saved pages. The searchable sample below comes from recorded files, not a simulated desktop screenshot.</p>
              </div>
              <code>pages/ · book.md · llms.txt · llms-full.txt</code>
            </div>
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
                <StaticLink href={`/${guide.path}/`}>
                  <strong>{guide.title}</strong>
                  <span>{guide.detail}</span>
                </StaticLink>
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
