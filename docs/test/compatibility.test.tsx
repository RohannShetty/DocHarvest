import { describe, expect, it, vi } from 'vitest';
import type { ReactNode } from 'react';
import { fireEvent, render, screen } from '@testing-library/react';
import { Directory } from '@/app/compatibility/Directory';
import { clients, filterHarnesses, harnesses, statusLabel } from '@/lib/compatibility';
import { integrationGuideIds, quickSetups } from '@/lib/integrationGuides';

vi.mock('next/link', () => ({ default: ({ href, children }: { href: string; children: ReactNode }) => <a href={href}>{children}</a> }));

describe('compatibility directory', () => {
  it('distinguishes a shared directory from clients and avoids unsupported live claims', () => {
    expect(clients.some(h => h.id === 'universal')).toBe(false);
    expect(statusLabel(harnesses.find(h => h.id === 'universal')!)).toBe('Shared skills directory');
    expect(clients.filter(h => h.live_docharvest_verified)).toHaveLength(0);
    expect(integrationGuideIds.every(id => harnesses.find(h => h.id === id)?.evidence.length)).toBe(true);
    const roster = filterHarnesses(harnesses, '', 'all', 'all', 'all', 'cc-switch');
    expect(roster).toHaveLength(19);
    expect(roster.every(h => !!quickSetups[h.id])).toBe(true);
    expect(quickSetups.kilocode).toBeDefined();
  });
  it('matches installer identifiers and combines mode and surface filters', () => {
    const kilo = filterHarnesses(harnesses, 'kilo-code', 'installer', 'CLI', 'mcp');
    expect(kilo.map(h => h.id)).toContain('kilocode');
    expect(filterHarnesses(harnesses, 'does-not-exist', 'all', 'all', 'all')).toHaveLength(0);
  });
  it('provides searchable server-renderable rows, accessible status and clear filters', () => {
    const rows = harnesses.filter(h => ['codex', 'universal', 'kilocode'].includes(h.id));
    render(<Directory rows={rows} />);
    const search = screen.getByRole('searchbox', { name: 'Search clients' });
    fireEvent.change(search, { target: { value: 'codex' } });
    expect(screen.getByRole('rowheader', { name: /Codex/ })).toBeInTheDocument();
    expect(screen.queryByRole('rowheader', { name: /Universal/ })).not.toBeInTheDocument();
    fireEvent.change(search, { target: { value: 'does-not-exist' } });
    expect(screen.getByRole('status', { name: 'Directory result count' })).toHaveTextContent('0 of');
    fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }));
    expect(screen.getByRole('status', { name: 'Directory result count' })).toHaveTextContent(`${rows.length} of ${rows.length}`);
  }, 30000);
});
