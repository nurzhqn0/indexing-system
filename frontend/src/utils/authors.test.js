import { describe, it, expect } from 'vitest';
import { normalizeVariants, groupByYear } from './authors.js';

describe('normalizeVariants', () => {
  it('list shape [str]', () => {
    expect(normalizeVariants(['A, B', 'Б'])).toEqual([
      { name: 'A, B', papers: null },
      { name: 'Б', papers: null },
    ]);
  });
  it('detail shape [{raw_name, papers}]', () => {
    expect(normalizeVariants([{ raw_name: 'Utesov, Adilzhan', papers: 1 }, { raw_name: 'Утесов', papers: 0 }])).toEqual([
      { name: 'Utesov, Adilzhan', papers: 1 },
      { name: 'Утесов', papers: 0 },
    ]);
  });
  it('empty list, null and undefined', () => {
    expect(normalizeVariants([])).toEqual([]);
    expect(normalizeVariants(null)).toEqual([]);
    expect(normalizeVariants(undefined)).toEqual([]);
  });
});

describe('groupByYear', () => {
  it('newest first, null year last', () => {
    const g = groupByYear([
      { article_id: 1, year: 2021 },
      { article_id: 2, year: null },
      { article_id: 3, year: 2025 },
      { article_id: 4, year: 2021 },
    ]);
    expect(g.map((x) => x.year)).toEqual([2025, 2021, null]);
    expect(g[1].papers.map((p) => p.article_id)).toEqual([1, 4]);
  });
  it('empty and null input', () => {
    expect(groupByYear([])).toEqual([]);
    expect(groupByYear(null)).toEqual([]);
  });
});
