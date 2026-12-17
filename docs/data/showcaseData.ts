/**
 * Showcase data. Plain copy only.
 *
 * Rules this file obeys:
 *   - counts are the code's own values (`Provider.priority`, MCP registrations)
 *     or derived from a list declared here — never typed twice;
 *   - no invented benchmark, telemetry, or customer number appears anywhere in
 *     this file; measurements come from `docs/lib/stats.ts` (generated) or from
 *     `docs/data/manifest.json` (measured on disk);
 *   - naming is `docharvest` / DocHarvest. `gitbook-dl` survives only as a CLI
 *     alias and is never the name in an instruction.
 */

export interface DocFramework {
  id: string;
  name: string;
  /** Real site the detector handles; the table links to it. */
  sampleUrl: string;
  /** `Provider.priority` from src/docharvest/providers/<id>.py */
  detectionPriority: number;
  /** What the dedicated reader actually does, in one clause. */
  approach: string;
}

export const DOC_FRAMEWORKS: DocFramework[] = [
  {
    id: 'gitbook',
    name: 'GitBook',
    sampleUrl: 'https://docs.openalgo.in',
    detectionPriority: 100,
    approach: 'Discovers pages from /llms.txt, probes <url>.md exports (stripping Agent Instructions boilerplate), and falls back to DOM extraction.',
  },
  {
    id: 'mintlify',
    name: 'Mintlify',
    sampleUrl: 'https://mintlify.com/docs',
    detectionPriority: 90,
    approach: 'Discovers routes via /llms.txt or /sitemap.xml, probes <url>.md endpoints, and falls back to article/main HTML extraction.',
  },
  {
    id: 'docusaurus',
    name: 'Docusaurus',
    sampleUrl: 'https://reactnative.dev/docs/getting-started',
    detectionPriority: 80,
    approach: 'Discovers URLs from /sitemap.xml, probes <url>.md, and extracts theme-doc-markdown or article containers.',
  },
  {
    id: 'nextra',
    name: 'Nextra',
    sampleUrl: 'https://nextra.site/docs',
    detectionPriority: 75,
    approach: 'Discovers pages from /sitemap.xml or /llms.txt, strips Nextra nav/breadcrumb/TOC chrome, and probes <url>.md or nextra-content DOM.',
  },
  {
    id: 'vitepress',
    name: 'VitePress',
    sampleUrl: 'https://vitepress.dev/guide/what-is-vitepress',
    detectionPriority: 72,
    approach: 'Discovers URLs via /sitemap.xml or /llms.txt, probes <url>.md, and strips VPNav/VPSidebar chrome around vp-doc content.',
  },
  {
    id: 'mkdocs',
    name: 'MkDocs',
    sampleUrl: 'https://squidfunk.github.io/mkdocs-material/',
    detectionPriority: 70,
    approach: 'Reads /search/search_index.json (falling back to sitemap or llms.txt), probes <url>.md, and extracts md-content__inner without Material chrome.',
  },
  {
    id: 'readme',
    name: 'ReadMe.io',
    sampleUrl: 'https://docs.readme.com/reference',
    detectionPriority: 65,
    approach: 'Discovers pages from /sitemap.xml or /llms.txt, probes <url>.md, and extracts hub-content or markdown-body without hub chrome.',
  },
  {
    id: 'readthedocs',
    name: 'ReadTheDocs',
    sampleUrl: 'https://docs.readthedocs.io/en/stable/',
    detectionPriority: 60,
    approach: 'Discovers routes via /sitemap.xml and extracts Sphinx div.document or div.body content after stripping sphinxsidebar and breadcrumbs.',
  },
];

/**
 * Client configs documented in the README, in README order.
 * `Connectivity` prints this list; nothing else keeps its own copy.
 */
export const DOC_HARVEST_CLIENTS: string[] = [
  'Claude Code',
  'Claude Desktop',
  'Cursor',
  'Windsurf',
  'VS Code',
  'JetBrains',
  'Zed',
  'Cline',
  'Continue.dev',
  'Kiro',
  'OpenCode',
  'Oh My Pi (omp.sh)',
  'Antigravity / Gemini CLI',
  'OpenAI Codex CLI',
];

