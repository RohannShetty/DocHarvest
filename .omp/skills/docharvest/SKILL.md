---
name: docharvest
description: "Capture public documentation, articles and wikis into local, searchable, LLM-ready markdown through the DocHarvest (docharvest) MCP server. Harness-neutral: the server speaks standard MCP over stdio, so any MCP-capable agent harness — Cursor, Claude Code/Desktop, VS Code, Windsurf, OpenCode, Codex, Oh My Pi — can load this skill, with the `docharvest` CLI as the fallback when the server is not connected. Use when the user asks to download, crawl, or refresh a documentation site; to search, read, or quote docs that must come from the local library instead of the web; to diff or changelog doc versions; or to export docs to markdown, RAG JSONL, llms.txt, or PDF."
metadata:
  argument-hint: "[doc-url | search query]"
---

# DocHarvest

Local documentation harvester exposed over MCP as the `docharvest` server
(tool surface: `download_docs`, `search_docs`, `list_domains`, `find_docs`,
`read_doc`, `get_doc`, `diff_versions`, `list_versions`, `export_docs`,
`get_changelog`, `query_doc_graph`, `get_related_concepts`).

## Before you call anything

1. Prefer `list_domains` / `find_docs` first — the library may already hold the
   docset. Re-capturing a large site is minutes of network work.
2. Domains are bare hosts without `www.` (e.g. `docs.openalgo.in`). Library
   root: `~/.docharvest/docs/<domain>/`.
3. Pass `output_mode="library"` for the searchable library. Its consolidated handbook is `docs.md`. Project-local output uses `book.md`; choose both only when needed.
4. Harness-neutral by design. This skill depends only on standard MCP over
   stdio, so it loads in any MCP-capable agent harness (Cursor, Claude
   Code/Desktop, VS Code, Windsurf, OpenCode, Codex, Oh My Pi). Install a copy
   into the skills directory your harness reads — `docharvest skill install
   docharvest -o <harness-skills-dir>` (`.agents/skills`, `.claude/skills`,
   `.cursor/skills`, `.gemini/skills`, `.github/skills`, `.omp/skills`). The
   written layout is `<dir>/docharvest/SKILL.md`, one level under a `skills/`
   root.
5. If none of the tools above appear in your tool list, the MCP server is not
   connected. Fall back to the CLI (`docharvest capture <url>`,
   `docharvest search "<query>"`, `docharvest list`) and tell the user to
   reload or reconnect the server in their own harness after its MCP config
   file changes (on Oh My Pi that is `/mcp reload` after `./.omp/mcp.json`).

## Workflow

1. `download_docs(url=..., output_mode="library")` captures the named public source in its relevant same-site scope. Known providers use dedicated discovery; other sources use bounded fallback. Report `pages_captured`, `warnings`, `library_path`, `partial`, `pages_failed`, `pages_revalidated`, `pages_retained`, `removed_urls` and actual `report_path`/`partial_path` when present. A report may be absent after zero-page failure or cancellation. First capture retrieves discovered pages; later eligible library captures can revalidate unchanged content. Set `full_refresh=True` (MCP) or CLI `--full-refresh` to bypass DocHarvest reuse. If a partial refresh has a prior verified active snapshot, keep that book and inspect partial output separately. Retry the whole source using original settings; manual failed-only recovery is unavailable. Allow adequate harness timeouts. `max_pages` is an intentionally limited slice.
2. `search_docs(query, domain=..., max_tokens=...)` — cheapest retrieval; BM25
   over sections with `title`/`url`/`snippet`. The approximate response budget
   bounds returned snippets, and punctuation is escaped (e.g. `2.0.2.2`).
   Hits carry the page's real `source_url` plus a section anchor, so they can
   be opened, quoted or re-fetched.
3. `read_doc(domain, topic=...)` or `read_doc(domain, path=...)` — bounded,
   structure-aware section reads; raise `max_tokens` only when the snippet is
   clearly truncated. A topic that names a heading returns that section first;
   `path=` is the exact-page form when the book is unavailable.
4. `query_doc_graph` / `get_related_concepts` — 1-hop neighbourhoods when the
   user asks how concepts connect instead of what a page says. The graph walks
   the whole page tree, so nested pages are included.
5. Versions: `list_versions` -> `diff_versions(domain, v1, v2)` -> `get_changelog`.
   A re-capture of unchanged content keeps the existing version id rather than
   minting a new one.
6. Exports: `export_docs(domain, format="markdown"|"jsonl"|"pdf")`.

Never invent a URL: capture exactly what the user named, and say so when the
library has no matching domain.

Never bypass paywalls, login gates, CAPTCHA, robots restrictions or redirect boundaries. Do not send private or credentialed URLs. Capture may be partial or unavailable; explain what the returned evidence establishes. Captured material retains its source terms.
