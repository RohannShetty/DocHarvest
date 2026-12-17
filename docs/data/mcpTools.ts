/**
 * The MCP surface, mirrored from `src/docharvest/mcp/server.py` and
 * `src/docharvest/tool_profiles.py`.
 *
 * Twelve `@mcp.tool` registrations (`full` default profile = 12,
 * `minimal` profile = 5), two resource templates, two prompts. This list is
 * the only place the showcase counts them, so the section copy and the table
 * cannot disagree.
 */

export interface McpTool {
  name: string;
  /** Which profile exposes this tool (`minimal` tools are also in `full`). */
  profile: 'minimal' | 'full';
  /** Parameter signature from `src/docharvest/mcp/server.py`. */
  params: string;
  /** One line, plain verbs — what an agent gets back. */
  summary: string;
  /** Structured return shape from `src/docharvest/mcp/server.py`. */
  returns: string;
}

export const MCP_TOOLS: McpTool[] = [
  {
    name: 'download_docs',
    profile: 'minimal',
    params: 'url, max_pages?, workers=8, path_scope?, exclude_paths?, site_versions?, output_mode="both"',
    summary: 'Capture a documentation site into the local library.',
    returns: 'Summary dict with provider, pages_captured, skipped, warnings, site_versions_found, and output paths.',
  },
  {
    name: 'search_docs',
    profile: 'minimal',
    params: 'query, domain?, limit=10, max_tokens=2000',
    summary: 'Search captured pages with SQLite FTS5; returns ranked hits with source paths.',
    returns: 'List of ranked section dicts (title, url, snippet, domain, rank) bounded by max_tokens.',
  },
  {
    name: 'find_docs',
    profile: 'minimal',
    params: 'query, limit=10',
    summary: 'Find a captured library by name, topic, or partial URL.',
    returns: 'List of matching domain metadata dicts (domain, url, title, provider, pages, last_crawled).',
  },
  {
    name: 'read_doc',
    profile: 'minimal',
    params: 'domain, path?, topic?, max_tokens=4000, version?',
    summary: 'Read one page or heading-scoped section by path.',
    returns: 'Dict with domain, path/topic, found status, token_estimate, and AST-safe bounded Markdown content.',
  },
  {
    name: 'get_doc',
    profile: 'full',
    params: 'domain, version?',
    summary: 'Read the combined book for a domain, optionally at a snapshot.',
    returns: 'Dict with domain, version, total length, and a 2,000-character book preview.',
  },
  {
    name: 'list_domains',
    profile: 'minimal',
    params: '(none)',
    summary: 'List every domain in the library with page counts.',
    returns: 'List of stored domain metadata dicts with storage verified on disk.',
  },
  {
    name: 'list_versions',
    profile: 'full',
    params: 'domain',
    summary: 'List the snapshots recorded for a domain.',
    returns: 'List of semver snapshot dicts (version, timestamp, pages, size, is_latest).',
  },
  {
    name: 'diff_versions',
    profile: 'full',
    params: 'domain, v1, v2',
    summary: 'Unified diff between two snapshots.',
    returns: 'Dict with domain, v1, v2, unified diff text, added_lines, and removed_lines.',
  },
  {
    name: 'get_changelog',
    profile: 'full',
    params: 'domain',
    summary: 'Changelog assembled from the domain\u2019s version diffs.',
    returns: 'Dict with domain, consecutive snapshot diff entries, and total_versions.',
  },
  {
    name: 'export_docs',
    profile: 'full',
    params: 'domain, format="markdown"',
    summary: 'Export Markdown, a RAG JSONL, or a PDF handbook.',
    returns: 'Dict with export path (or RAG preview), format ("markdown", "jsonl", "rag", or "pdf"), and length.',
  },
  {
    name: 'query_doc_graph',
    profile: 'full',
    params: 'domain, query, limit=10',
    summary: 'Query the concept graph built from headings, code, and endpoints.',
    returns: 'Dict with domain, match count, and matching nodes with 1-hop connected neighbors.',
  },
  {
    name: 'get_related_concepts',
    profile: 'full',
    params: 'domain, concept',
    summary: 'Concepts connected to one graph node.',
    returns: 'Dict with primary graph node matches and connected concept edges.',
  },
];

export const MCP_RESOURCES: { uri: string; summary: string }[] = [
  { uri: 'docs://{domain}/book', summary: 'The combined Markdown book as a resource template.' },
  { uri: 'docs://{domain}/manifest', summary: 'The llms.txt manifest as a resource template.' },
];

export const MCP_PROMPTS: { name: string; params: string; summary: string }[] = [
  {
    name: 'search_docset',
    params: 'domain, query',
    summary: 'Ask a captured docset a question, with retrieval steps inlined.',
  },
  {
    name: 'summarize_library',
    params: '(none)',
    summary: 'Summarize what the library holds before answering.',
  },
];
