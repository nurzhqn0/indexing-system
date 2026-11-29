import { describe, it, expect } from 'vitest';
import { splitAnswer } from './citations.js';

const cites = [1, 2, 3, 4].map((n) => ({ n, article_id: 100 + n }));
const cite = (nums, raw) => ({ type: 'cite', nums, raw });
const text = (s) => ({ type: 'text', text: s });

describe('splitAnswer', () => {
  it('single [1]', () => {
    expect(splitAnswer('A fact [1].', cites)).toEqual([text('A fact '), cite([1], '[1]'), text('.')]);
  });
  it('adjacent [1][2]', () => {
    expect(splitAnswer('X [1][2]', cites)).toEqual([text('X '), cite([1], '[1]'), cite([2], '[2]')]);
  });
  it('range [1-3] expands', () => {
    expect(splitAnswer('X [1-3]', cites)[1]).toEqual(cite([1, 2, 3], '[1-3]'));
  });
  it('lists with comma and semicolon', () => {
    expect(splitAnswer('X [2, 3] Y [1; 4]', cites).filter((s) => s.type === 'cite')).toEqual([
      cite([2, 3], '[2, 3]'),
      cite([1, 4], '[1; 4]'),
    ]);
  });
  it('year in brackets stays text', () => {
    expect(splitAnswer('Published [2023] only', cites)).toEqual([text('Published [2023] only')]);
  });
  it('unknown number stays text', () => {
    expect(splitAnswer('X [9] Y', cites)).toEqual([text('X [9] Y')]);
    expect(splitAnswer('X [1, 9]', cites)).toEqual([text('X [1, 9]')]);
  });
  it('no citations', () => {
    expect(splitAnswer('Plain answer.', [])).toEqual([text('Plain answer.')]);
    expect(splitAnswer('Plain [1].', [])).toEqual([text('Plain [1].')]);
    expect(splitAnswer('', cites)).toEqual([]);
  });
  it('Cyrillic around citations', () => {
    expect(splitAnswer('Методы обучения [1], [2] описаны.', cites)).toEqual([
      text('Методы обучения '),
      cite([1], '[1]'),
      text(', '),
      cite([2], '[2]'),
      text(' описаны.'),
    ]);
  });
  it('punctuation and non-citation brackets', () => {
    expect(splitAnswer('(see [1]); also [note] and [3].', cites)).toEqual([
      text('(see '),
      cite([1], '[1]'),
      text('); also [note] and '),
      cite([3], '[3]'),
      text('.'),
    ]);
  });
  it('em dash range', () => {
    expect(splitAnswer('X [1\u20143]', cites)[1]).toEqual(cite([1, 2, 3], '[1\u20143]'));
  });
  it('reversed range uses its endpoints like the backend', () => {
    expect(splitAnswer('X [3-1]', cites)[1]).toEqual(cite([3, 1], '[3-1]'));
    expect(splitAnswer('X [4-9]', cites)).toEqual([text('X [4-9]')]);
  });
  it('mixed year and citation drops the year', () => {
    expect(splitAnswer('X [1, 2023] Y', cites)).toEqual([text('X '), cite([1], '[1, 2023]'), text(', 2023 Y')]);
    expect(splitAnswer('X [9, 2023]', cites)).toEqual([text('X [9, 2023]')]);
    expect(splitAnswer('X [2019-2021]', cites)).toEqual([text('X [2019-2021]')]);
  });
  it('year range keeps its text as written', () => {
    expect(splitAnswer('X [1, 2019-2021] Y', cites)).toEqual([text('X '), cite([1], '[1, 2019-2021]'), text(', 2019-2021 Y')]);
    expect(splitAnswer('X [2, 2019 – 2021; 2023]', cites)[2]).toEqual(text(', 2019 – 2021, 2023'));
  });
  it('huge ranges stay text', () => {
    expect(splitAnswer('[1-9999]', cites)).toEqual([text('[1-9999]')]);
  });
});
