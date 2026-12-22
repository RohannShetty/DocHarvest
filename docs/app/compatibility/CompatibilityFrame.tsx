'use client';
import { useState, type ReactNode } from 'react';
import Link from 'next/link';
import { Header } from '@/components/Header';
import { SiteFooter } from '@/components/SiteFooter';
import { InstallModal } from '@/components/InstallModal';
import styles from './directory.module.css';
export function CompatibilityFrame({ children, guide }: { children: ReactNode; guide?: string }) {
  const [open, setOpen] = useState(false);
  return <div className={styles.frame}>
    <a className={styles.skip} href="#compatibility-main">Skip to content</a>
    <Header onOpenInstallModal={() => setOpen(true)} />
    <main id="compatibility-main" className={styles.main} tabIndex={-1}>
      <nav aria-label="Breadcrumb" className={styles.breadcrumb}><Link href="/">DocHarvest</Link><span aria-hidden> / </span>{guide ? <><Link href="/compatibility/">Compatibility</Link><span aria-hidden> / </span><span aria-current="page">{guide}</span></> : <span aria-current="page">Compatibility</span>}</nav>
      {children}
    </main>
    <SiteFooter /><InstallModal isOpen={open} onClose={() => setOpen(false)} />
  </div>;
}
