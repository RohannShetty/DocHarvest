import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup } from '@testing-library/react';
import userEvent from '@testing-library/user-event';

import { Connectivity } from '../Connectivity';
import { CONNECT_PATHS, DOC_FRAMEWORKS, DOC_HARVEST_CLIENTS, FAQ_ITEMS } from '../../data/showcaseData';
import { MCP_TOOLS } from '../../data/mcpTools';
import { Hero } from '../Hero';
import { HowItWorks } from '../HowItWorks';
import { InstallModal } from '../InstallModal';
import { ProductWalkthrough } from '../ProductWalkthrough';
import { Proof } from '../Proof';
import { RETRIEVAL_BENCHMARK } from '../../data/benchmark';
import { STATS } from '../../lib/stats';
import { WORKFLOW_PATHS, WorkflowPaths } from '../WorkflowPaths';
import { INDEX_PROVENANCE, INDEX_ROWS } from './sheetFixtures';

afterEach(cleanup);

// ─── WorkflowPaths: the four ways to run a capture ──────────────────────────

describe('WorkflowPaths', () => {
  it('offers one tab per workflow and names the command for the first', () => {
    render(<WorkflowPaths />);
    const tabs = screen.getAllByRole('tab');
    expect(tabs).toHaveLength(WORKFLOW_PATHS.length);
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel')).toHaveTextContent(WORKFLOW_PATHS[0].command);
  });

  it('swaps the panel when another workflow is chosen', async () => {
    const user = userEvent.setup();
    render(<WorkflowPaths />);
    const tabs = screen.getAllByRole('tab');
    await user.click(tabs[2]);
    expect(tabs[2]).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel')).toHaveTextContent(WORKFLOW_PATHS[2].command);
  });

  it('moves left and right through the tabs with the arrow keys', async () => {
    const user = userEvent.setup();
    render(<WorkflowPaths />);
    const tabs = screen.getAllByRole('tab');
    await user.click(tabs[0]);
    await user.keyboard('{ArrowRight}');
    expect(tabs[1]).toHaveAttribute('aria-selected', 'true');
    expect(tabs[1]).toHaveFocus();
    await user.keyboard('{ArrowLeft}');
    expect(tabs[0]).toHaveAttribute('aria-selected', 'true');
  });

  it('renders every tabpanel in static HTML so crawlers index all workflows', () => {
    const { container } = render(<WorkflowPaths />);
    const panels = container.querySelectorAll('[role="tabpanel"]');
    expect(panels).toHaveLength(WORKFLOW_PATHS.length);
    expect(panels[0]).not.toHaveAttribute('hidden');
    for (let i = 1; i < panels.length; i++) {
      expect(panels[i]).toHaveAttribute('hidden');
    }
    for (const path of WORKFLOW_PATHS) {
      expect(container.textContent).toContain(path.command);
    }
  });
});

// ─── Connectivity: three integration routes and the real tool list ──────────

describe('Connectivity', () => {
  it('renders one tab per integration route', () => {
    render(<Connectivity />);
    expect(screen.getAllByRole('tab')).toHaveLength(CONNECT_PATHS.length);
  });

  it('shows the MCP config first and swaps to the files route', async () => {
    const user = userEvent.setup();
    render(<Connectivity />);
    expect(screen.getByRole('tabpanel')).toHaveTextContent('mcpServers');

    await user.click(screen.getAllByRole('tab')[2]);
    expect(screen.getByRole('tabpanel')).toHaveTextContent('Path.home()');
  });

  it('lists every MCP tool the server registers', () => {
    render(<Connectivity />);
    expect(MCP_TOOLS).toHaveLength(12);
    for (const tool of MCP_TOOLS) {
      expect(screen.getAllByText(tool.name).length).toBeGreaterThan(0);
    }
  });

  it('renders all tabpanels in DOM, says resource templates, and surfaces all documented clients', () => {
    const { container } = render(<Connectivity />);
    const panels = container.querySelectorAll('[role="tabpanel"]');
    expect(panels).toHaveLength(CONNECT_PATHS.length);
    expect(panels[0]).not.toHaveAttribute('hidden');
    for (let i = 1; i < panels.length; i++) {
      expect(panels[i]).toHaveAttribute('hidden');
    }
    expect(container.textContent).toContain('2 resource templates');
    expect(container.textContent).not.toMatch(/\b2 resources\b/);
    expect(container.textContent).not.toContain('listed below');
    for (const client of DOC_HARVEST_CLIENTS) {
      expect(container.textContent).toContain(client);
    }
  });
});

