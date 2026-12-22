import type { Metadata } from 'next';
import React from 'react';
import { GuideCode, GuideWorkspace } from '@/components/GuideWorkspace';
import styles from '@/components/GuideWorkspace.module.css';
import { MCP_PROMPTS, MCP_RESOURCES, MCP_TOOLS } from '@/data/mcpTools';
import { CONNECT_PATHS } from '@/data/showcaseData';
import { LLMS_URL, OG_IMAGE, SITE_ORIGIN } from '@/lib/site';
import { PRODUCT_FACTS } from '@/lib/stats';

const PAGE_URL = `${SITE_ORIGIN}mcp/`;

export const metadata: Metadata = {
  title: 'DocHarvest MCP Server — 12 Stdio Tools, Resources & Prompts',
  description:
    'FastMCP v2 stdio server reference for DocHarvest: 12 tools in the default full profile, 5 core tools in --profile minimal, 2 resource templates, 2 prompts, and client-specific configuration routes.',
  alternates: {
    canonical: PAGE_URL,
    types: { 'text/plain': LLMS_URL },
  },
  openGraph: {
    locale: 'en_US',
    title: 'DocHarvest MCP Server — 12 Stdio Tools, Resources & Prompts',
    description:
      'Connect Cursor, Claude Code, Windsurf, VS Code, Zed, and other MCP clients to a local documentation corpus over stdio.',
    url: PAGE_URL,
    siteName: 'DocHarvest',
    type: 'article',
    images: [OG_IMAGE],
  },
  twitter: {
    card: 'summary_large_image',
    title: 'DocHarvest MCP Server — 12 Stdio Tools, Resources & Prompts',
    description:
      '12 stdio tools, 2 resource templates, and 2 prompts over local documentation stored under ~/.docharvest.',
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
      name: 'MCP Server',
      item: PAGE_URL,
    },
  ],
};

const MINIMAL_COUNT = MCP_TOOLS.filter((tool) => tool.profile === 'minimal').length;

