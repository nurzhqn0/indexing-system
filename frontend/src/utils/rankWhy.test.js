import { describe, it, expect } from 'vitest';
import { whyEntries } from './rankWhy.js';
import { translations } from '../i18n/translations.js';

describe('whyEntries', () => {
  it('fixed method order, one key per method', () => {
    expect(whyEntries({ M3g: 13, M1: 1, M3e: 2 })).toEqual([
      { method: 'M1', rank: 1, key: 'whyM1' },
      { method: 'M3e', rank: 2, key: 'whyM3e' },
      { method: 'M3g', rank: 13, key: 'whyM3g' },
    ]);
  });
  it('unknown methods get the generic sentence, bad ranks are dropped', () => {
    expect(whyEntries({ M2: 4, X9: 2, M1: 0, M3e: 'a', M3g: null })).toEqual([
      { method: 'M2', rank: 4, key: 'whyM2' },
      { method: 'X9', rank: 2, key: 'whyOther' },
    ]);
  });
  it('missing ranks', () => {
    expect(whyEntries(undefined)).toEqual([]);
    expect(whyEntries(null)).toEqual([]);
    expect(whyEntries({})).toEqual([]);
  });
  it('every key has a sentence in every language', () => {
    for (const [lang, tr] of Object.entries(translations)) {
      for (const k of ['whyM1', 'whyM2', 'whyM3e', 'whyM3g', 'whyOther']) expect(typeof tr[k], `${lang}.${k}`).toBe('string');
    }
  });
});
