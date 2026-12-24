import { cleanup, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { StaticLink } from '../StaticLink';

afterEach(() => {
  cleanup();
  vi.unstubAllEnvs();
  vi.resetModules();
});

describe('static export base path', () => {
  it.each([
    ['true', '', '/DocHarvest'],
    ['false', '', ''],
    ['true', '/preview', '/preview'],
  ])('keeps router and public asset prefix in sync (%s, %s)', async (actions, given, expected) => {
    vi.stubEnv('GITHUB_ACTIONS', actions);
    vi.stubEnv('NEXT_PUBLIC_BASE_PATH', given);
    vi.resetModules();
    const { default: config } = await import('../../next.config');
    expect(config.basePath).toBe(expected);
    expect(config.env?.NEXT_PUBLIC_BASE_PATH).toBe(expected);

    vi.stubEnv('NEXT_PUBLIC_BASE_PATH', expected);
    render(<StaticLink href="/compatibility/" className="guide-link">Compatibility</StaticLink>);
    const link = screen.getByRole('link', { name: 'Compatibility' });
    expect(link.tagName).toBe('A');
    expect(link).toHaveAttribute('href', `${expected}/compatibility/`);
    expect(link).toHaveClass('guide-link');
  });
});
