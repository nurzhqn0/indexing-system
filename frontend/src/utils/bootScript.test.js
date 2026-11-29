import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

// The inline script of index.html runs before first paint; test the real source, not a copy.
const html = readFileSync(resolve(__dirname, '../../index.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)[1];

function boot(store, { throwing = false } = {}) {
  const attrs = {};
  const document = { documentElement: { setAttribute: (k, v) => { attrs[k] = v; } } };
  const localStorage = throwing ? { getItem: () => { throw new Error('denied'); } } : { getItem: (k) => store[k] ?? null };
  new Function('document', 'localStorage', script)(document, localStorage);
  return attrs;
}

describe('index.html boot script', () => {
  it('applies a saved light/dark theme and language', () => {
    expect(boot({ 'kzss.theme': 'dark', 'kzss.lang': 'kk' })).toEqual({ 'data-theme': 'dark', lang: 'kk' });
    expect(boot({ 'kzss.theme': 'light', 'kzss.lang': 'ru' })).toEqual({ 'data-theme': 'light', lang: 'ru' });
  });

  it('system, junk or nothing leaves the attributes alone', () => {
    expect(boot({ 'kzss.theme': 'system' })).toEqual({});
    expect(boot({ 'kzss.theme': 'purple', 'kzss.lang': 'de' })).toEqual({});
    expect(boot({})).toEqual({});
  });

  it('never throws when storage is blocked', () => {
    expect(boot({}, { throwing: true })).toEqual({});
  });

  it('html has the ds class, font preloads and both theme-color metas', () => {
    expect(html).toMatch(/<html lang="en" class="ds">/);
    expect(html).toContain('href="/fonts/Inter-latin.woff2"');
    expect(html).toContain('href="/fonts/Inter-cyrillic.woff2"');
    expect(html).toMatch(/theme-color[^>]*prefers-color-scheme: light/);
    expect(html).toMatch(/theme-color[^>]*prefers-color-scheme: dark/);
  });
});
