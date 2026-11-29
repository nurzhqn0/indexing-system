import { describe, it, expect } from 'vitest';
import { caretLine, addFacet } from './queryHelp.js';
import { safeUrl, doiUrl } from './links.js';
import { parseHash, buildHash } from './hashRoute.js';

describe('caretLine', () => {
  it('start, middle, end', () => {
    expect(caretLine('TITLE((broken', 0)).toBe('^');
    expect(caretLine('TITLE((broken', 13)).toBe(' '.repeat(13) + '^');
    expect(caretLine('abcdef', 3)).toBe('   ^');
    expect(caretLine('abc', 3)).toBe('   ^');
  });
  it('clamps out-of-range and bad positions', () => {
    expect(caretLine('abc', 99)).toBe('   ^');
    expect(caretLine('abc', -2)).toBe('^');
    expect(caretLine('abc', null)).toBe('^');
  });
  it('Cyrillic counts characters', () => {
    expect(caretLine('НАЗВАНИЕ(қате', 9)).toBe(' '.repeat(9) + '^');
    expect(caretLine('қазақ', 5)).toBe('     ^');
  });
});

describe('addFacet', () => {
  it('empty query gives the clause alone', () => {
    expect(addFacet('', 'year', 2024)).toBe('PUBYEAR = 2024');
    expect(addFacet('   ', 'lang', 'kk')).toBe('LANGUAGE(kk)');
  });
  it('each kind appends with AND', () => {
    expect(addFacet('neural', 'year', 2020)).toBe('neural AND PUBYEAR = 2020');
    expect(addFacet('neural', 'source', 'aitu')).toBe('neural AND SRCTITLE(aitu)');
    expect(addFacet('LANGUAGE(kazakh)', 'lang', 'ru')).toBe('LANGUAGE(kazakh) AND LANGUAGE(ru)');
  });
  it('wraps a query with OR so the facet applies to all of it', () => {
    expect(addFacet('a OR b', 'year', 2021)).toBe('(a OR b) AND PUBYEAR = 2021');
  });
});

describe('safeUrl', () => {
  it('accepts http(s)', () => {
    expect(safeUrl('https://doi.org/10.1/x')).toBe('https://doi.org/10.1/x');
    expect(safeUrl('http://a.kz/p')).toBe('http://a.kz/p');
  });
  it('rejects other schemes and junk', () => {
    for (const u of ['javascript:alert(1)', ' JavaScript:alert(1)', 'data:text/html,x', 'ftp://a', '//a.kz', 'abc', '', null, undefined, 5]) {
      expect(safeUrl(u), String(u)).toBeNull();
    }
  });
  it('doiUrl', () => {
    expect(doiUrl('10.32523/bulmathenu.2026/1.2')).toBe('https://doi.org/10.32523/bulmathenu.2026/1.2');
    expect(doiUrl(null)).toBeNull();
  });
});

describe('article query hash round trip', () => {
  it('advanced state with caret-prone characters', () => {
    const query = { mode: 'advanced', q: 'TITLE((broken ? "x" & кернеу', sort: 'date', page: 4 };
    expect(parseHash(buildHash('articles', {}, query))).toEqual({ name: 'articles', params: {}, query });
  });
  it('simple state', () => {
    const query = { mode: 'simple', q: 'машинное обучение', method: 'M3g' };
    expect(parseHash(buildHash('articles', {}, query)).query).toEqual(query);
  });
});
