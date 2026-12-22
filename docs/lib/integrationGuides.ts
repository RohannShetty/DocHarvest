// Explicit per-client setup recipes; canonical ids and vendor links come from the registry.
export const integrationGuides = {
  codex: {
    title: 'Codex CLI', route: 'codex', scope: '~/.codex/config.toml',
    config: '[mcp_servers.docharvest]\ncommand = "docharvest"\nargs = ["mcp"]',
    setup: 'Codex reads a TOML server table, not the JSON used by many editors. Merge this table into your user configuration, after copying the existing file to a safe location. Check any profile-specific overrides before restarting Codex.',
    preview: 'docharvest init --client codex --dry-run',
    skill: '.agents/skills',
    troubleshooting: 'If Codex cannot launch the local server, use the absolute executable path for command. If a table named mcp_servers.docharvest already exists, inspect it rather than appending a duplicate.',
    removal: 'Remove only the [mcp_servers.docharvest] table (including its keys), then restart Codex.',
    test: 'The installer fixture checks the TOML table and rejects duplicate registrations without explicit force.',
  },
  kilocode: {
    title: 'Kilo Code (CLI and VS Code)', route: 'kilo-code', scope: '~/.config/kilo/kilo.jsonc or project .kilo/kilo.jsonc',
    config: '{\n  "mcp": {\n    "docharvest": {\n      "type": "local",\n      "command": ["docharvest", "mcp"]\n    }\n  }\n}',
    setup: 'Kilo’s native documentation describes a shared local command-array format for its CLI and VS Code extension. Back up the global or project JSONC file and merge only the docharvest member of mcp. Project settings take precedence. In VS Code, use the extension settings (Agent Behaviour, then MCP Servers) to inspect the registration and manage the server. Neither surface has a recorded DocHarvest live test.',
    preview: 'docharvest init --client kilo-code --dry-run',
    skill: '.kilo/skills',
    troubleshooting: 'Use an absolute executable path as the first array item if the CLI cannot start the server. Review the dry-run result before making changes to JSONC settings, especially comments.',
    removal: 'Remove only mcp.docharvest from the Kilo JSONC file and restart the client. Keep other MCP entries and comments intact.',
    test: 'The installer fixture checks the local transport discriminator and command array, without a separate args property.',
  },
  opencode: {
    title: 'OpenCode', route: 'opencode', scope: 'opencode.json (project)',
    config: '{\n  "mcp": {\n    "docharvest": {\n      "type": "local",\n      "command": ["docharvest", "mcp"]\n    }\n  }\n}',
    setup: 'OpenCode accepts local MCP commands in a project configuration. In a trusted project, make a backup before merging the entry into opencode.json. Check your user configuration for another entry with the same name; the project context and config precedence matter.',
    preview: 'docharvest init --client opencode --dry-run',
    skill: '.opencode/skills',
    troubleshooting: 'Check that local process launch is allowed from this workspace and that docharvest is on the client’s PATH. OpenCode uses the command array rather than separate command and args keys.',
    removal: 'Remove the docharvest member under mcp from the project configuration, leaving other entries intact. Restart OpenCode to refresh the available tools.',
    test: 'The OpenCode route uses the same local command-array renderer exercised by the Kilo installer fixture.',
  },
} as const;
export const integrationGuideIds = Object.keys(integrationGuides) as (keyof typeof integrationGuides)[];
export function integrationGuide(id: string) { return Object.hasOwn(integrationGuides, id) ? integrationGuides[id as keyof typeof integrationGuides] : undefined; }

