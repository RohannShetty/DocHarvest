'use client';

import React, { useEffect, useId, useRef, useState } from 'react';
import { Menu, Moon, Sun, X } from 'lucide-react';
import { useTheme } from './ThemeProvider';
import { GithubIcon } from './Icons';
import { VERSION } from '../lib/version';
import styles from './SiteChrome.module.css';

const BASE_PATH = process.env.NEXT_PUBLIC_BASE_PATH || '';
const GITHUB_URL = 'https://github.com/RohannShetty/DocHarvest';
const DOCS_URL = `${GITHUB_URL}#readme`;

const SECTIONS = [
  { id: 'product', label: 'Product' },
  { id: 'how-it-works', label: 'How it works' },
  { id: 'workflows', label: 'Workflows' },
  { id: 'outputs', label: 'Outputs' },
  { id: 'integrations', label: 'Integrations' },
  { id: 'guides', label: 'Guides' },
];

const POINTER = 'cursor-pointer focus-visible:outline-2 focus-visible:outline-match';

interface HeaderProps {
  onOpenInstallModal: () => void;
}

function useCurrentSection() {
  const [current, setCurrent] = useState('');

  useEffect(() => {
    const sections = SECTIONS.flatMap(({ id }) => {
      const section = document.getElementById(id);
      return section ? [section] : [];
    });
    if (sections.length === 0) return;
    let frame: number | null = null;

    function update() {
      if (frame !== null) return;
      frame = window.requestAnimationFrame(() => {
        frame = null;
        let selected = '';
        let closest = -Infinity;
        for (const section of sections) {
          const top = section.getBoundingClientRect().top;
          if (top <= 128 && top > closest) {
            selected = section.id;
            closest = top;
          }
        }
        setCurrent(selected);
      });
    }
    update();
    window.addEventListener('scroll', update, { passive: true });
    window.addEventListener('resize', update);
    return () => {
      window.removeEventListener('scroll', update);
      window.removeEventListener('resize', update);
      if (frame !== null) window.cancelAnimationFrame(frame);
    };
  }, []);

  return current;
}

export function Header({ onOpenInstallModal }: HeaderProps) {
  const { theme, toggleTheme } = useTheme();
  const [expanded, setExpanded] = useState(false);
  const current = useCurrentSection();
  const navId = useId();
  const menuButton = useRef<HTMLButtonElement>(null);
  const nextThemeLabel = theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';

  function closeMenu(restoreFocus = false) {
    setExpanded(false);
    if (restoreFocus) menuButton.current?.focus();
  }

  return (
    <header
      className={styles.header}
      onKeyDown={(event) => {
        if (event.key === 'Escape' && expanded) {
          event.preventDefault();
          closeMenu(true);
        }
      }}
    >
      <div className={styles.bar}>
        <a href={`${BASE_PATH}/`} className={`${styles.wordmark} ${POINTER}`}>
          <svg aria-hidden="true" className={styles.mark} viewBox="0 0 32 32" fill="none">
            <path fill="currentColor" d="M0 0h32v32H0z" />
            <path d="M10 8h9v16h-9m-4 0V8h4m3 5h9m-9 6h12" stroke="var(--bond)" strokeWidth="1.7" />
            <path d="M23 24h3" stroke="var(--bond)" strokeWidth="1.7" />
          </svg>
          <span>DocHarvest</span>
          <span className={styles.version}>v{VERSION}</span>
        </a>

        <button
          type="button"
          ref={menuButton}
          className={`${styles.iconAction} ${styles.menuButton} ${POINTER}`}
          aria-expanded={expanded}
          aria-controls={navId}
          aria-label={expanded ? 'Close navigation' : 'Open navigation'}
          onClick={() => setExpanded(!expanded)}
        >
          {expanded ? <X aria-hidden="true" size={19} /> : <Menu aria-hidden="true" size={19} />}
        </button>

        <nav id={navId} className={styles.nav} data-expanded={expanded} aria-label="Sections">
          <ul>
            {SECTIONS.map(({ id, label }) => (
              <li key={id}>
                <a
                  href={`${BASE_PATH}/#${id}`}
                  className={POINTER}
                  aria-current={current === id ? 'location' : undefined}
                  onClick={() => {
                    const target = document.getElementById(id);
                    if (expanded && target) {
                      if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
                      target.focus({ preventScroll: true });
                    }
                    closeMenu();
                  }}
                >
                  {label}
                </a>
              </li>
            ))}
            <li><a href={`${BASE_PATH}/compatibility/`} className={POINTER} onClick={() => closeMenu()}>Compatibility</a></li>
            <li><a href={DOCS_URL} className={POINTER} onClick={() => closeMenu()}>Docs</a></li>
            <li className={styles.mobileGithub}>
              <a href={GITHUB_URL} className={POINTER} onClick={() => closeMenu()}>GitHub</a>
            </li>
          </ul>
        </nav>

        <div className={styles.actions}>
          <a
            href={GITHUB_URL}
            className={`${styles.iconAction} ${styles.desktopGithub} ${POINTER}`}
            aria-label="GitHub repository"
            title="GitHub repository"
          >
            <GithubIcon aria-hidden="true" className="h-4 w-4" />
          </a>
          <button
            type="button"
            onClick={toggleTheme}
            aria-label={nextThemeLabel}
            title={nextThemeLabel}
            className={`${styles.iconAction} ${POINTER}`}
          >
            {theme === 'dark' ? <Sun aria-hidden="true" size={17} /> : <Moon aria-hidden="true" size={17} />}
          </button>
          <button
            type="button"
            className={`${styles.installAction} ${POINTER}`}
            onClick={() => {
              closeMenu();
              onOpenInstallModal();
            }}
          >
            Install
          </button>
        </div>
      </div>
    </header>
  );
}

export default Header;
