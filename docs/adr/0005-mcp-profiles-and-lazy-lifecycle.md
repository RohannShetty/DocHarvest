# 0005 — MCP tool profiles and lazy server lifecycle

- Status: Accepted
- Date: 2026-12-17

## Context

`docharvest mcp` exposes 12 tools, 2 resource templates (`docs://{domain}/book`, `docs://{domain}/manifest`), and 2 prompts (`search_docset`, `summarize_library`) over stdio via FastMCP.

Two tensions emerged as the MCP surface grew:

- Clients with small tool-schema budgets only need core capture and retrieval (`download_docs`, `search_docs`, `list_domains`, `find_docs`, `read_doc`), while `server.json`, `SKILL.md`, and full-featured clients expect all 12 tools by default.
- Instantiating `StorageManager`, `VersionManager`, and `SearchIndex` at `docharvest.mcp.server` import time touched `~/.docharvest` and opened SQLite WAL files during module import, breaking read-only sandboxes and import-safety checks. Running synchronous captures or SQLite reads directly on the async event loop would also block FastMCP request handling.

## Decision

Separate profile definitions from lazy server construction and blocking I/O:

- **Named profiles (`src/docharvest/tool_profiles.py`):** Define `ToolProfile`, `MINIMAL_TOOLS` (5 core tools), and `FULL_TOOLS` (all 12 tools) in `PROFILES`. `get_profile(name)` raises `ValueError` on unknown profile names instead of guessing.
- **Per-process registration (`mcp/server.py:main()`):** `main(profile="full")` builds a fresh `profile_server = FastMCP(...)`, attaches only `selected.enabled_tools`, and attaches both resource templates (`get_book_resource`, `get_manifest_resource`) and both prompts (`search_docset`, `summarize_library`) to `profile_server` without mutating the module-level `mcp` object.
- **Lazy singletons (`_get_storage`, `_get_versioning`, `_get_search`):** `_storage`, `_versioning`, and `_search` start as `_UNSET` and initialize on first use under `_init_lock`, while continuing to respect test monkeypatching of those module globals (including `None`).
- **Async bridge and error envelopes:** Async tool and resource handlers dispatch blocking facade, storage, versioning, search, and graph calls via `asyncio.to_thread()`, catch tool failures, and return `{"error": str(exc)}` dictionaries so individual tool errors do not drop the stdio transport.

## Consequences

- Importing `docharvest.mcp.server` performs zero filesystem or SQLite I/O.
- `docharvest mcp` defaults to `full` (matching `server.json` `toolCount: 12`), while `docharvest mcp --profile minimal` bounds startup schema cost to 5 tools.
- Both profiles serve the two `docs://` resource templates and both prompts.
- New MCP tools must be added to `tool_profiles.py`, offload blocking work via `asyncio.to_thread()`, and obtain storage/search/versioning through the lazy getters rather than top-level instantiation.