export default function McpPage() {
  const mcpConnect = CONNECT_PATHS[0];

  return (
    <GuideWorkspace currentPath="/mcp/" breadcrumbLabel="MCP server">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(BREADCRUMB_LD) }}
      />

      <section id="mcp-overview" className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <p className="sheet-label text-match">Agent setup · Model Context Protocol</p>
          <h1 className="sheet-display mt-4 max-w-[18ch] text-ink">
            Connect your agent to local docs.
          </h1>
          <p className="mt-4 max-w-[55ch] text-xl font-semibold text-ink">Choose a profile, connect a client, then look up a tool.</p>
          <p className="sheet-body mt-5 max-w-[64ch] text-lg">
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">
              docharvest mcp
            </code>{' '}
            runs a FastMCP v2 server over stdio against the corpus under{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">
              {PRODUCT_FACTS.libraryRoot}
            </code>
            . The default <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">full</code>{' '}
            profile registers all {MCP_TOOLS.length} tools, {MCP_RESOURCES.length} resource
            templates, and {MCP_PROMPTS.length} prompts; passing{' '}
            <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.9em] text-ink">
              --profile minimal
            </code>{' '}
            trims startup schema size to the {MINIMAL_COUNT} core capture and retrieval tools.
          </p>


          <div className={styles.quick}>
            <div><strong><a href="#connect">Connect a client</a></strong><span>Use the stdio config or generate it with the CLI.</span></div>
            <div><strong><a href="#tool-reference">Look up a tool</a></strong><span>Check names, arguments, and return values.</span></div>
          </div>
          <div className="mt-8 grid gap-px border border-rule-strong bg-rule-strong sm:grid-cols-4">
            <div className="border-t border-rule py-4">
              <p className="sheet-label text-ink-3">Full profile (default)</p>
              <p className="sheet-num mt-2 text-2xl font-semibold text-match">{MCP_TOOLS.length} tools</p>
            </div>
            <div className="border-t border-rule py-4">
              <p className="sheet-label text-ink-3">Minimal profile</p>
              <p className="sheet-num mt-2 text-2xl font-semibold text-ink">{MINIMAL_COUNT} tools</p>
            </div>
            <div className="border-t border-rule py-4">
              <p className="sheet-label text-ink-3">Resource templates</p>
              <p className="sheet-num mt-2 text-2xl font-semibold text-ink">
                {PRODUCT_FACTS.mcpResources} URIs
              </p>
            </div>
            <div className="border-t border-rule py-4">
              <p className="sheet-label text-ink-3">Prompts</p>
              <p className="sheet-num mt-2 text-2xl font-semibold text-ink">
                {PRODUCT_FACTS.mcpPrompts} prompts
              </p>
            </div>
          </div>
        </div>
      </section>

      <section id="connect" className="border-b border-rule">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <div className="grid gap-10 lg:grid-cols-2 lg:gap-14">
            <div>
              <p className="sheet-label text-match">Client setup</p>
              <h2 className="sheet-head mt-3 text-ink">One config or one command</h2>
              <p className="sheet-body mt-4">
                {mcpConnect.detail} Preview an installer route with{' '}
                <code className="bg-bond-2 px-1.5 py-0.5 font-mono text-[0.85em] text-ink">docharvest setup --client &lt;name&gt;</code>.
                Add <code>--apply</code> only when ready to write the configuration. For workspace setup, preview with{' '}
                <code>docharvest init --client &lt;name&gt; --dry-run</code>. An agent that reads skills can use{' '}
                <code>docharvest skill install docharvest -o &lt;dir&gt;</code>.
              </p>
              <GuideCode label="Example mcpServers JSON (client-specific)" value={mcpConnect.code} />
              <p className="sheet-body mt-6">
                Formats, paths, and evidence differ across clients.{' '}
                <a className="font-semibold text-match underline underline-offset-4" href={`${process.env.NEXT_PUBLIC_BASE_PATH ?? ''}/compatibility/`}>Find your client in the compatibility directory.</a>
              </p>
            </div>
            <div id="resources" className="scroll-mt-28">
              <p className="sheet-label text-match">Resources &amp; prompts</p>
              <h2 className="sheet-head mt-3 text-ink">Resource templates and prompts</h2>
              <div className="mt-6 divide-y divide-rule border-y border-rule-strong">
                {MCP_RESOURCES.map((resource) => (
                  <div key={resource.uri} className="py-4">
                    <p className="font-mono text-sm font-semibold text-match">{resource.uri}</p>
                    <p className="sheet-body mt-1 text-sm">{resource.summary}</p>
                  </div>
                ))}
                {MCP_PROMPTS.map((prompt) => (
                  <div key={prompt.name} className="py-4">
                    <p className="font-mono text-sm font-semibold text-ink">
                      {prompt.name}({prompt.params})
                    </p>
                    <p className="sheet-body mt-1 text-sm">{prompt.summary}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="tool-reference" className="border-b border-rule bg-bond-2">
        <div className="mx-auto w-full max-w-[1200px] px-5 py-14 sm:px-8 sm:py-20">
          <div className="max-w-[62ch]">
            <p className="sheet-label text-match">Registered tools</p>
            <h2 className="sheet-head mt-3 text-ink">Every tool in src/docharvest/mcp/server.py</h2>
            <p className="sheet-body mt-4">
              Search and read operations query local SQLite FTS5 and disk files directly without
              outbound network calls. Only{' '}
              <code className="bg-bond px-1.5 py-0.5 font-mono text-[0.85em] text-ink">
                download_docs
              </code>{' '}
              fetches public source URLs. Optional browser rendering can also contact linked third-party resources.
            </p>
          </div>

          <details className={styles.disclosure}>
            <summary>Expand the complete tool reference</summary>
            <div className={styles.tableScroll} role="region" aria-label="MCP tools and parameters" tabIndex={0}>
              <table className="w-full min-w-[780px] border-collapse text-left">
                <caption className="sr-only">DocHarvest FastMCP tool surface</caption>
                <thead>
                  <tr className="border-b border-rule-strong">
                    <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Tool</th>
                    <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Profile</th>
                    <th scope="col" className="sheet-label py-4 pr-4 text-ink-3">Parameters</th>
                    <th scope="col" className="sheet-label py-4 text-ink-3">Behavior &amp; return value</th>
                  </tr>
                </thead>
                <tbody>
                  {MCP_TOOLS.map((tool) => (
                    <tr key={tool.name} className="border-b border-rule last:border-b-0">
                      <th scope="row" className="py-4 pr-4 align-top font-mono text-sm font-semibold text-match">
                        {tool.name}
                      </th>
                      <td className="py-4 pr-4 align-top font-mono text-xs text-ink-2">
                        {tool.profile === 'minimal' ? 'minimal + full' : 'full'}
                      </td>
                      <td className="py-4 pr-4 align-top font-mono text-xs leading-relaxed text-ink">
                        {tool.params}
                      </td>
                      <td className="sheet-body py-4 align-top text-sm">
                        <span className="text-ink">{tool.summary}</span>{' '}
                        <span className="text-ink-2">{tool.returns}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </div>
      </section>
    </GuideWorkspace>
  );
}