// ─── HowItWorks: three steps, each with a command ───────────────────────────

describe('HowItWorks', () => {
  it('renders the three capture steps', () => {
    render(<HowItWorks />);
    expect(screen.getByRole('heading', { level: 2 })).toBeInTheDocument();
    expect(screen.getByText('Capture')).toBeInTheDocument();
    expect(screen.getByText('Compile')).toBeInTheDocument();
    expect(screen.getByText('Use it')).toBeInTheDocument();
  });
});

// ─── Proof: two rerunnable checks ───────────────────────────────────────────

describe('Proof', () => {
  it('states the fixture retrieval result and its dataset', () => {
    render(<Proof />);
    expect(screen.getByText(RETRIEVAL_BENCHMARK.hitAtK.toFixed(2))).toBeInTheDocument();
    expect(screen.getByText(/fixture-v1/)).toBeInTheDocument();
  });

  it('states the repository test count from generated stats', () => {
    render(<Proof />);
    expect(screen.getByText(String(STATS.testsPassing))).toBeInTheDocument();
    expect(screen.getAllByText(new RegExp(STATS.statsUpdated)).length).toBeGreaterThan(0);
  });

  it('names the account requirement honestly', () => {
    render(<Proof />);
    expect(screen.getByText('None')).toBeInTheDocument();
  });
});

// ─── WP-C1 regressions: Hero specimen, Walkthrough, InstallModal, Showcase copy ──

describe('WP-C1 showcase accuracy regressions', () => {
  it('Hero filters across all rows beyond the first 14', async () => {
    const user = userEvent.setup();
    const rows = Array.from({ length: 18 }, (_, i) => ({
      ...INDEX_ROWS[0],
      line: i + 1,
      context: i === 17 ? 'Unique needle in row eighteen for filtering.' : `Filler line ${i + 1}`,
    }));
    render(
      <Hero
        onOpenInstallModal={() => {}}
        indexData={{ provenance: { ...INDEX_PROVENANCE, totalRows: rows.length }, rows }}
      />,
    );

    await user.type(screen.getByRole('combobox'), 'eighteen');
    expect(screen.getAllByRole('option')).toHaveLength(1);
    expect(screen.getByTestId('index-count').textContent).toMatch(/^1 of 18 rows/);
  });

  it('ProductWalkthrough displays dated capture evidence, not outdated application screenshots', () => {
    const { container } = render(<ProductWalkthrough />);
    expect(container.textContent).toContain('Historical capture recorded on 2026-11-13');
    expect(container.textContent).toContain('docharvest capture https://docusaurus.io/docs');
    expect(container.textContent).toContain('book.md');
    expect(container.textContent).toContain('content_hash');
    expect(container.querySelectorAll('img')).toHaveLength(0);
  });

  it('InstallModal Docker tab matches Dockerfile and docharvest capture', async () => {
    const user = userEvent.setup();
    render(<InstallModal isOpen={true} onClose={() => {}} />);
    await user.click(screen.getByRole('tab', { name: 'Docker' }));
    const panelText = screen.getByRole('tabpanel').textContent ?? '';
    expect(panelText).toContain('docker build -t docharvest .');
    expect(panelText).toContain('docharvest capture');
    expect(panelText).not.toContain('rohanshetty/docharvest');
  });

  it('FAQ_ITEMS answers are 80-130 words and DOC_FRAMEWORKS omit stale heuristics', () => {
    for (const item of FAQ_ITEMS) {
      const words = item.answer.trim().split(/\s+/).length;
      expect(words).toBeGreaterThanOrEqual(80);
      expect(words).toBeLessThanOrEqual(130);
      expect(item.answer).not.toMatch(/\b2 resources\b/);
    }
    const approaches = DOC_FRAMEWORKS.map((fw) => fw.approach).join(' ');
    expect(approaches).not.toContain('content API');
    expect(approaches).not.toContain('_meta');
    expect(approaches).not.toContain('mkdocs.yml');
    expect(approaches).not.toContain('_sources');
  });
});
