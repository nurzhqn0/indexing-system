import { describe, it, expect } from 'vitest';
import { formatCitation, MAX_AUTHORS } from './citation.js';

const base = {
  article_id: 1,
  year: 2023,
  volume: '13',
  issue: '2',
  doi: '10.1234/ABC.1',
  primary_lang: 'en',
  titles: { en: 'A study of things', ru: 'Исследование вещей', kk: 'Нәрселерді зерттеу' },
  authors: [{ author_id: 1, display_name: 'Ivanov, A.' }, { author_id: 2, display_name: 'Серіков, Н.' }],
  journal: { title: 'Journal of Tests' },
};

describe('formatCitation', () => {
  it('builds the full English citation', () => {
    expect(formatCitation(base, 'en')).toBe('Ivanov, A., Серіков, Н. (2023). A study of things. Journal of Tests, 13(2). https://doi.org/10.1234/ABC.1');
  });
  it('uses the title of the chosen language (Cyrillic kept as is)', () => {
    expect(formatCitation(base, 'ru')).toContain('Исследование вещей.');
    expect(formatCitation(base, 'kk')).toContain('Нәрселерді зерттеу.');
  });
  it('falls back to the primary language, then to any title, when the language is missing', () => {
    expect(formatCitation({ ...base, titles: { en: 'Only English' } }, 'kk')).toContain('Only English.');
    expect(formatCitation({ ...base, primary_lang: 'zz', titles: { ru: 'Только по-русски' } }, 'kk')).toContain('Только по-русски.');
  });
  it('leaves out missing authors, year, volume, issue, journal and DOI', () => {
    expect(formatCitation({ titles: { en: 'Bare title' } }, 'en')).toBe('Bare title.');
    expect(formatCitation({ ...base, authors: [], doi: null }, 'en')).toBe('(2023). A study of things. Journal of Tests, 13(2).');
    expect(formatCitation({ ...base, issue: null }, 'en')).toContain('Journal of Tests, 13.');
    expect(formatCitation({ ...base, volume: null, issue: '4' }, 'en')).toContain('Journal of Tests.');
    expect(formatCitation({ ...base, year: null }, 'en')).toContain('Ivanov, A., Серіков, Н. A study');
  });
  it('does not double the final punctuation', () => {
    expect(formatCitation({ ...base, titles: { en: 'Why?' } }, 'en')).toContain(' Why? Journal');
    expect(formatCitation({ ...base, titles: { en: 'Ends.' } }, 'en')).toContain(' Ends. Journal');
  });
  it('decodes entities of the harvested title', () => {
    expect(formatCitation({ ...base, titles: { en: 'a&nbsp;&lt;b&gt;' } }, 'en')).toContain('a <b>.');
  });
  it('keeps the first MAX_AUTHORS and adds "et al." in the citation language for long author lists', () => {
    const authors = Array.from({ length: MAX_AUTHORS + 2 }, (_, i) => ({ author_id: i, display_name: `Au${i}, X.` }));
    const en = formatCitation({ ...base, authors }, 'en');
    expect(en.startsWith('Au0, X., Au1, X., Au2, X., Au3, X., Au4, X., Au5, X., et al. (2023).')).toBe(true);
    expect(en).not.toContain('Au6');
    expect(formatCitation({ ...base, authors }, 'ru')).toContain('и др.');
    expect(formatCitation({ ...base, authors }, 'kk')).toContain('т.б.');
  });
  it('lists exactly MAX_AUTHORS authors in full', () => {
    const authors = Array.from({ length: MAX_AUTHORS }, (_, i) => ({ author_id: i, display_name: `Au${i}, X.` }));
    expect(formatCitation({ ...base, authors }, 'en')).not.toContain('et al.');
  });
  it('survives null and empty input', () => {
    expect(formatCitation(null, 'en')).toBe('');
    expect(formatCitation({}, 'en')).toBe('');
  });
});
