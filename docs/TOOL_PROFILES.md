# MCP tool profiles

DocHarvest exposes a complete 12-tool MCP schema by default and offers a smaller, explicit subset for token-constrained clients.
Both profiles use the same local library, capture facade, stdio transport, and zero-telemetry behavior.

## Default: `full`

Start with:

```bash
docharvest mcp
```

`full` is the default, so `docharvest mcp --profile full` selects the same
complete surface explicitly.

The default profile exposes the complete tool surface (`server.json`, the
bundled `SKILL.md`, and the `docharvest setup` installer all advertise these
12 tools):

- `download_docs`
- `search_docs`
- `list_domains`
- `find_docs`
- `read_doc`
- `get_doc`
- `diff_versions`
- `list_versions`
- `export_docs`
- `get_changelog`
- `query_doc_graph`
- `get_related_concepts`

## Explicit: `minimal`

Trim to the core capture and retrieval path for clients that charge for
tool-schema tokens or display every tool to the model:

```bash
docharvest mcp --profile minimal
```

The minimal profile keeps:

- `download_docs`
- `search_docs`
- `list_domains`
- `find_docs`
- `read_doc`

`read_doc` and `search_docs(max_tokens=...)` provide bounded responses; the capture writes `docs.md`, `llms.txt`, and `llms-full.txt`.

Existing client configuration can opt into the trimmed schema by adding
`--profile minimal`, for example:

```json
{
  "mcpServers": {
    "docharvest": {
      "command": "docharvest",
      "args": ["mcp", "--profile", "minimal"]
    }
  }
}
```

Unknown profile names fail closed. The server never guesses a larger schema or enables a tool that was not requested.
