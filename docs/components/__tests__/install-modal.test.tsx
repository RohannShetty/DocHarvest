import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { useState } from 'react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { InstallModal } from '../InstallModal';

function Fixture() {
  const [open, setOpen] = useState(false);
  return <><button onClick={() => setOpen(true)}>Open installer</button>
    <InstallModal isOpen={open} onClose={() => setOpen(false)} />
    <button>Other page action</button></>;
}

afterEach(() => { cleanup(); vi.restoreAllMocks(); });

describe('installation dialog', () => {
  it('focuses the dialog, wraps tab navigation and returns focus on Escape', () => {
    render(<Fixture />);
    const opener = screen.getByRole('button', { name: 'Open installer' });
    opener.focus();
    fireEvent.click(opener);
    const [first, last] = screen.getAllByRole('button', { name: 'Close' });
    expect(first).toHaveFocus();
    fireEvent.keyDown(first, { key: 'Tab', shiftKey: true });
    expect(last).toHaveFocus();
    fireEvent.keyDown(last, { key: 'Tab' });
    expect(first).toHaveFocus();
    expect(screen.getAllByRole('tab').filter(tab => tab.tabIndex === 0)).toHaveLength(1);
    fireEvent.keyDown(first, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
    expect(opener).toHaveFocus();
  });

  it('does not report a successful copy until clipboard resolves', async () => {
    let complete: () => void = () => {};
    vi.spyOn(navigator.clipboard, 'writeText').mockImplementation(() => new Promise<void>(resolve => { complete = resolve; }));
    render(<InstallModal isOpen onClose={() => {}} />);
    fireEvent.click(screen.getByRole('button', { name: 'Copy install command' }));
    expect(screen.getByRole('status')).toBeEmptyDOMElement();
    complete();
    await waitFor(() => expect(screen.getByRole('status')).toHaveTextContent('Windows command copied'));
  });

  it('reports rejected clipboard access accurately', async () => {
    vi.spyOn(navigator.clipboard, 'writeText').mockRejectedValueOnce(new Error('Denied'));
    render(<InstallModal isOpen onClose={() => {}} />);
    fireEvent.click(screen.getByRole('button', { name: 'Copy install command' }));
    expect(await screen.findByText('Could not copy. Select and copy the command manually.')).toBeVisible();
    expect(screen.queryByText('Windows command copied')).not.toBeInTheDocument();
  });
});
