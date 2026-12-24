<div align="center">

<img src="assets/logo-icon.svg" alt="DocHarvest Logo" width="96" />

# DocHarvest

### Capture public documentation and articles for your agent or offline library

**CLI + Universal Skill first.** MCP is optional when you need a live tool surface.

| `470 pages` | `76.4 s` | `5 files per capture` |
|---:|---:|---:|
| full OpenAlgo capture, 2026-11-13 | local output | pages/, book.md, llms.txt, llms-full.txt, PDF |

[![Version: 11.9.0](https://img.shields.io/badge/version-11.9.0-22694e?style=flat-square&labelColor=142722)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/license-MIT-566b63?style=flat-square&labelColor=142722)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-566b63?style=flat-square&labelColor=142722)](pyproject.toml)
[![Tests: 1181 passing](https://img.shields.io/badge/tests-1181%20passing%20(2026--12--24)-22694e?style=flat-square&labelColor=142722)](docs/lib/stats.ts)

> Reference measurement, not a guarantee: 470 pages captured from https://docs.openalgo.in in 76.4 seconds on 2026-11-13 (local output). No token-reduction multiple is claimed: a measured comparison found no reduction against the page's visible text. Reproduce the retrieval fixture with `python benchmarks/run.py`; the full method is in `docs/CLAIMS.md`.
```bash
pip install docharvest && docharvest capture https://docs.example.com/
```
<br />

[Product media evidence](docs/MEDIA_MANIFEST.md) · [Desktop GUI guide](docs/GUI_GUIDE.md)

<img src="assets/product/capture-complete.png" alt="DocHarvest 11.9.0 capture workbench showing two saved synthetic pages" width="860" />

*Actual packaged browser companion, using a two-page synthetic fixture. See the [source-linked reader](assets/product/reader-source.png) and [media provenance](docs/MEDIA_MANIFEST.md).*

</div>

---

## ⚡ Overview

DocHarvest captures public documentation, articles and wikis into a local, searchable library. It detects known documentation platforms and uses a generic fallback for other public sites. Capture follows relevant pages on the same site. A single detected article stays a single article.

Check the capture report before treating a capture as complete. Each saved page retains its source URL and SHA-256 content hash.

- ⚡ **Historical capture measurement**: 470 pages from a live portal in 76.4 seconds (2026-11-13). See [the claims ledger](docs/CLAIMS.md) for the scope and limits of this measurement.
- 🎯 **Noise Stripped, Provenance Kept**: Removes boilerplate DOM trees, sidebars, anchor spam and tracking wrappers, and keeps each page's source URL and SHA-256 content hash so a citation can be checked later (`docs/CLAIMS.md`).
- 📐 **OpenSpec SDD Native**: Integrated spec-driven development harnesses and prompt commands (`opsx-*`) across 17 documented agent harness directories.
- 🖥️ **Universal Desktop & Browser GUI**: Pywebview desktop window with a local HTTP/SSE browser fallback.
- 🧠 **Universal Agent Skill (`SKILL.md`)**: Bundled, harness-neutral intelligence that equips 17 documented harness directories (Cursor, Claude Code, Windsurf, Gemini CLI, Oh My Pi, Codex and more) with self-orchestrated harvesting and retrieval workflows via a single install command (`docharvest skill install docharvest -o <dir>`).
- 🔌 **Native FastMCP v2 Server**: 12 tools in the default full profile, with an optional five-tool minimal profile; MCP Resources (`docs://{domain}/book`), and MCP Prompts over stdio.
- 🔒 **Deterministic SHA-256 Provenance**: Every page is stored with an exact SHA-256 content hash in YAML frontmatter for caching, version diffing, and citation verification.

Whether you are feeding 500-page API manuals to **Cursor / Claude Code**, building vector RAG pipelines with **LangChain & LlamaIndex**, reading offline on an airplane, or archiving technical libraries — a successful capture produces a verifiable local document set: clean markdown ready for your agent or your bookshelf.

---

## ⏱️ 30-Second Start

```bash
# 1. Install via pip (FastMCP v2 server & bundled skill included)
pip install docharvest

# 2. Capture a public docs site with optional RAG JSONL and PDF
docharvest capture https://docs.openalgo.in/ --rag --pdf

# 3. Equip your AI agent with the Universal DocHarvest Skill
docharvest skill install docharvest -o .cursor/skills     # or .claude/skills, .agents/skills...
```

No DocHarvest API key or account is required. Capture requests go to the source site. Optional browser rendering requests permitted resources within the selected site. A successful project-local capture writes `pages/`, `book.md`, `llms.txt` and `llms-full.txt`. Requested JSONL and PDF exports are additional outputs. Library mode uses `docs.md` for the consolidated handbook. DocHarvest is MIT-licensed; the captured material retains its source terms. Full install paths (standalone `.exe`, uvx, optional extras) are in [Quick Start](#-quick-start).

---

## 🧩 Eight dedicated providers and a generic fallback

The eight dedicated providers use priority-ordered parsers. The generic fallback handles other public HTML. Provider registration does not guarantee every site or route will capture successfully.

| Provider | Priority | Discovery Method | Clean Content Target |
| :--- | :---: | :--- | :--- |
| **GitBook** | `100` | `.md` endpoint probing, sitemap, space discovery | Native markdown or `.page-inner` / `article` |
| **Mintlify** | `90` | `mintlify.json`, OpenAPI specs, CDN asset anchors | `#content`, `#main-content`, `article` |
| **Docusaurus** | `80` | `sitemap.xml`, `docusaurus.config.js`, sidebars | `article`, `.markdown`, `main .theme-doc-markdown` |
| **Nextra** | `75` | `sitemap.xml`, Next.js app routes, nextra scripts | `main.nextra-content`, `article` |
| **VitePress** | `72` | Sitemap, VitePress theme anchors, route index | `div.vp-doc`, `div.VPContent`, `main.VPDoc` |
| **MkDocs** | `70` | `search/search_index.json`, sitemap | `article.md-content__inner`, `div.md-typeset` |
| **ReadMe.io** | `65` | `sitemap.xml`, `/llms.txt`, developer hub routes | `div.rm-Article`, `div.rm-Markdown`, `#content` |
| **ReadTheDocs** | `60` | Sphinx `sitemap.xml`, `div.sphinxsidebar` | `div.document[role="main"]`, `div.body` |
| **Generic HTML / SPA** | `0` | BFS link crawl, `llms.txt`, `sitemap.xml` | `main`, `article`, `[role="main"]`, `#content` |

> [!TIP]
> **JavaScript-heavy pages:** Install rendering support with `pip install "docharvest[render]" && playwright install chromium`. DocHarvest can try the optional renderer when it detects a client-rendered shell. Use `--render` to request rendering explicitly. Access and scope checks still apply.

---

## 🌟 Key Capabilities

- 🤖 **Cleaned Documentation for LLMs**: Detects known documentation frameworks, probes native Markdown when supported and extracts public page content. See [the claims ledger](docs/CLAIMS.md) for the evidence and limits.
- 📦 **Local Capture Outputs**: A successful capture writes a modular `pages/` tree with SHA-256 YAML frontmatter, a consolidated `book.md` with TOC, `llms.txt`, a full-content `llms-full.txt`, and records for the local search index.
- 🚀 **Export Studio & Local Search**: RAG JSONL for vector databases, pure-Python PDF handbooks (`fpdf2`, zero C-dependencies), and AST markdown chunks — all indexed into embedded SQLite FTS5 BM25 search.
- 🔌 **Native FastMCP v2 Server**: `docharvest mcp` exposes all 12 tools plus 2 resource templates and 2 prompts over stdio (the `full` profile is the default); `docharvest mcp --profile minimal` trims the schema to the core capture/retrieval path. Crash-safe atomic storage and semver snapshot diffing included.

### Capture, refresh and retry

Start with `docharvest capture <url>`. DocHarvest fetches the discovered pages in the selected scope. On later library captures, eligible unchanged pages can reuse verified content after HTTP revalidation.

Use `docharvest capture https://docs.example.com/ --full-refresh` to bypass DocHarvest's conditional reuse. Native Markdown and rendered pages may need a fresh fetch even during incremental capture.

The result records discovered, captured, failed, retained, revalidated and removed pages. Limits and access failures can produce partial results. A nonzero capture attempts to write `capture-report.json`. A zero-page failure, cancellation or report-write failure may leave no report. Inspect the warnings and actual paths.

An incomplete refresh keeps an existing verified active snapshot and stores the incomplete result separately. A first partial capture is labeled partial. Retry the whole source with its original settings. Eligible transient requests retry automatically within bounded limits. Manual retry of only failed pages is not available. Explicit same-scope HTTP 404 or 410 can confirm removal; incomplete discovery cannot.

### Scope and privacy

- Capture public content within the relevant same-site scope. DocHarvest does not bypass login gates, paywalls, CAPTCHA or robots restrictions.
- Access failures, rendering and discovery limits can reduce coverage. DocHarvest is not an internet-scale crawler.
- The app and library run locally. Capture contacts source sites, and optional rendering requests permitted resources within the selected site. No DocHarvest cloud account is required.
- Use the local application on trusted systems. Network destination checks are defense-in-depth, not a complete network sandbox. Do not expose the browser companion to the internet.

---

## 🖥️ Desktop GUI: Document Library & Management

See the [GUI guide](docs/GUI_GUIDE.md) and [current product media status](docs/MEDIA_MANIFEST.md).

The desktop application includes a capture-first workbench, batch queue, searchable Library, reader, diagnostics and exports. Active capture jobs remain available while you move between views. Review the saved output and report from the actual job.

Use **Check source** for preflight information. Open **Advanced pipeline studio** for limits, scope, output destination and other settings. Cancellation asks the worker to stop; it does not forcibly terminate a thread. Retry a source with its original settings when a result is incomplete.

Open **Preferences** to view merged settings and save global or project values. Choose **Use saved defaults** in the workbench to apply them to a new job. Saved changes do not alter an active capture.

```bash
docharvest gui                   # native desktop window
docharvest gui --browser         # local browser companion
```

The browser companion validates local origins and Host headers. It is **not an authenticated network service**: keep it on loopback and do not expose its port publicly. See the [GUI guide](docs/GUI_GUIDE.md) for recovery, configuration, development, and regression-test commands.

---

## 📋 The Five-Part Output Contract

**What a generic crawler hands your LLM** (every page, every time):

```html
<nav class="sidebar">…47 links…</nav>
<div class="cookie-banner">We value your privacy…</div>
<main>
  <h1>OAuth 2.0<a class="anchor" href="#oauth2">¶</a></h1>
  <pre><code><span class="token-keyword">import</span> <span class="token-variable">requests</span>…</code></pre>
</main>
```

**What DocHarvest delivers** — the same page, with cryptographic provenance:

````markdown
---
source_url: https://docs.openalgo.in/v/v2.0/api-reference/oauth
title: "OAuth 2.0 Authentication"
content_hash: "sha256-2fa9ca2a57c4e974f1725657f88f757e25b90adee3e18ef809f65932d283746c"
---

# OAuth 2.0 Authentication

## Request Signature

```python
import requests

response = requests.post(
    "https://api.openalgo.in/oauth/token",
    json={"client_id": "pk_live_..."},
)
```
````

The `content_hash` is the real SHA-256 of the markdown body shown above — paste it into any SHA-256 tool and it verifies.

Every crawl produces the same standardized, deterministic directory structure:

```
~/.docharvest/docs/
└── docs.openalgo.in/
    ├── pages/                     # Modular individual markdown files
    │   ├── 001_quickstart.md
    │   └── 002_api_reference.md
    ├── book.md                    # Consolidated single handbook with hierarchical TOC
    ├── llms.txt                   # Standardized AI discovery manifest
    ├── llms-full.txt              # Full-content manifest with per-page hashes
    ├── exports/
    │   ├── openalgo_rag.jsonl     # Tokenized vector chunks + metadata
    │   └── openalgo_handbook.pdf  # Publication-grade printable PDF (pure Python)
    └── .manifest.json             # Crawl metadata, engine version & cryptographic hashes
```

---

## 🚀 Quick Start

### Option 1: Standalone Executable (Zero Setup)
Download **[`docharvest-windows-latest.exe`](https://github.com/RohannShetty/DocHarvest/releases/latest)** from the latest release:
- **Double-click** to launch the **Desktop GUI Application**.
- Or execute directly in your terminal:
  ```powershell
  .\docharvest-windows-latest.exe crawl https://docs.openalgo.in/ --rag --pdf
  ```

### Option 2: Install via pip / PyPI
```bash
# Standard installation (100% local, zero C-dependencies)
pip install docharvest

# Optional headless browser rendering for dynamic JavaScript SPAs
pip install "docharvest[render]"
playwright install chromium

# MCP server: the FastMCP SDK ships in the base install — nothing extra needed.
# (The [mcp] extra is a backward-compatibility no-op; this line still resolves.)
pip install "docharvest[mcp]"

# Launch desktop GUI:
docharvest --gui

# Or run a CLI crawl:
docharvest capture https://docs.openalgo.in/ --rag --pdf
```

### Option 3: Ultra-Fast One-Liner via uv / uvx
```bash
# Launch GUI instantly without permanent installation:
uvx docharvest --gui

# Or install as a global CLI tool:
uv tool install docharvest
```

---

## 💻 CLI Command Reference

```bash
# Basic Documentation Crawl (aliases: capture, dl, crawl)
# `docharvest capture` is the canonical verb; `crawl` remains as a documented alias.
docharvest capture https://docs.openalgo.in/

# Full Compilation (Markdown + RAG JSONL + llms.txt + PDF Handbook)
docharvest capture https://docs.openalgo.in/ --rag --pdf

# Crawl Dynamic Client-Rendered SPAs (Playwright Headless Browser)
docharvest capture https://omp.sh/docs --render

# Restrict Crawl to Specific Path Prefix & Limit Depth
docharvest capture https://docs.example.com/ --scope /api/ --max-pages 50

# Capture a Local Dev Docs Server (host:port domains are fully supported)
docharvest capture http://localhost:3000/docs --output library

# Full-Text BM25 Search across Harvested Docs
docharvest search "OAuth 2.0 authentication token"

# List Harvested Document Domains in Local Library
docharvest ls

# Show Snapshot History & Diff Versions
docharvest history docs.example.com
docharvest diff docs.example.com v1.0.0 v1.0.1

# Start the default full FastMCP profile over stdio (all 12 tools)
docharvest mcp

# Trim to the core capture/retrieval schema
docharvest mcp --profile minimal

# List / Install the Bundled Agent Skill
docharvest skill list
docharvest skill install docharvest -o .claude/skills

# Launch Desktop GUI Application (native window or browser)
docharvest --gui
docharvest gui --browser zen
```

---

## 🧠 Agent Skills: Universal MCP Skill for Every Agent Harness

The FastMCP server gives an agent **tools**; the bundled **docharvest** skill gives it **reasoning & workflow intelligence**. It teaches LLM agents when and how to call tools without redundant network crawls, how to bound context windows to avoid token bloat, and how to verify cryptographic SHA-256 provenance.

One skill, one `SKILL.md`: the matrix below describes **skill discovery directories**, not MCP server configuration. MCP registration paths are client-specific and are covered by `docharvest init --client <name>` where supported.

### 🌐 Universal Skill Matrix (17 documented environments)

Install the bundled skill into any agent's discovery directory in a single command with `docharvest skill install docharvest -o <target_dir>`:

| Agent / Harness | Skill Target Directory | 1-Command Skill Installation | Trigger / Invocation | Status |
| :--- | :--- | :--- | :--- | :--- |
| **Cursor** | `.cursor/skills` | `docharvest skill install docharvest -o .cursor/skills` | Auto-invoked or `@docharvest` | Current |
| **Claude Code** | `.claude/skills` | `docharvest skill install docharvest -o .claude/skills` | `claude` prompt / `/skill:docharvest` | Current |
| **Claude Desktop** | `~/.claude/skills` | `docharvest skill install docharvest -o ~/.claude/skills` | Natural language queries | Current |
| **Devin Desktop / legacy Windsurf** | `devin/` or `.codeium/skills` | `docharvest skill install docharvest -o <target_dir>` | Client-specific | Verify per client |
| **Oh My Pi (OMP)** | `.omp/skills` | `docharvest skill install docharvest -o .omp/skills` | `/skill:docharvest <query>` | Current |
| **VS Code (Copilot/MCP)** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | Chat agent prompt | Current |
| **Antigravity / Gemini CLI** | `.gemini/skills` | `docharvest skill install docharvest -o .gemini/skills` | CLI skill invocation | Current |
| **GitHub Copilot Workspace** | `.github/skills` | `docharvest skill install docharvest -o .github/skills` | Workspace agent prompt | Unverified |
| **JetBrains AI Assistant** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | AI Assistant prompt | Current |
| **Junie** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | Junie CLI prompt | Current |
| **Zed** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | Context server prompt | Current |
| **Cline** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | Task auto-execution | Current |
| **Continue.dev** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | `@docs` context prompt | Legacy / winding down |
| **Kiro** | `.kiro/skills` | `docharvest skill install docharvest -o .kiro/skills` | Kiro agent runner | Current |
| **OpenCode** | `.opencode/skills` | `docharvest skill install docharvest -o .opencode/skills` | Agent command bar | Current |
| **OpenAI Codex CLI** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | CLI assistant prompt | Current |
| **Universal / Standard Agents** | `.agents/skills` | `docharvest skill install docharvest -o .agents/skills` | Standard discovery loader | Current |

### What the Skill Encodes:

- **Autonomous Two-Stage Lookup**: Instructs the agent to check `list_domains` and `find_docs` first, reusing local cached libraries before triggering network crawls.
- **AST-Aware Token Slicing**: Employs `read_doc(domain, topic=..., max_tokens=4000)` to pull precise sub-headings without splitting code blocks or tables.
- **Topological Traversal**: Uses `query_doc_graph` and `get_related_concepts` to navigate prerequisite concepts and API references across complex documentation hierarchies.
- **Automated Version Audits**: Executes `list_versions`, `diff_versions`, and `get_changelog` to analyze documentation drifts and API updates over time.
- **Graceful CLI Seam**: Transparently falls back to `docharvest capture` and `docharvest search` when running in environments without active MCP server connections.

```bash
# Inspect all bundled skills:
docharvest skill list

# Install into your current workspace root:
docharvest skill install docharvest -o .agents/skills
```

---

## 🔌 AI Agent Integration: Native FastMCP v2 Server

DocHarvest includes a native **FastMCP (Model Context Protocol v2)** server over standard input/output (`stdio`). The default `full` profile exposes all 12 high-level tools, **MCP Resources**, and **MCP Prompts**; `docharvest mcp --profile minimal` trims the schema to the core capture and retrieval path. It is compatible with `mcp<2` and `mcp>=2`. 

> **Zero-Dependency SDK**: The `mcp` SDK ships directly inside the base package. `pip install docharvest` or `uvx docharvest mcp` works out of the box with no extra steps.

Tool profiles are documented in [`docs/TOOL_PROFILES.md`](docs/TOOL_PROFILES.md). Use `full` when an existing workflow needs versioning, exports, changelogs, or graph tools.

**MCP Registry id:** `io.github.RohannShetty/docharvest`

<!-- mcp-name: io.github.RohannShetty/docharvest — ownership token the official MCP registry checks in this README to
     verify ownership of the PyPI package `docharvest`. Do not remove or
     reformat: publishing via mcp-publisher fails without it. -->

### Harness compatibility

The [harness catalog](docs/data/harnesses.json) separates client-specific setup from
discovery-only entries and shared skill paths. It contains 108 client records plus
one shared-path Universal entry, not 109 tested integrations. Its 19 CC Switch and
85 Skillshare source entries overlap. The `init --client` menu has 41 selectable route IDs (30 existing plus 11 additions). These include automatic config writers, client commands, and manual setup instructions. Catalog discovery alone does not install a connection, and the route count does not indicate live verification.

Run `docharvest init --catalog` to print the packaged catalog as JSON without
reading or changing client configuration. The package includes one bundled
`docharvest` skill, shared across documented skill paths.

### All 12 Native MCP Tools

1. `download_docs(url, max_pages=None, workers=8, path_scope=[], exclude_paths=[], site_versions=None, output_mode="both")`
   Captures supported documentation URLs into Markdown, `book.md`, `llms.txt`, and `llms-full.txt`.
2. `search_docs(query, domain=None, limit=10, max_tokens=2000)`
   Full-text search across downloaded documentation via SQLite FTS5 BM25; `max_tokens` bounds total returned snippets.
3. `find_docs(query, limit=10)`
   Resolves library/framework names ("react", "nextjs") to indexed domains in the local library.
4. `read_doc(domain, path=None, topic=None, max_tokens=4000, version=None)`
   Reads a specific page or topic section with AST-safe token bounding — code blocks and tables are never split.
5. `get_doc(domain, version=None)`
   Retrieves the compiled documentation content or preview for a domain.
6. `list_domains()`
   Returns metadata for all harvested documentation portals in local storage.
7. `query_doc_graph(domain, query, limit=10)`
   Queries the semantic entity & concept graph to discover connected API endpoints and sections without reading full files.
8. `get_related_concepts(domain, concept)`
   Returns 1-hop and 2-hop connected concepts and prerequisite sections.
9. `diff_versions(domain, v1, v2)`
   Computes unified diffs and line change statistics between two snapshots.
10. `list_versions(domain)`
    Lists available captured snapshots and timestamps for a domain.
11. `export_docs(domain, format="markdown")`
    Exports documentation into `"markdown"`, `"jsonl"`, or `"rag"` metadata formats.
12. `get_changelog(domain)`
    Auto-generates version changelogs across captured snapshot iterations.

### MCP v2 Resources & Prompts
- **Resources**: `docs://{domain}/book` (full handbook) and `docs://{domain}/manifest` (`llms.txt` index). The same library root also contains `llms-full.txt` for full-content ingestion.
- **Prompts**: `prompt://search-docset` (guided docset synthesis), `prompt://summarize-library` (library overview).

---

### MCP Configuration Snippets (14 Examples · 41 Selectable Init Routes)

#### 1. Claude Code
```bash
claude mcp add docharvest docharvest mcp
```
Or in `~/.claude.json`:
```json
{
  "mcpServers": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp"]
    }
  }
}
```

#### 2. Claude Desktop (`claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "docharvest": {
      "command": "uvx",
      "args": ["docharvest", "mcp"]
    }
  }
}
```

#### 3. Cursor (`.cursor/mcp.json`)
```json
{
  "mcpServers": {
    "docharvest": {
      "command": "python",
      "args": ["-m", "docharvest.mcp"]
    }
  }
}
```

<details>
<summary><strong>11 more client configs — Windsurf · VS Code · JetBrains · Zed · Cline · Continue · Kiro · OpenCode · Oh My Pi · Gemini CLI · Codex CLI</strong></summary>

#### 4. Windsurf (`~/.codeium/windsurf/mcp_config.json`)
```json
{
  "mcpServers": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp"]
    }
  }
}
```

#### 5. VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "docharvest": {
      "type": "stdio",
      "command": "docharvest",
      "args": ["mcp"]
    }
  }
}
```

#### 6. JetBrains AI Assistant / PyCharm / IntelliJ
Configure via **Settings → Tools → Model Context Protocol (MCP)**:
- **Server Name**: `docharvest`
- **Command**: `docharvest`
- **Arguments**: `mcp`

#### 7. Zed (`settings.json`)
```json
{
  "context_servers": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp"]
    }
  }
}
```

#### 8. Cline (`cline_mcp_settings.json`)
```json
{
  "mcpServers": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp"],
      "disabled": false,
      "autoApprove": ["search_docs", "get_doc", "list_domains", "query_doc_graph"]
    }
  }
}
```

#### 9. Continue.dev (`config.json`)
```json
{
  "experimental": {
    "modelContextProtocolServers": [
      {
        "transport": {
          "type": "stdio",
          "command": "docharvest",
          "args": ["mcp"]
        }
      }
    ]
  }
}
```

#### 10. Kiro (`.kiro/settings/mcp.json`)
```json
{
  "mcp": {
    "servers": {
      "docharvest": {
        "command": "docharvest",
        "args": ["mcp"]
      }
    }
  }
}
```

#### 11. OpenCode (`opencode.json`)
```json
{
  "mcp": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp"]
    }
  }
}
```

#### 12. Oh My Pi (`omp.sh`) (`.omp/mcp.json` project · `~/.omp/agent/mcp.json` user)
```json
{
  "$schema": "https://raw.githubusercontent.com/can1357/oh-my-pi/main/packages/coding-agent/src/config/mcp-schema.json",
  "mcpServers": {
    "docharvest": {
      "type": "stdio",
      "command": "uvx",
      "args": ["docharvest", "mcp"],
      "timeout": 0
    }
  }
}
```

`timeout: 0` disables the client-side request timeout. DocHarvest crawls a
documented site at roughly 0.075 s/page, so a full-site capture can exceed a
client's default timeout (OMP defaults to 30 s) and be aborted mid-crawl; set a
positive millisecond value instead if you prefer a hard ceiling, and use
`max_pages` to bound very large sites.

> **Not for Pi (`pi.dev`)**: Pi keeps its MCP configuration elsewhere, which is
> outside OMP's discovery list — use Pi's own configuration file.

#### 13. Antigravity / Gemini CLI (`mcp/docharvest.json`)
```json
{
  "name": "docharvest",
  "command": "docharvest",
  "args": ["mcp"]
}
```

#### 14. OpenAI Codex CLI (`codex_config.json`)
```json
{
  "mcp_servers": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp"]
    }
  }
}
```

</details>

---

## 🐍 Python SDK Example

```python
from docharvest.api import capture, CaptureOptions

# Configure capture options
options = CaptureOptions(
    workers=8,
    output_mode="both",   # "both", "library", or "local"
    render=False,         # set True for dynamic JavaScript SPAs
)

# Execute deterministic capture
result = capture("https://docs.openalgo.in/", options=options)

print(f"Captured {result.pages_captured} pages using provider: {result.provider}")
print(f"Book file: {result.book_file}")
print(f"Manifest:  {result.manifest_file}")
```

---

## 🧪 Test Suite & Quality Benchmarks

DocHarvest runs its Python CI matrix on Windows and Linux (Python 3.10–3.13). macOS is a release-build target:

- **The recorded CI suite has no failures** (dated badge above; skipped tests are tracked separately): engine discovery, BFS crawling, provider extraction, storage safety, DocGraph semantic search, MCP v2 tools, the desktop GUI bridge, and the showcase's own content contracts. Reproduce with `uv run pytest`.
- **Numbers nobody regenerates go stale, so these are generated.** `docs/lib/stats.ts` feeds the showcase, and `node docs/scripts/sync-stats.mjs --run` is the only supported way to change them — the site, this file and the real suite are kept in step, and a run with failures is published as failures rather than rounded away.
- **Coverage**: `uv run pytest --cov=docharvest` (see the CI job for the current figure).
- **Windows CRLF Safe**: All link and boilerplate stripping routines are cross-platform normalized against Windows CRLF and Unix LF linebreaks.

To run the test suite locally:
```bash
uv run pytest --cov=docharvest
```

---

## 👨‍💻 Author & Connect

Created with ❤️ by **Rohan Shetty**.

- 🌐 **Website**: [rohannshetty.github.io/DocHarvest](https://rohannshetty.github.io/DocHarvest/)
- 🐙 **GitHub**: [@RohannShetty](https://github.com/RohannShetty)
- 💼 **LinkedIn**: [linkedin.com/in/rohan-shettyy](https://www.linkedin.com/in/rohan-shettyy/)
- 🐦 **X (Twitter)**: [@rohan__shetty](https://x.com/rohan__shetty)
- 📧 **Email**: [shettyrohan2@gmail.com](mailto:shettyrohan2@gmail.com)

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
