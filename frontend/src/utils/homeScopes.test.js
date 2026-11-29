import { describe, it, expect } from 'vitest';
import { HOME_SCOPES, SCOPE_DEFS, parseScope, buildTarget, scopeQuery } from './homeScopes.js';
import { buildHash, parseHash } from './hashRoute.js';
import { translations } from '../i18n/translations.js';

describe('parseScope', () => {
  it('keeps the four scopes, everything else is articles', () => {
    for (const s of HOME_SCOPES) expect(parseScope(s)).toBe(s);
    for (const v of ['', 'nope', 'ASK', null, undefined, 3]) expect(parseScope(v)).toBe('articles');
  });
});

describe('buildTarget', () => {
  it('maps each scope to its page and query', () => {
    expect(buildTarget('articles', 'robot')).toEqual({ name: 'articles', params: {}, query: { mode: 'simple', q: 'robot' } });
    expect(buildTarget('journals', 'geodesy')).toEqual({ name: 'journals', params: {}, query: { q: 'geodesy' } });
    expect(buildTarget('authors', 'Иванов Иван')).toEqual({ name: 'authors', params: {}, query: { q: 'Иванов Иван' } });
    expect(buildTarget('ask', 'Why?')).toEqual({ name: 'ask', params: {}, query: { q: 'Why?' } });
  });
  it('empty or blank text opens the page without q', () => {
    expect(buildTarget('articles', '')).toEqual({ name: 'articles', params: {}, query: {} });
    for (const s of ['journals', 'authors', 'ask']) {
      expect(buildTarget(s, '   ')).toEqual({ name: s, params: {}, query: {} });
      expect(buildTarget(s, undefined).query).toEqual({});
    }
  });
  it('trims, keeps Cyrillic and survives the hash round trip', () => {
    const t = buildTarget('authors', '  Сатыбалдина Дина ');
    expect(t.query.q).toBe('Сатыбалдина Дина');
    expect(parseHash(buildHash(t.name, t.params, t.query))).toEqual(t);
    const a = buildTarget('articles', 'воспламенение метана');
    expect(parseHash(buildHash(a.name, a.params, a.query))).toEqual(a);
  });
  it('an unknown scope behaves as articles', () => {
    expect(buildTarget('x', 'a').name).toBe('articles');
  });
});

describe('scopeQuery and scope definitions', () => {
  it('the default scope is omitted from the home URL', () => {
    expect(scopeQuery('articles')).toEqual({});
    expect(scopeQuery('bogus')).toEqual({});
    expect(buildHash('home', {}, scopeQuery('ask'))).toBe('#/?scope=ask');
  });
  it('every i18n key of every scope exists in all languages', () => {
    for (const def of Object.values(SCOPE_DEFS)) {
      for (const k of [def.tab, def.label, def.placeholder, def.submit]) {
        for (const [lang, tr] of Object.entries(translations)) expect(typeof tr[k], `${lang}.${k}`).toBe('string');
      }
    }
  });
});