/** The three ways an agent or a program can read a captured corpus. */
export const CONNECT_PATHS = [
  {
    id: 'mcp',
    label: 'MCP client',
    title: 'Point an MCP client at the local server',
    detail:
      'docharvest mcp speaks MCP over stdio. Add one entry to the client config; the 12 tools, 2 resource templates, and 2 prompts appear as soon as it connects.',
    language: 'json',
    code: `{
  "mcpServers": {
    "docharvest": {
      "command": "uvx",
      "args": ["docharvest", "mcp"]
    }
  }
}`,
    note: 'The same JSON works across the 14 documented clients; only the config file path changes (or run `docharvest init --client <name>`).',
  },
  {
    id: 'skill',
    label: 'Agent skill',
    title: 'Install the bundled skill instead',
    detail:
      'If the harness reads skill files rather than MCP, write the bundled skill into its directory. The skill documents the same commands.',
    language: 'bash',
    code: 'docharvest skill install docharvest -o .cursor/skills',
    note: 'Available skills are listed by `docharvest skill list`.',
  },
  {
    id: 'files',
    label: 'Files on disk',
    title: 'Read the corpus with no server at all',
    detail:
      'Everything is a plain file under the library root, so a script or a RAG pipeline can read it directly.',
    language: 'python',
    code: `from pathlib import Path

root = Path.home() / ".docharvest" / "docs" / "docs.example.com"
book = (root / "docs.md").read_text(encoding="utf-8")`,
    note: 'The page tree, book, manifest, and search index carry the same content.',
  },
] as const;

export interface FaqItem {
  question: string;
  answer: string;
}

export const FAQ_ITEMS: FaqItem[] = [
  {
    question: 'What does DocHarvest actually do?',
    answer:
      'DocHarvest captures a public documentation website into a structured local directory so people and coding agents can read, search, and cite it offline. Available as a CLI (docharvest capture <url>), desktop GUI (docharvest gui), terminal UI (docharvest tui), and FastMCP server (docharvest mcp), it writes one Markdown file per page under pages/ with five YAML frontmatter fields (source_url, title, crawl_date, content_hash, and site_version), a combined book.md or docs.md handbook, llms.txt and llms-full.txt manifests, an embedded SQLite FTS5 search index (search.db), a semantic concept graph, and semver snapshots under versions/. Optional flags export chunked RAG JSONL (--rag) and pure-Python fpdf2 PDFs (--pdf). Everything stays on your machine under the MIT license.',
  },
  {
    question: 'How is this different from a cloud reader API?',
    answer:
      'Cloud reader and web-scraping APIs charge per page or per token, enforce rate-limited usage quotas, require accounts and API keys, and process documentation on remote third-party servers. DocHarvest is a local-first, MIT-licensed documentation compiler that runs directly on your machine with no account, no API key, no per-page fee, and no upload step. It fetches public documentation pages straight from the source host into ~/.docharvest/docs/<domain>/ or a chosen local folder, normalizes each page with a SHA-256 content_hash, indexes every section locally in SQLite FTS5, and records semver snapshots so you can inspect changes over time with docharvest diff. You keep full ownership of the resulting Markdown, JSONL, and PDF files.',
  },
  {
    question: 'Which sites are supported?',
    answer:
      'DocHarvest includes eight dedicated documentation readers (GitBook, Mintlify, Docusaurus, Nextra, VitePress, MkDocs, ReadMe.io, and ReadTheDocs) ranked by priority in ProviderRegistry. Each reader uses the platform’s own discovery endpoints (such as /llms.txt, /sitemap.xml, or MkDocs search_index.json), probes <url>.md Markdown exports where supported, and strips framework-specific navigation chrome before converting HTML to Markdown. Any other site falls back to the generic crawler, which follows same-domain links inside --scope and --exclude path rules and extracts the main content container. Static and server-rendered documentation works out of the box with no browser runtime; client-rendered JavaScript SPAs use the optional --render flag backed by Playwright.',
  },
  {
    question: 'How do coding agents use the captured docs?',
    answer:
      'Coding agents connect in three ways over the same local corpus. First, docharvest mcp starts a FastMCP server over stdio that exposes 12 tools (download_docs, search_docs, find_docs, read_doc, get_doc, list_domains, list_versions, diff_versions, get_changelog, export_docs, query_doc_graph, and get_related_concepts), 2 resource templates (docs://{domain}/book and docs://{domain}/manifest), and 2 prompts (search_docset and summarize_library) in its default full profile, or 5 core tools under --profile minimal. Second, docharvest init --client <name> generates MCP configuration across 29 supported client specs, with 14 clients documented in the README. Third, docharvest skill install docharvest -o <dir> installs the bundled SKILL.md for skill-reading agents, or scripts can read ~/.docharvest/docs/<domain>/ directly.',
  },
  {
    question: 'Does it send telemetry, or get past logins and CAPTCHAs?',
    answer:
      'No. DocHarvest includes zero telemetry, analytics, crash-reporting, or background update checks, and it never bypasses logins, paywalls, rate-limit gates, or CAPTCHAs. During a capture, outbound HTTP requests go only to the target documentation domain you specify, using unauthenticated requests (or a local headless Playwright browser when --render is explicitly passed for client-rendered JavaScript SPAs). The MCP server and the desktop GUI run strictly on localhost without external network calls of their own. All captures remain subject to the source website’s terms of service and robots rules, so DocHarvest is designed strictly for public documentation that you are permitted to read, mirror, and keep locally.',
  },
];
