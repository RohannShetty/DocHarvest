import React from 'react';
import { VERSION } from '../lib/version';
import styles from './SiteChrome.module.css';

const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || '';
const REPO = 'https://github.com/RohannShetty/DocHarvest';

const GROUPS = [
  {
    name: 'Start here',
    links: [
      ['/#how-it-works', 'How it works'],
      ['/#workflows', 'Workflows'],
      ['/#outputs', 'Outputs'],
      ['/#integrations', 'Integrations'],
    ],
  },
  {
    name: 'Reference guides',
    links: [
      ['/compatibility/', 'Client compatibility'],
      ['/mcp/', 'MCP reference'],
      ['/platforms/', 'Supported platforms'],
      ['/outputs/', 'Output contract'],
      ['/compare/', 'Local vs. cloud'],
      ['/llms.txt', 'llms.txt'],
      ['/llms-full.txt', 'llms-full.txt'],
    ],
  },
  {
    name: 'Project',
    links: [
      [`${REPO}#readme`, 'GitHub README'],
      [`${REPO}/releases/latest`, 'Releases'],
      [`${REPO}/blob/master/CHANGELOG.md`, 'Changelog'],
      ['https://pypi.org/project/docharvest/', 'PyPI'],
      [`${REPO}/blob/master/LICENSE`, 'License'],
      [`${REPO}/issues/new`, 'Report an issue'],
      [`${REPO}/stargazers`, 'Star on GitHub'],
      ['mailto:shettyrohan2@gmail.com', 'Email'],
    ],
  },
];

function FooterLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a
      href={href.startsWith('/') ? `${BASE_PATH}${href}` : href}
      className="cursor-pointer focus-visible:outline-2 focus-visible:outline-match"
    >
      {children}
    </a>
  );
}

export function SiteFooter() {
  return (
    <footer id="install" className={styles.footer}>
      <div className={styles.footerInner}>
        <div className={styles.footerGrid}>
          <section aria-labelledby="footer-install-title" className={styles.quickStart}>
            <p className={styles.footerLabel}>Quick start</p>
            <h2 id="footer-install-title">Run your first capture.</h2>
            <pre><code>{'pip install docharvest\ndocharvest capture https://docusaurus.io/docs --max-pages 10'}</code></pre>
            <p>Open the saved files in your local library, or connect an agent with <code>docharvest mcp</code>.</p>
          </section>
          <nav className={styles.footerLinks} aria-label="Footer">
            {GROUPS.map(({ name, links }) => (
              <div key={name}>
                <h3 className={styles.footerLabel}>{name}</h3>
                <ul>
                  {links.map(([href, label]) => (
                    <li key={href}><FooterLink href={href}>{label}</FooterLink></li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </div>
        <div className={styles.colophon}>
          <FooterLink href="/">DocHarvest</FooterLink>
          <span>v{VERSION} · MIT</span>
        </div>
      </div>
    </footer>
  );
}

export default SiteFooter;
