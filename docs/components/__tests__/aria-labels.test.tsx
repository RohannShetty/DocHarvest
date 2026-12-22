import { describe, it, expect, afterEach } from 'vitest';
import { render, screen, cleanup, fireEvent } from '@testing-library/react';

import { Header } from '@/components/Header';
import { Hero } from '@/components/Hero';
import { IndexSheet } from '@/components/IndexSheet';
import { InstallModal } from '@/components/InstallModal';
import { ThemeProvider } from '@/components/ThemeProvider';
import { INDEX_PROVENANCE, INDEX_ROWS } from './sheetFixtures';

const viewport = (window as unknown as {
  happyDOM: { setViewport: (size: { width: number; height: number }) => void };
}).happyDOM;
const initialViewport = { width: window.innerWidth, height: window.innerHeight };

afterEach(() => {
  cleanup();
  viewport.setViewport(initialViewport);
});

const noop = () => {};
const indexData = { provenance: INDEX_PROVENANCE, rows: INDEX_ROWS };

describe('Header aria-labels', () => {
  it('names the theme toggle for the theme it switches to', () => {
    render(
      <ThemeProvider>
        <Header onOpenInstallModal={noop} />
      </ThemeProvider>,
    );
    const themeButton = screen.getByTitle('Switch to Dark Mode');
    expect(themeButton).toHaveAttribute('aria-label', 'Switch to Dark Mode');
    fireEvent.click(themeButton);
    expect(themeButton).toHaveAttribute('aria-label', 'Switch to Light Mode');
    expect(document.documentElement).toHaveClass('dark');
    fireEvent.click(themeButton);
    expect(document.documentElement).not.toHaveClass('dark');
  });

  it('names the section navigation when the mobile disclosure is opened', () => {
    viewport.setViewport({ width: 375, height: 800 });
    render(
      <ThemeProvider>
        <Header onOpenInstallModal={noop} />
      </ThemeProvider>,
    );
    const trigger = screen.getByRole('button', { name: 'Open navigation' });
    expect(trigger).toHaveAttribute('aria-expanded', 'false');
    expect(screen.queryByRole('navigation', { name: 'Sections' })).not.toBeInTheDocument();
    fireEvent.click(trigger);
    const nav = screen.getByRole('navigation', { name: 'Sections' });
    expect(nav).toBeInTheDocument();
    expect(trigger).toHaveAttribute('aria-expanded', 'true');
    expect(trigger).toHaveAttribute('aria-controls', nav.id);
    fireEvent.keyDown(nav, { key: 'Escape' });
    expect(trigger).toHaveAttribute('aria-expanded', 'false');
    expect(trigger).toHaveFocus();
  });

  it('exposes the named section navigation directly on desktop', () => {
    viewport.setViewport({ width: 1440, height: 900 });
    render(
      <ThemeProvider>
        <Header onOpenInstallModal={noop} />
      </ThemeProvider>,
    );
    expect(screen.getByRole('navigation', { name: 'Sections' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Open navigation' })).not.toBeInTheDocument();
  });

  it('names the install action', () => {
    render(
      <ThemeProvider>
        <Header onOpenInstallModal={noop} />
      </ThemeProvider>,
    );
    expect(screen.getByRole('button', { name: 'Install' })).toBeInTheDocument();
  });
});

describe('Hero aria-labels', () => {
  it('labels the copy action for the capture command', () => {
    render(<Hero onOpenInstallModal={noop} indexData={indexData} />);
    expect(screen.getByLabelText('Copy capture command')).toBeInTheDocument();
  });

  it('names the primary action', () => {
    render(<Hero onOpenInstallModal={noop} indexData={indexData} />);
    expect(screen.getByRole('button', { name: 'Install DocHarvest' })).toBeInTheDocument();
  });
});

describe('IndexSheet aria-labels', () => {
  it('labels the filter field', () => {
    render(<IndexSheet rows={INDEX_ROWS} mode="full" provenance={INDEX_PROVENANCE} />);
    expect(screen.getByLabelText('Filter the index')).toBeInTheDocument();
  });

  it('labels the row listbox', () => {
    render(<IndexSheet rows={INDEX_ROWS} mode="specimen" provenance={INDEX_PROVENANCE} />);
    expect(screen.getByRole('listbox', { name: 'Index rows' })).toBeInTheDocument();
  });
});

describe('InstallModal aria-labels', () => {
  it('labels the close control', () => {
    render(<InstallModal isOpen={true} onClose={noop} />);
    const buttons = screen.getAllByRole('button');
    const iconOnly = buttons.find((button) => !button.textContent?.trim());
    expect(iconOnly).toHaveAttribute('aria-label', 'Close');
  });

  it('labels the copy command control', () => {
    render(<InstallModal isOpen={true} onClose={noop} />);
    expect(screen.getByLabelText('Copy install command')).toBeInTheDocument();
  });

  it('names the dialog', () => {
    render(<InstallModal isOpen={true} onClose={noop} />);
    expect(screen.getByRole('dialog', { name: /Install DocHarvest/ })).toBeInTheDocument();
  });
});
