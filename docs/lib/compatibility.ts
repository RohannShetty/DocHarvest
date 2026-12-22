import registry from '@/data/harnesses.json';

export interface Harness {
  id: string;
  name: string;
  aliases: string[];
  surfaces: string[];
  sources: string[];
  route_ids: string[];
  setup_mode: string;
  status: string;
  native_mcp: string;
  skill_roots: string[];
  skill_path_candidates: string[];
  documented_skill_path: string | null;
  evidence: string[];
  live_docharvest_verified: boolean;
  is_client: boolean;
  native_scope: string | null;
  lifecycle: string;
  known_limits: string[];
}
export const harnesses: Harness[] = registry.harnesses;
export const reviewedDate = registry.reviewed_date;
export const clients = harnesses.filter((item) => item.is_client);
export const statusLabel = (h: Harness) => !h.is_client ? 'Shared skills directory' : h.live_docharvest_verified ? 'Live verified' : h.setup_mode === 'command' ? 'Native CLI recipe' : h.setup_mode === 'connector' ? 'Connector guidance' : h.setup_mode === 'deeplink' ? 'Installer link' : h.status === 'installer' ? 'Installer route' : h.status === 'manual' ? 'Manual reference' : 'Directory entry';
export const transportLabel = (h: Harness) => h.native_mcp === 'stdio-and-remote' ? 'Local stdio + remote (client)' : h.native_mcp === 'stdio' ? 'Local stdio (client)' : 'Not established';
const sourceNames: Record<string, string> = { 'cc-switch': 'CC Switch', skillshare: 'Skillshare', legacy: 'DocHarvest' };
export const sourceLabel = (source: string) => sourceNames[source] ?? source;
export function filterHarnesses(rows: Harness[], query: string, status: string, surface: string, capability: string, source = 'all') {
  const term = query.trim().toLowerCase();
  return rows.filter((h) => {
    const searchable = [h.name, h.id, ...h.aliases, ...h.route_ids, ...h.surfaces].join(' ').toLowerCase();
    return (source === 'all' || h.sources.includes(source)) && (!term || searchable.includes(term)) && (status === 'all' || status === h.status)
      && (surface === 'all' || h.surfaces.includes(surface) || surface === 'unspecified' && !h.surfaces.length)
      && (capability === 'all' || capability === 'mcp' && h.native_mcp !== 'unknown' || capability === 'skill' && !!h.skill_roots.length);
  });
}
