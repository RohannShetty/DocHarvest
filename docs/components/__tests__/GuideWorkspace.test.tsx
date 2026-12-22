import { fireEvent, render, screen, within } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import McpPage, { metadata as mcpMetadata } from '../../app/mcp/page';
import PlatformsPage, { metadata as platformsMetadata } from '../../app/platforms/page';
import OutputsPage, { metadata as outputsMetadata } from '../../app/outputs/page';
import ComparePage, { metadata as compareMetadata } from '../../app/compare/page';

vi.mock('../Header', () => ({ Header: () => null }));
vi.mock('../SiteFooter', () => ({ SiteFooter: () => null }));
vi.mock('../InstallModal', () => ({ InstallModal: () => null }));

describe('product guides', () => {
  it.each([
    ['MCP', 'mcp', McpPage, mcpMetadata],
    ['Platforms', 'platforms', PlatformsPage, platformsMetadata],
    ['Outputs', 'outputs', OutputsPage, outputsMetadata],
    ['Compare', 'compare', ComparePage, compareMetadata],
  ] as const)('preserves the %s URL and links each on-page section', (label, slug, Page, metadata) => {
    render(<Page />);
    const productGuides = screen.getByRole('navigation', { name: 'Product guides' });
    expect(within(productGuides).getByRole('link', { name: 'Compatibility' })).toHaveAttribute('href', expect.stringMatching(/\/compatibility\/$/));
    const active = within(productGuides).getByRole('link', { name: label });
    expect(active).toHaveAttribute('aria-current', 'page');
    expect(active.getAttribute('href')).toMatch(new RegExp(`/${slug}/$`));
    expect(metadata.alternates?.canonical).toBe(`https://rohannshetty.github.io/DocHarvest/${slug}/`);
    const thisPage = screen.getByRole('navigation', { name: 'On this page' });
    for (const link of within(thisPage).getAllByRole('link')) {
      const id = link.getAttribute('href')?.slice(1);
      expect(id && document.getElementById(id)).toBeTruthy();
    }
    expect(screen.getByRole('main')).toContainElement(screen.getByRole('heading', { level: 1 }));
  });

  it('copies the real client config and confirms it', async () => {
    render(<McpPage />);
    fireEvent.click(screen.getByRole('button', { name: 'Copy Example mcpServers JSON (client-specific)' }));
    expect(await screen.findByText('Example mcpServers JSON (client-specific) copied.')).toBeInTheDocument();
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(expect.stringContaining('"mcpServers"'));
  });

  it('retains the full MCP tool table behind a native disclosure', () => {
    render(<McpPage />);
    const disclosure = screen.getByText('Expand the complete tool reference').closest('details');
    expect(disclosure).not.toHaveAttribute('open');
    expect(disclosure?.querySelectorAll('tbody tr')).toHaveLength(12);
  });
});
