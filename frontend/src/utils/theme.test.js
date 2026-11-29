import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { getTheme, setTheme, applyTheme, normalizeTheme, THEME_KEY } from './theme.js';

function fakeRoot() {
  const attrs = {};
  return {
    attrs,
    setAttribute: (k, v) => { attrs[k] = v; },
    removeAttribute: (k) => { delete attrs[k]; },
  };
}
function fakeStorage(data = {}) {
  return { getItem: (k) => (k in data ? data[k] : null), setItem: (k, v) => { data[k] = v; }, data };
}

let root;
beforeEach(() => {
  root = fakeRoot();
  vi.stubGlobal('document', { documentElement: root });
});
afterEach(() => vi.unstubAllGlobals());

describe('theme', () => {
  it('defaults to system', () => {
    vi.stubGlobal('localStorage', fakeStorage());
    expect(getTheme()).toBe('system');
  });

  it('normalizes junk to system', () => {
    expect(normalizeTheme('purple')).toBe('system');
    expect(normalizeTheme(null)).toBe('system');
    expect(normalizeTheme('dark')).toBe('dark');
  });

  it('set persists, applies and reads back', () => {
    const st = fakeStorage();
    vi.stubGlobal('localStorage', st);
    expect(setTheme('dark')).toBe('dark');
    expect(st.data[THEME_KEY]).toBe('dark');
    expect(root.attrs['data-theme']).toBe('dark');
    expect(getTheme()).toBe('dark');
    setTheme('light');
    expect(root.attrs['data-theme']).toBe('light');
  });

  it('system removes the attribute', () => {
    vi.stubGlobal('localStorage', fakeStorage());
    setTheme('dark');
    setTheme('system');
    expect('data-theme' in root.attrs).toBe(false);
    expect(getTheme()).toBe('system');
  });

  it('applyTheme() with no argument uses the stored value', () => {
    vi.stubGlobal('localStorage', fakeStorage({ [THEME_KEY]: 'dark' }));
    applyTheme();
    expect(root.attrs['data-theme']).toBe('dark');
  });

  it('invalid stored value falls back to system', () => {
    vi.stubGlobal('localStorage', fakeStorage({ [THEME_KEY]: 'nope' }));
    expect(getTheme()).toBe('system');
  });

  it('works when localStorage throws', () => {
    const boom = () => { throw new Error('denied'); };
    vi.stubGlobal('localStorage', { getItem: boom, setItem: boom });
    expect(getTheme()).toBe('system');
    expect(setTheme('dark')).toBe('dark');
    expect(root.attrs['data-theme']).toBe('dark');
  });

  it('works when accessing localStorage itself throws', () => {
    Object.defineProperty(globalThis, 'localStorage', { configurable: true, get() { throw new Error('blocked'); } });
    try {
      expect(getTheme()).toBe('system');
      expect(setTheme('light')).toBe('light');
    } finally {
      delete globalThis.localStorage;
    }
  });

  it('is a no-op without a document', () => {
    vi.stubGlobal('document', undefined);
    vi.stubGlobal('localStorage', fakeStorage());
    expect(() => setTheme('dark')).not.toThrow();
  });
});
