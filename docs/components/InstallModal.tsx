'use client';

import React, { useEffect, useRef, useState } from 'react';
import { Copy, Download, X, Check } from 'lucide-react';
import { WindowsIcon, LinuxIcon, PythonIcon, DockerIcon } from './Icons';
import { VERSION, DOWNLOAD_URLS } from '../lib/version';

/**
 * The install panel — one ruled sheet, four tabs, no sizes it cannot measure.
 */

interface InstallModalProps {
  isOpen: boolean;
  onClose: () => void;
}

type InstallOption = {
  id: string;
  title: string;
  Icon: React.ComponentType<{ className?: string }>;
  command: string;
  ctaUrl: string;
  ctaLabel: string;
};

const INSTALL_OPTIONS: InstallOption[] = [
  {
    id: 'windows',
    title: 'Windows',
    Icon: WindowsIcon,
    command: `# Direct executable (zero Python install needed)\ncurl -LO ${DOWNLOAD_URLS.windows}\n.\\docharvest-windows-latest.exe --gui`,
    ctaUrl: DOWNLOAD_URLS.windows,
    ctaLabel: 'Download for Windows',
  },
  {
    id: 'pip',
    title: 'pip',
    Icon: PythonIcon,
    command:
      'pip install docharvest\n\n# Run GUI:\ndocharvest --gui\n\n# Or CLI capture:\ndocharvest capture https://docs.openalgo.in/v/v2.0 --rag --pdf',
    ctaUrl: 'https://pypi.org/project/docharvest/',
    ctaLabel: 'View on PyPI',
  },
  {
    id: 'uv',
    title: 'uv',
    Icon: LinuxIcon,
    command:
      '# Run instantly with uv without installing to global Python:\nuvx docharvest --gui\n\n# Or install permanently:\nuv tool install docharvest',
    ctaUrl: 'https://github.com/RohannShetty/DocHarvest',
    ctaLabel: 'View GitHub Repo',
  },
  {
    id: 'docker',
    title: 'Docker',
    Icon: DockerIcon,
    command:
      '# Build from the repository Dockerfile:\ndocker build -t docharvest .\n\n# Run headless capture into a mounted library:\ndocker run --rm -e DOCHARVEST_HOME=/data -v $(pwd)/data:/data docharvest capture https://docs.openalgo.in --output library',
    ctaUrl: 'https://github.com/RohannShetty/DocHarvest/blob/master/Dockerfile',
    ctaLabel: 'View Dockerfile',
  },
];

export function InstallModal({ isOpen, onClose }: InstallModalProps) {
  return isOpen ? <OpenInstallDialog onClose={onClose} /> : null;
}

