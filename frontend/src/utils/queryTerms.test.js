import { describe, it, expect } from 'vitest';
import { highlightTerms } from './queryTerms.js';

describe('highlightTerms', () => {
  it('simple: words and quoted phrases', () => {
    expect(highlightTerms('fiber optic')).toEqual(['fiber', 'optic']);
    expect(highlightTerms('"fiber optic" cable')).toEqual(['fiber optic', 'cable']);
    expect(highlightTerms('қазақ тілі')).toEqual(['қазақ', 'тілі']);
  });
  it('drops one-letter words and duplicates', () => {
    expect(highlightTerms('a robot robot')).toEqual(['robot']);
  });
  it('advanced: no field codes, operators or non-title clauses', () => {
    expect(highlightTerms('TITLE-ABS-KEY("fiber optic") AND PUBYEAR > 2018', 'advanced')).toEqual(['fiber optic']);
    expect(highlightTerms('TITLE(robot*) OR KEY(drone) AND LANGUAGE(kk) AND NOT KEY(removed)', 'advanced')).toEqual(['robot', 'drone']);
    expect(highlightTerms('AUTH(Иванов) AND SRCTITLE(astana)', 'advanced')).toEqual([]);
  });
  it('advanced: a quoted operator word is kept', () => {
    expect(highlightTerms('TITLE("and not")', 'advanced')).toEqual(['and not']);
  });
  it('empty and null', () => {
    expect(highlightTerms('')).toEqual([]);
    expect(highlightTerms(null, 'advanced')).toEqual([]);
  });
});
