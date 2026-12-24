import type { Metadata } from 'next';
import { StaticLink } from '@/components/StaticLink';
import { harnesses, clients, reviewedDate } from '@/lib/compatibility';
import { SITE_ORIGIN, OG_IMAGE } from '@/lib/site';
import { CompatibilityFrame } from './CompatibilityFrame';
import { Directory } from './Directory';
import styles from './directory.module.css';

const description = 'Find coding clients in the DocHarvest compatibility directory. Compare installer routes, manual references, native MCP evidence and skills discovery.';
export const metadata: Metadata = { title: 'Coding agent compatibility | DocHarvest', description, alternates: { canonical: `${SITE_ORIGIN}compatibility/` }, openGraph: { title: 'Coding agent compatibility | DocHarvest', description, url: `${SITE_ORIGIN}compatibility/`, images: [OG_IMAGE] } };
export default function CompatibilityPage() {
  const routes = new Set(clients.flatMap((h) => h.route_ids)).size;
  const references = clients.filter((h) => h.status === 'manual').length;
  const verified = clients.filter((h) => h.live_docharvest_verified).length;
  return <CompatibilityFrame>
    <header className={styles.hero}>
      <p className={styles.kicker}>Client reference / Compatibility</p>
      <h1>One local library.<br />Many ways to read it.</h1>
      <p className={styles.lede}>Use captured Markdown in your coding agent, connect the local stdio MCP server, or install the bundled skill. Each client has a different configuration and discovery model.</p>
      <dl className={styles.metrics}><div><dt>Client / surface records</dt><dd>{clients.length}</dd></div><div><dt>Selectable setup routes</dt><dd>{routes}</dd></div><div><dt>Manual references</dt><dd>{references}</dd></div><div><dt>Live verified clients</dt><dd>{verified}</dd></div></dl>
    </header>
    <section className={styles.legend} aria-labelledby="evidence-label"><h2 id="evidence-label">What the evidence means</h2><div><p><strong>Installer route</strong> A configuration renderer or link exists in DocHarvest. This is not a client runtime test.</p><p><strong>Manual reference</strong> A manual setup route or upstream reference is recorded; implementation evidence varies.</p><p><strong>Directory entry</strong> A product is named in the ecosystem inventory. Listing it does not establish support.</p></div><p>Client / surface records include variants and legacy entries, not unique supported products. Selectable setup routes include configuration writers, native command recipes, links and manual guidance. Native client transport and skill paths are independent signals. DocHarvest itself serves MCP over local stdio, not remote HTTP. Client version, OS and live invocation results have not been recorded for unverified clients. <StaticLink href="/mcp/">MCP reference</StaticLink>.</p><p>Inventory reviewed <time dateTime={reviewedDate}>{reviewedDate}</time>. Discovery sources: <a href="https://ccswitch.io/zh/">CC Switch</a> and <a href="https://github.com/runkids/skillshare">Skillshare</a>, alongside DocHarvest routes. Universal is a shared folder, not a coding client.</p></section>
    <Directory rows={harnesses} />
  </CompatibilityFrame>;
}