function OpenInstallDialog({ onClose }: Pick<InstallModalProps, 'onClose'>) {
  const [activeTab, setActiveTab] = useState<InstallOption>(INSTALL_OPTIONS[0]);
  const [copyState, setCopyState] = useState<'ready' | 'copied' | 'failed'>('ready');
  const [copyPending, setCopyPending] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const closeRef = useRef<HTMLButtonElement>(null);
  const onCloseRef = useRef(onClose);
  const copyRequest = useRef(0);
  const resetTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => { onCloseRef.current = onClose; }, [onClose]);

  useEffect(() => {
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    closeRef.current?.focus();

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault();
        onCloseRef.current();
      }
      if (event.key !== 'Tab' || !dialogRef.current) return;
      const controls = [...dialogRef.current.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]'
      )].filter((element) => element.tabIndex >= 0 && !element.closest('[hidden]'));
      const first = controls[0];
      const last = controls[controls.length - 1];
      if (!first || !last) return;
      const active = document.activeElement;
      if (!dialogRef.current.contains(active) || (event.shiftKey ? active === first : active === last)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      }
    };
    window.addEventListener('keydown', onKeyDown);
    return () => {
      window.removeEventListener('keydown', onKeyDown);
      copyRequest.current += 1;
      if (resetTimer.current) clearTimeout(resetTimer.current);
      if (opener?.isConnected) opener.focus();
    };
  }, []);

  function selectTab(option: InstallOption) {
    if (option.id === activeTab.id) return;
    copyRequest.current += 1;
    if (resetTimer.current) clearTimeout(resetTimer.current);
    setCopyState('ready');
    setCopyPending(false);
    setActiveTab(option);
  }

  const copied = copyState === 'copied';
  const copyCommand = async () => {
    if (copyPending) return;
    const request = ++copyRequest.current;
    if (resetTimer.current) clearTimeout(resetTimer.current);
    setCopyPending(true);
    setCopyState('ready');
    try {
      if (!navigator.clipboard) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(activeTab.command);
      if (copyRequest.current !== request) return;
      setCopyState('copied');
      resetTimer.current = setTimeout(() => setCopyState('ready'), 2000);
    } catch {
      if (copyRequest.current === request) setCopyState('failed');
    } finally {
      if (copyRequest.current === request) setCopyPending(false);
    }
  };

  const handleTabKeyDown = (event: React.KeyboardEvent<HTMLDivElement>) => {
    const currentIndex = INSTALL_OPTIONS.findIndex((option) => option.id === activeTab.id);
    if (event.key === 'ArrowRight') {
      event.preventDefault();
      const nextIndex = (currentIndex + 1) % INSTALL_OPTIONS.length;
      selectTab(INSTALL_OPTIONS[nextIndex]);
      document.getElementById(`install-tab-${INSTALL_OPTIONS[nextIndex].id}`)?.focus();
    } else if (event.key === 'ArrowLeft') {
      event.preventDefault();
      const prevIndex = (currentIndex - 1 + INSTALL_OPTIONS.length) % INSTALL_OPTIONS.length;
      selectTab(INSTALL_OPTIONS[prevIndex]);
      document.getElementById(`install-tab-${INSTALL_OPTIONS[prevIndex].id}`)?.focus();
    } else if (event.key === 'Home') {
      event.preventDefault();
      selectTab(INSTALL_OPTIONS[0]);
      document.getElementById(`install-tab-${INSTALL_OPTIONS[0].id}`)?.focus();
    } else if (event.key === 'End') {
      event.preventDefault();
      selectTab(INSTALL_OPTIONS[INSTALL_OPTIONS.length - 1]);
      document.getElementById(`install-tab-${INSTALL_OPTIONS[INSTALL_OPTIONS.length - 1].id}`)?.focus();
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-bond/95 p-4 animate-fadeIn"
      onClick={onClose}
    >
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-label={`Install DocHarvest v${VERSION}`}
        className="relative w-full max-w-2xl max-h-[calc(100dvh-2rem)] overflow-y-auto border border-rule-strong bg-bond p-6 sm:p-8"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="flex items-start justify-between gap-4 border-b border-rule pb-4">
          <div className="flex items-baseline gap-3">
            <Download aria-hidden="true" className="h-4 w-4 shrink-0 text-match" />
            <div>
              <h2 className="sheet-term text-[16px] font-semibold text-ink">Install DocHarvest v{VERSION}</h2>
              <p className="sheet-label mt-1 text-ink-3">standalone · pip · uvx · docker</p>
            </div>
          </div>
          <button
            ref={closeRef}
            onClick={onClose}
            aria-label="Close"
            className="cursor-pointer text-ink-3 transition-colors hover:text-ink focus-visible:outline-2 focus-visible:outline-match p-1"
          >
            <X aria-hidden="true" className="h-4 w-4" />
          </button>
        </div>

        <div
          role="tablist"
          aria-label="Install method"
          onKeyDown={handleTabKeyDown}
          className="mt-5 flex flex-wrap border-b border-rule-strong"
        >
          {INSTALL_OPTIONS.map((option) => {
            const isActive = option.id === activeTab.id;
            return (
              <button
                key={option.id}
                role="tab"
                id={`install-tab-${option.id}`}
                aria-selected={isActive}
                tabIndex={isActive ? 0 : -1}
                aria-controls={`install-panel-${option.id}`}
                onClick={() => selectTab(option)}
                className={`sheet-num inline-flex min-h-11 cursor-pointer items-center gap-2 border-r border-rule px-4 py-2.5 text-[11px] tracking-[0.14em] transition-colors focus-visible:outline-2 focus-visible:outline-match ${
                  isActive ? 'text-ink bg-bond-2 font-semibold underline decoration-match decoration-2 underline-offset-4' : 'text-ink-3 hover:text-ink hover:bg-bond-2'
                }`}
              >
                <option.Icon className="h-3.5 w-3.5" />
                {option.title}
              </button>
            );
          })}
        </div>

        <div
          role="tabpanel"
          id={`install-panel-${activeTab.id}`}
          aria-labelledby={`install-tab-${activeTab.id}`}
          tabIndex={0}
          className="mt-4 focus-visible:outline-2 focus-visible:outline-match"
        >
          <div className="flex items-baseline justify-between mb-1">
            <span className="sheet-label text-ink-3">terminal</span>
            <button
              onClick={copyCommand}
              aria-disabled={copyPending}
              aria-label="Copy install command"
              className="inline-flex cursor-pointer items-center gap-1.5 text-ink-3 transition-colors hover:text-ink focus-visible:outline-2 focus-visible:outline-match"
            >
              {copied ? (
                <>
                  <Check aria-hidden="true" className="h-3.5 w-3.5 text-match" />
                  <span className="sheet-label text-match">copied</span>
                </>
              ) : (
                <>
                  <Copy aria-hidden="true" className="h-3.5 w-3.5" />
                  <span className="sheet-label">copy</span>
                </>
              )}
            </button>
          </div>
          <pre className="mt-2 overflow-x-auto border border-rule bg-bond-2 p-3.5 font-mono text-[12px] leading-relaxed text-ink">
            {activeTab.command}
          </pre>
          <span role="status" aria-live="polite" className={copyState === 'failed' ? 'mt-2 block text-sm text-ink' : 'sr-only'}>
            {copied ? `${activeTab.title} command copied` : copyState === 'failed' ? 'Could not copy. Select and copy the command manually.' : ''}
          </span>
        </div>

        <div className="mt-6 flex items-center justify-between gap-4 border-t border-rule pt-4">
          <a
            href={activeTab.ctaUrl}
            target="_blank"
            rel="noreferrer"
            className="sheet-num inline-flex min-h-11 cursor-pointer items-center bg-match px-4 text-[12px] font-semibold text-bond transition-colors hover:bg-match-deep focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-match"
          >
            {activeTab.ctaLabel}
          </a>
          <button
            onClick={onClose}
            className="sheet-label cursor-pointer text-ink-3 transition-colors hover:text-ink focus-visible:outline-2 focus-visible:outline-match"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

export default InstallModal;
