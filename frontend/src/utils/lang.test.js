import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import { getLang, setLang, normalizeLang, LANG_KEY } from './lang.js';

function fakeStorage(data = {}) {
  return { getItem: (k) => (k in data ? data[k] : null), setItem: (k, v) => { data[k] = v; }, data };
}

let attrs;
beforeEach(() => {
  attrs = {};
  vi.stubGlobal('document', { documentElement: { setAttribute: (k, v) => { attrs[k] = v; } } });
});
afterEach(() => vi.unstubAllGlobals());

describe('lang', () => {
  it('defaults to en and rejects junk', () => {
    vi.stubGlobal('localStorage', fakeStorage());
    expect(getLang()).toBe('en');
    expect(normalizeLang('de')).toBe('en');
    vi.stubGlobal('localStorage', fakeStorage({ [LANG_KEY]: 'xx' }));
    expect(getLang()).toBe('en');
  });

  it('setLang persists, sets <html lang> and round-trips', () => {
    const st = fakeStorage();
    vi.stubGlobal('localStorage', st);
    expect(setLang('kk')).toBe('kk');
    expect(st.data[LANG_KEY]).toBe('kk');
    expect(attrs.lang).toBe('kk');
    expect(getLang()).toBe('kk');
  });

  it('survives storage failures', () => {
    const broken = { getItem: () => { throw new Error('denied'); }, setItem: () => { throw new Error('quota'); } };
    vi.stubGlobal('localStorage', broken);
    expect(getLang()).toBe('en');
    expect(setLang('ru')).toBe('ru');
    expect(attrs.lang).toBe('ru');
  });

  it('survives a throwing localStorage getter', () => {
    vi.stubGlobal('localStorage', undefined);
    Object.defineProperty(globalThis, 'localStorage', { get() { throw new Error('blocked'); }, configurable: true });
    expect(getLang()).toBe('en');
    expect(setLang('kk')).toBe('kk');
  });
});
