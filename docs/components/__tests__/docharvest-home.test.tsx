import { afterEach, describe, expect, it, vi } from 'vitest';
import { cleanup, render, screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import Page from '../../app/page';
import { ThemeProvider } from '../ThemeProvider';

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

function showHomepage() {
  return render(<ThemeProvider><Page /></ThemeProvider>);
}

describe('DocHarvest homepage', () => {
  it('shows a real captured Markdown excerpt and links to the four existing guides', () => {
    showHomepage();
    const main = screen.getByRole('main');
    expect(within(main).getByRole('heading', { level: 1 })).toHaveTextContent('files your agent can cite');
    expect(within(main).getByLabelText('Captured Markdown excerpt')).toHaveTextContent('source_url: "https://pi.dev/docs/latest/custom-provider"');
    expect(within(main).getByRole('link', { name: 'Open source page' })).toHaveAttribute('href', 'https://pi.dev/docs/latest/custom-provider');
    for (const [title, href] of [
      ['Outputs', '/outputs/'], ['MCP reference', '/mcp/'],
      ['Supported sites', '/platforms/'], ['Local vs. hosted', '/compare/'],
    ]) {
      expect(within(main).getByRole('link', { name: new RegExp(title, 'i') })).toHaveAttribute('href', href);
    }
  });


  it('labels the specimen as historical and distinguishes the capture path from a live run', () => {
    showHomepage();
    expect(screen.getByText('Historical sample')).toBeInTheDocument();
    expect(screen.getByLabelText('Illustrative capture path')).toBeInTheDocument();
    expect(screen.getByText(/Example data, not a live capture/)).toBeInTheDocument();
    expect(screen.getByText(/not a simulated desktop screenshot/)).toBeInTheDocument();
    expect(screen.getByText(/No login, paywall or CAPTCHA bypass/)).toBeInTheDocument();
  });

  it('offers the install flow and returns focus to its opener on Escape', async () => {
    const user = userEvent.setup();
    showHomepage();
    const open = within(screen.getByRole('main')).getByRole('button', { name: 'Install DocHarvest' });
    await user.click(open);
    const dialog = screen.getByRole('dialog', { name: /install docharvest/i });
    const close = within(dialog).getByLabelText('Close');
    expect(close).toHaveFocus();
    await user.keyboard('{Escape}');
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(open).toHaveFocus();
  });

  it('copies the exact command shown for the saved capture', async () => {
    const user = userEvent.setup();
    const copy = vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue();
    showHomepage();
    const button = screen.getByRole('button', { name: 'Copy capture command' });
    await user.click(button);
    expect(copy).toHaveBeenCalledWith('docharvest capture https://pi.dev/docs/latest');
    expect(button).toHaveTextContent('Copied');
  });

  it('supports keyboard navigation between workflow panels', async () => {
    const user = userEvent.setup();
    showHomepage();
    const cli = screen.getByRole('tab', { name: 'CLI' });
    await user.click(cli);
    await user.keyboard('{ArrowRight}');
    const gui = screen.getByRole('tab', { name: 'Desktop GUI' });
    expect(gui).toHaveFocus();
    expect(gui).toHaveAttribute('aria-selected', 'true');
    expect(screen.getByRole('tabpanel', { name: 'Desktop GUI' })).toHaveTextContent('docharvest gui');
  });

  it('shows two genuine product screenshots with accessible descriptions', () => {
    showHomepage();
    const capture = screen.getByRole('img', { name: 'DocHarvest capture workbench showing two saved synthetic pages' });
    const reader = screen.getByRole('img', { name: 'DocHarvest document reader showing source URL and stored content hash' });
    expect(capture.getAttribute('src')).toMatch(/\/assets\/product\/capture-complete\.png$/);
    expect(reader.getAttribute('src')).toMatch(/\/assets\/product\/reader-source\.png$/);
    expect(screen.getByText(/Actual 11.9.0 packaged browser companion/)).toBeInTheDocument();
  });

  it('keeps the original section links addressable', () => {
    const { container } = showHomepage();
    for (const id of [
      'product', 'how-it-works', 'workflows', 'walkthrough', 'outputs',
      'integrations', 'platforms', 'proof', 'guides', 'faq', 'install',
    ]) {
      expect(container.querySelectorAll('#' + id)).toHaveLength(1);
    }
  });
});
