# Glossary

Shared language for this repository. One term per entry, written the way the
team says it, not the way a generic tutorial says it.

DocHarvest (`package: docharvest`) compiles a public documentation site into
local Markdown, a search index, and a concept graph. These are the words that
name that work.

## Core nouns

**Source** — a documentation website the user wants captured, identified by its root URL.

**Domain** — the canonical identity of a captured source, and the key everything on disk is filed under (`~/.docharvest/docs/<domain>/`). Derived by `canonical_domain()`; `domain_to_path_name()` turns it into a Windows-safe directory segment for `host:port` domains. Never the raw URL.

**Provider** — the kind of documentation platform a source runs on: GitBook, Mintlify, Docusaurus, Nextra, VitePress, MkDocs, ReadMe.io, ReadTheDocs, or Generic. Detected automatically by priority; the user never picks one.

**Page** — one unit of documentation content, rendered to exactly one Markdown file.

**Site version** — a version published *by the doc site itself* (`/v1/`, `/v2/`, `/en/latest/`). A source may expose several. Distinct from a snapshot.

**Snapshot** — a local copy of a source kept from a past capture, so versions can be diffed and rolled back. One per capture. A byte-identical re-capture creates no new version.

**Library** — the global corpus at `~/.docharvest/` where every capture is stored and indexed across projects.

**Project-local output** — Markdown written beside the user's code (`./<domain>-docs/`).

## A capture run

**Capture** — one run of the pipeline for one source: crawl → extract → normalize → store → index. `api.capture()` is the only entry point.

**Batch** — several captures run sequentially from a queue. A failed start is reported as a failed item, never counted as a success.

**Output mode** — where a capture lands: `both`, `library`, or `local`. Capturing into a system directory downgrades `both` to `library`.

**Skipped** — pages filtered, excluded, duplicated, or beyond `max_pages`. Counted separately, never reported as failures.

**Warning** — a non-fatal problem carried on the result (a snapshot that failed, an index write that failed). A capture that raises `CaptureError` is a failure; anything less severe is a warning.

**Render** — headless-browser execution of a client-side SPA before extraction (`--render`, Playwright). Off by default.

**Revalidation** — re-fetching with `If-None-Match` / `If-Modified-Since` and resolving a `304` against the stored page tree, so unchanged pages cost no body transfer. Prototype behind `DOCHARVEST_CHANGED_ONLY=1`; the server stays the authority on change.

**Screening** — an additive, flag-first pass over captured docs for prompt-injection phrasing and credential-shaped strings. Reports by default; redaction is opt-in via `DOCHARVEST_SCREEN_REDACT=1`.

## Output artifacts

**Page tree** — per-page `.md` files with frontmatter, mirroring the site's navigation.

**Book file** — one combined `<site>.md` with a table of contents, for single-paste LLM context.

**Manifest (`llms.txt`)** — the standard AI index at the output root describing what was captured and where. `llms-full.txt` is the full-content variant.

**Frontmatter** — the YAML header on every page: source URL, title, crawl date, SHA-256 content hash.

**Exports** — derived artifacts: RAG vector `.jsonl`, PDF handbooks (pure-Python `fpdf2`), and header-scoped split Markdown chunks.

## Scoping

**Path scope** — restrict a crawl to pages under given URL path prefixes (e.g. only `/api/`).

**Exclusions** — URL path patterns skipped even inside the path scope (e.g. forum pages).

## Storage and search

**Domain lock** — a per-domain lockfile that stops two captures writing one domain at once. A lockfile unreferenced for 15 minutes is treated as abandoned.

**Search index** — SQLite FTS5/BM25 over page content, one row per page section, anchored to that page's own source URL.

**Concept graph** — `DocGraph`: nodes for pages, headings, code blocks and endpoints; edges for `contains`, `links`, `references`.

**Rollback** — restoring a historical snapshot as the domain's live `docs.md` book file (with a safety snapshot taken first only when the current `docs.md` differs). Restores `docs.md` and `metadata.json` only; it does not rewrite `pages/` or re-index `search.db`.

## Interfaces

**Facade** — `api.py`, the only public capture interface. Every UI calls it; nothing calls `engine.py` directly.

**CLI** — `docharvest`, with `gitbook-dl` as the legacy alias.

**Desktop GUI** — the PyWebView window wrapping the React studio.

**Capture Studio** — the GUI surface that starts and watches captures.

**Browser GUI** — the same studio served over local HTTP with Server-Sent Events, for machines without a usable webview.

**Confinement** — restricting loopback GUI file reads, file opens, and custom-path exports to `~/.docharvest/`, exact registered export artifacts, and configured TOML paths, while rejecting `..` traversal, filesystem roots, and OS system directories.

**TUI** — the Textual terminal app.

**MCP server** — the FastMCP stdio surface: tools, `docs://` resource templates, and prompts.

**Resource template** — a parameterized MCP URI pattern (`docs://{domain}/book` or `docs://{domain}/manifest`) advertised before a concrete domain is substituted; the concrete resource list remains empty until expanded.

**Profile** — the named set of MCP tools one server process exposes (`minimal` or `full`), chosen to bound schema cost. `full` (12 tools) is the default; `minimal` exposes 5 core tools.

## Overloaded words — read carefully

**Version** means two different things. A *site version* is published by the documentation site; a *snapshot* is created by DocHarvest. Never write "version" alone in a ticket.

**Provider** is the platform, not the site. Two different sources can share one provider.

## Rules

- Prefer these terms in code, tests, tickets, and reviews.
- Add a term when it removes ambiguity, not to decorate.
- If a term changes meaning, update this file in the same change.
