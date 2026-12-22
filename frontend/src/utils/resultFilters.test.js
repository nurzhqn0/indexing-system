import { describe, it, expect } from 'vitest';
import { removeClause, facetFilters, articleActiveFilters, journalActiveFilters, clearJournalFilter, hasFacetValues } from './resultFilters.js';
import { addFacet } from './queryHelp.js';

describe('removeClause', () => {
  it('undoes addFacet for every kind', () => {
    for (const [kind, value] of [['year', 2022], ['source', 'aitu'], ['lang', 'kk']]) {
      const q = addFacet('robot*', kind, value);
      const clause = q.slice('robot* AND '.length);
      expect(removeClause(q, clause)).toBe('robot*');
    }
  });
  it('unwraps the parentheses addFacet adds around an OR query', () => {
    const q = addFacet('a OR b', 'year', 2021);
    expect(q).toBe('(a OR b) AND PUBYEAR = 2021');
    expect(removeClause(q, 'PUBYEAR = 2021')).toBe('a OR b');
  });
  it('keeps parentheses that are not one wrapper', () => {
    expect(removeClause('(a) OR (b) AND PUBYEAR = 2021', 'PUBYEAR = 2021')).toBe('(a) OR (b)');
  });
  it('clause alone, leading clause, and a clause that is not there', () => {
    expect(removeClause('PUBYEAR = 2024', 'PUBYEAR = 2024')).toBe('');
    expect(removeClause('LANGUAGE(kk) AND TITLE(қазақ)', 'LANGUAGE(kk)')).toBe('TITLE(қазақ)');
    expect(removeClause('a AND b', 'PUBYEAR = 2024')).toBe('a AND b');
  });
  it('does not touch a longer clause with the same prefix', () => {
    expect(removeClause('x AND LANGUAGE(kk)', 'LANGUAGE(k)')).toBe('x AND LANGUAGE(kk)');
  });
});

describe('facetFilters', () => {
  it('lists the facets in order of appearance', () => {
    const q = 'robot* AND PUBYEAR = 2022 AND SRCTITLE(enu) AND LANGUAGE(kk)';
    expect(facetFilters(q).map((f) => f.id)).toEqual(['year:2022', 'source:enu', 'lang:kk']);
  });
  it('skips excluded clauses and queries without facets', () => {
    expect(facetFilters('a AND NOT LANGUAGE(kk)')).toEqual([]);
    expect(facetFilters('TITLE(x) AND PUBYEAR > 2020')).toEqual([]);
    expect(facetFilters('')).toEqual([]);
  });
});

describe('articleActiveFilters', () => {
  it('simple: method unless H', () => {
    expect(articleActiveFilters({ mode: 'simple', q: 'x' })).toEqual([]);
    expect(articleActiveFilters({ q: 'x', method: 'H' })).toEqual([]);
    expect(articleActiveFilters({ q: 'x', method: 'M1' })).toEqual([{ id: 'method', kind: 'method', value: 'M1' }]);
  });
  it('advanced: facets from q', () => {
    const f = articleActiveFilters({ mode: 'advanced', q: 'a AND PUBYEAR = 2020' });
    expect(f).toEqual([{ id: 'year:2020', kind: 'year', value: '2020', clause: 'PUBYEAR = 2020' }]);
  });
});

describe('journal filters', () => {
  it('derives chips from the route query and ignores defaults', () => {
    expect(journalActiveFilters({})).toEqual([]);
    expect(journalActiveFilters({ q: 'x', level: 'all', method: 'hybrid' })).toEqual([]);
    expect(journalActiveFilters({ level: '2', itcs: '1', subject: 'математик', method: 'fts' }).map((f) => f.id))
      .toEqual(['level', 'subject', 'itcs', 'method']);
  });
  it('clears one filter or all, keeping q', () => {
    const p = { q: 'x', level: '2', subject: 'биолог', method: 'fts', itCsOnly: true };
    expect(clearJournalFilter(p, 'level')).toEqual({ ...p, level: 'all' });
    expect(clearJournalFilter(p, 'itcs')).toEqual({ ...p, itCsOnly: false });
    expect(clearJournalFilter(p)).toEqual({ q: 'x', level: 'all', subject: 'all', method: 'hybrid', itCsOnly: false });
  });
});

describe('hasFacetValues', () => {
  it('is false when the response has only empty groups', () => {
    expect(hasFacetValues({ year: [], source: [], lang: [] })).toBe(false);
    expect(hasFacetValues({ year: [{ value: null, count: 1 }] })).toBe(false);
    expect(hasFacetValues(undefined)).toBe(false);
  });
  it('is true when any group has something to pick', () => {
    expect(hasFacetValues({ year: [], source: [{ source_key: 'enu', count: 2 }], lang: [] })).toBe(true);
  });
});