// Concise native setup notes for the CC Switch roster. These are local configuration
// instructions, not additional indexable landing pages or client runtime evidence.
export const quickSetups: Record<string, { instruction: string; command: string; scope: string }> = {
  antigravity: { scope: '~/.gemini/config/mcp_config.json', command: 'docharvest init --client antigravity --dry-run', instruction: 'Inspect the stdio registration under mcpServers. This is the configured Antigravity adapter path; compare it with the MCP settings of your actual IDE/app surface before merging. Do not reuse the Gemini CLI settings file.' },
  claude: { scope: 'Claude Code user configuration (~/.claude.json)', command: 'docharvest init --client claude-code --dry-run', instruction: 'Inspect the mcpServers JSON entry. Choose the intended Claude Code scope and preserve any existing project settings. Claude Desktop uses a different configuration.' },
  codebuddy: { scope: 'Current trusted project', command: 'codebuddy mcp add --scope project docharvest -- docharvest mcp', instruction: 'Run the native CLI registration from your intended project. Review workspace trust and list the registered server using the client’s MCP controls; the DocHarvest route prints this command without running it.' },
  codex: { scope: '~/.codex/config.toml', command: 'docharvest init --client codex --dry-run', instruction: 'Preview a TOML server table; merge only that table into user configuration. Open the detailed setup recipe for the exact keys and removal.' },
  'deepseek-harness': { scope: 'MCP settings for the active profile', command: 'docharvest init --client deepseek-harness', instruction: 'In the intended local DeepSeek Harness profile, add a local stdio server named docharvest, executable docharvest, argument mcp. Confirm profile and permissions; Web and Desktop are distinct. The DocHarvest command prints guidance only.' },
  gemini: { scope: '~/.gemini/settings.json', command: 'docharvest init --client gemini --dry-run', instruction: 'Inspect the mcpServers JSON registration for Gemini CLI. Merge only the named server and check allowed tools in your client’s workspace.' },
  grok: { scope: '~/.grok/config.toml', command: 'docharvest init --client grok --dry-run', instruction: 'Inspect the TOML mcp_servers table for Grok Build CLI. This is not an integration with the Grok chat website or model API.' },
  hermes: { scope: '~/.hermes/config.yaml', command: 'docharvest init --client hermes', instruction: 'Merge docharvest under mcp_servers in YAML with command: docharvest and args: [mcp]. Keep other servers and credentials intact. The CLI route prints the recipe only.' },
  kilocode: { scope: '~/.config/kilo/kilo.jsonc (CLI)', command: 'docharvest init --client kilo-code --dry-run', instruction: 'Inspect the local command-array JSONC entry. For VS Code, merge it into the documented Kilo configuration and check its server status in Agent Behaviour / MCP Servers. Project configuration takes precedence; the extension is not live tested.' },
  'kimi-code': { scope: '.kimi-code/mcp.json in the project', command: 'docharvest init --client kimi-code --dry-run', instruction: 'Preview the mcpServers JSON entry for the intended project. Confirm the active Kimi Code configuration and keep other server entries intact.' },
  'minimax-code': { scope: '.mcp.json in the project', command: 'docharvest init --client minimax-code --dry-run', instruction: 'Use the local-runtime project configuration, not a hosted model endpoint. Review the mcpServers definition before enabling the process in a trusted project.' },
  omp: { scope: '.omp/mcp.json in the project', command: 'docharvest init --client omp --dry-run', instruction: 'Review the Oh My Pi project JSON entry. Its configuration is distinct from native Pi; confirm workspace scope and restart Oh My Pi.' },
  openclaw: { scope: 'Native local MCP registry', command: 'openclaw mcp add docharvest --command docharvest --arg mcp', instruction: 'Use OpenClaw’s MCP registry command in the intended environment. The binary must be available there; DocHarvest prints the native registration command without running it.' },
  opencode: { scope: 'opencode.json in the project', command: 'docharvest init --client opencode --dry-run', instruction: 'Preview a local command array under mcp. Check project override rules, then merge the named entry without replacing the file. OpenCode Go is a separate provider subscription.' },
  pi: { scope: '.pi/mcp.json in the project', command: 'docharvest init --client pi --dry-run', instruction: 'Use a current Pi build with native MCP in a trusted project. Inspect the mcpServers JSON preview; this does not configure Oh My Pi or historical extensions.' },
  qoder: { scope: 'Selected Qoder CLI edition', command: 'qoder mcp add docharvest -- docharvest mcp', instruction: 'Run the native registration only in the intended Qoder edition; other regional edition paths are not established. The DocHarvest route prints this instruction without executing it.' },
  zcode: { scope: 'MCP Services in trusted workspace', command: 'docharvest init --client zcode', instruction: 'Open MCP Services, select local stdio, and add name docharvest, command docharvest, argument mcp. Review trust before enabling. The command prints these instructions only.' },
  'claude-desktop': { scope: 'OS-specific Claude Desktop settings', command: 'docharvest init --client claude-desktop --dry-run', instruction: 'Preview the mcpServers entry in the OS-resolved Claude Desktop configuration. Fully restart the desktop application; hosted Claude connectors cannot directly spawn this local process.' },
  'copilot-cli': { scope: '~/.copilot/mcp-config.json', command: 'docharvest init --client copilot-cli --dry-run', instruction: 'Preview the user MCP configuration for Copilot CLI. Check the allowed tools in the client. VS Code uses a different project configuration.' },
  workbuddy: { scope: 'Local custom MCP connector environment', command: 'docharvest init --client workbuddy', instruction: 'In the custom connector setup, select stdio and enter name docharvest, executable docharvest, argument mcp. This requires a local connector environment where the executable is installed; cloud-only sessions cannot start it. The CLI prints guidance.' },
};
