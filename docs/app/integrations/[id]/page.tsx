import type { Metadata } from 'next';
import { StaticLink } from '@/components/StaticLink';
import { notFound } from 'next/navigation';
import { GuideCode } from '@/components/GuideWorkspace';
import { CompatibilityFrame } from '@/app/compatibility/CompatibilityFrame';
import styles from '@/app/compatibility/directory.module.css';
import { harnesses } from '@/lib/compatibility';
import { integrationGuide, integrationGuideIds } from '@/lib/integrationGuides';
import { SITE_ORIGIN, OG_IMAGE, PRIVATE_PREVIEW } from '@/lib/site';

export const dynamicParams = false;
export function generateStaticParams() { return integrationGuideIds.map((id) => ({ id })); }
export async function generateMetadata({ params }: { params: Promise<{ id: string }> }): Promise<Metadata> {
  const { id } = await params;
  const guide = integrationGuide(id);
  if (!guide) return { robots: { index: false, follow: false } };
  const title = `${guide.title} local MCP setup | DocHarvest`;
  const description = `Configuration recipe for connecting ${guide.title} to DocHarvest’s local MCP server. Includes configuration format, scope, limits and removal.`;
  return { title, description, robots: { index: false, follow: !PRIVATE_PREVIEW }, alternates: { canonical: `${SITE_ORIGIN}integrations/${id}/` }, openGraph: { title, description, images: [OG_IMAGE], url: `${SITE_ORIGIN}integrations/${id}/` } };
}
export default async function IntegrationPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const guide = integrationGuide(id);
  const h = harnesses.find((row) => row.id === id);
  if (!guide || !h) notFound();
  return <CompatibilityFrame guide={guide.title}>
    <article className={styles.recipe}>
      <header className={styles.hero}>
        <p className={styles.kicker}>Configuration recipe / {guide.route}</p>
        <h1>{guide.title} with DocHarvest.</h1>
        <p className={styles.lede}>Connect the local documentation library to a client through stdio. The configuration renderer has fixture evidence; no live client-version or OS-specific test result is recorded.</p>
      </header>
      <section><h2>1. Before connecting</h2><p>Install DocHarvest and make sure the executable is available in the environment that will launch the agent. Capture a public docs site to create a local library. <StaticLink href="/outputs/">Inspect the output contract</StaticLink>.</p></section>
      <section><h2>2. Register the server</h2><p><strong>Config scope:</strong> <code>{guide.scope}</code></p><p>{guide.setup}</p><GuideCode label="Configuration preview command" value={guide.preview} /><p>Run the preview first. It does not modify your configuration. The snippet below is a minimal example, not a replacement for your existing file.</p><GuideCode label={`${guide.title} server configuration`} value={guide.config} /><p>{guide.test} <a href="https://github.com/RohannShetty/DocHarvest/blob/master/tests/test_installers.py">Installer test source</a>.</p></section>
      <section><h2>3. Check the connection</h2><p>Restart the client and inspect its MCP tools. Confirm <code>search_docs</code> and <code>read_doc</code> are discoverable. Search for a known term in your captured library, read the matching document, and confirm its source URL. These are checks for your installation, not recorded live results.</p><p>{guide.troubleshooting} <StaticLink href="/mcp/">Read the complete MCP tool reference</StaticLink>.</p></section>
      <section><h2>4. Optional skill</h2><p>DocHarvest bundles a skill that can be copied into a project discovery directory. Confirm the client’s current discovery settings before using the path below; live invocation is not verified.</p><GuideCode label="Install bundled skill" value={`docharvest skill install docharvest -o ${guide.skill}`} /></section>
      <section><h2>5. Remove safely</h2><p>{guide.removal} To remove the copied skill, remove only its docharvest subdirectory. Captured documents remain in your library.</p></section>
      <section><h2>Vendor documentation</h2><p>Use the current native documentation for client-specific security settings, path overrides and the configuration of other surfaces.</p><ul>{h.evidence.map((href) => <li key={href}><a href={href}>{href}</a></li>)}</ul><p><StaticLink href="/compatibility/">Return to the full compatibility directory</StaticLink>.</p></section>
    </article>
  </CompatibilityFrame>;
}
