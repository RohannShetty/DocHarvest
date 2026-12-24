'use client';

import { StaticLink } from '@/components/StaticLink';
import { Fragment, useState } from 'react';
import { filterHarnesses, sourceLabel, statusLabel, transportLabel, type Harness } from '@/lib/compatibility';
import { integrationGuide, quickSetups } from '@/lib/integrationGuides';
import { GuideCode } from '@/components/GuideWorkspace';
import styles from './directory.module.css';

export function Directory({ rows }: { rows: Harness[] }) {
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('all');
  const [surface, setSurface] = useState('all');
  const [capability, setCapability] = useState('all');
  const [source, setSource] = useState('all');
  const surfaces = [...new Set(rows.flatMap((row) => row.surfaces))].sort();
  const visible = filterHarnesses(rows, query, status, surface, capability, source);
  const clear = () => { setQuery(''); setStatus('all'); setSurface('all'); setCapability('all'); setSource('all'); };
  return <section aria-labelledby="directory-title">
    <h2 id="directory-title">Find your client</h2>
    <div className={styles.filters} role="group" aria-label="Filter compatibility directory">
      <label>Search clients<input type="search" placeholder="e.g. Kilo, Pi or Codex" value={query} onChange={(e) => setQuery(e.target.value)} /></label>
      <label>Setup evidence<select value={status} onChange={(e) => setStatus(e.target.value)}>
        <option value="all">All evidence</option><option value="installer">Installer routes</option><option value="manual">Manual references</option><option value="discovery">Directory entries</option>
      </select></label>
      <label>Client surface<select value={surface} onChange={(e) => setSurface(e.target.value)}>
        <option value="all">All surfaces</option>{surfaces.map((name) => <option key={name}>{name}</option>)}<option value="unspecified">Unspecified</option>
      </select></label>
      <label>Documented mode<select value={capability} onChange={(e) => setCapability(e.target.value)}>
        <option value="all">All modes</option><option value="mcp">Native MCP documented</option><option value="skill">Skill root documented</option>
      </select></label>
      <label>Inventory source<select value={source} onChange={(e) => setSource(e.target.value)}><option value="all">All sources</option><option value="cc-switch">CC Switch</option><option value="skillshare">Skillshare</option><option value="legacy">DocHarvest routes</option></select></label>
    </div>
    <div className={styles.resultBar}><p role="status" aria-label="Directory result count">{visible.length} of {rows.length} directory entries</p><button type="button" onClick={clear}>Clear filters</button></div>
    {visible.length === 0 ? <p className={styles.empty}>No matches. Try a different name or clear the filters.</p> : <div className={styles.tableWrap} role="region" aria-label="Compatibility results, scroll horizontally if needed" tabIndex={0}>
      <table className={styles.table}>
        <caption>Client compatibility evidence</caption>
        <thead><tr><th scope="col">Client / provenance</th><th scope="col">Setup evidence</th><th scope="col">Native MCP</th><th scope="col">Skills</th><th scope="col">References</th></tr></thead>
        <tbody>{visible.map(h => <Fragment key={h.id}><tr>
          <th scope="row"><span>{h.name}</span><small>{[...h.surfaces, ...h.sources.map(sourceLabel)].join(' · ') || 'Unspecified'}</small>{h.aliases.length > 0 && <small>Aliases: {h.aliases.join(', ')}</small>}</th>
          <td><span className={styles.badge} data-status={h.status}>{statusLabel(h)}</span><small>{h.route_ids.length ? h.route_ids.join(', ') : 'No installer ID'}</small><small>{h.is_client ? h.live_docharvest_verified ? 'Live test recorded' : 'Live client not verified' : 'Not a client'}</small>{h.lifecycle === 'legacy' && <small>Legacy client</small>}{!quickSetups[h.id] && h.known_limits.map(limit => <small key={limit}>{limit}</small>)}</td>
          <td>{transportLabel(h)}{h.native_scope && <small>{h.native_scope}</small>}</td>
          <td>{h.skill_roots.length ? h.skill_roots.map(root => <code key={root}>{root}</code>) : h.documented_skill_path ? <><code>{h.documented_skill_path}</code><small>Product guidance only</small></> : h.skill_path_candidates.length ? <details><summary>Unverified paths</summary>{h.skill_path_candidates.map(root => <code key={root}>{root}</code>)}<small>Discovery inventory only</small></details> : 'Not established'}</td>
          <td>{integrationGuide(h.id) && <StaticLink className={styles.guideLink} href={`/integrations/${h.id}/`}>Setup recipe</StaticLink>}{h.evidence.map((href, i) => <a key={href} href={href}>Vendor reference {h.evidence.length > 1 ? i + 1 : ''}</a>)}{!h.evidence.length && <small>No vendor reference recorded</small>}</td>
        </tr>{quickSetups[h.id] && <tr className={styles.recipeRow}><td colSpan={5}><details className={styles.quick}><summary>{h.name}: local setup</summary><p><strong>Scope:</strong> {quickSetups[h.id].scope}</p><p>{quickSetups[h.id].instruction}</p><GuideCode label={`${h.name} setup command`} value={quickSetups[h.id].command} /><p>Restart the client and check for search_docs and read_doc; verify against a known local capture. Remove only the named server registration to disconnect.</p>{h.known_limits.map(limit => <p key={limit}>{limit}</p>)}</details></td></tr>}</Fragment>)}</tbody>
      </table>
    </div>}
  </section>;
}
