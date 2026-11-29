import { describe, it, expect } from 'vitest';
import { splitHighlight } from './highlight.js';

const hits = (segs) => segs.filter((s) => s.hit).map((s) => s.text);
const join = (segs) => segs.map((s) => s.text).join('');

describe('splitHighlight', () => {
  it('returns nothing for empty text and one plain segment for no terms', () => {
    expect(splitHighlight('', ['ab'])).toEqual([]);
    expect(splitHighlight(null, ['ab'])).toEqual([]);
    expect(splitHighlight('hello', [])).toEqual([{ text: 'hello', hit: false }]);
    expect(splitHighlight('hello', undefined)).toEqual([{ text: 'hello', hit: false }]);
  });

  it('is case-insensitive and keeps the original casing', () => {
    const s = splitHighlight('Deep Learning for deep nets', ['DEEP']);
    expect(hits(s)).toEqual(['Deep', 'deep']);
    expect(join(s)).toBe('Deep Learning for deep nets');
  });

  it('ignores empty, blank and one-character terms', () => {
    expect(splitHighlight('a b c', ['', ' ', 'a', null])).toEqual([{ text: 'a b c', hit: false }]);
  });

  it('works for Cyrillic including Kazakh letters', () => {
    const text = 'Қазақстандағы ӘҒҚҢӨҰҮҺІ зерттеулер';
    expect(hits(splitHighlight(text, ['қазақстан']))).toEqual(['Қазақстан']);
    expect(hits(splitHighlight(text, ['әғқңөұүһі']))).toEqual(['ӘҒҚҢӨҰҮҺІ']);
    expect(hits(splitHighlight('Информатика', ['ИНФОРМ']))).toEqual(['Информ']);
  });

  it('escapes regex metacharacters', () => {
    const text = 'f(x) = a.b*c+d? [1] x|y ^ $ \\ {2}';
    for (const term of ['(x)', 'a.b*c+d?', '[1]', 'x|y', '^ $', '\\ {2}']) {
      expect(hits(splitHighlight(text, [term])), term).toEqual([term]);
    }
    expect(splitHighlight('abc', ['.*'])).toEqual([{ text: 'abc', hit: false }]);
    expect(splitHighlight('a.c abc', ['a.c'])[0]).toEqual({ text: 'a.c', hit: true });
    expect(hits(splitHighlight('a.c abc', ['a.c']))).toEqual(['a.c']);
  });

  it('handles overlapping and nested terms without duplicating text', () => {
    const s = splitHighlight('machine learning model', ['machine', 'machine learning', 'learn']);
    expect(hits(s)).toEqual(['machine learning']);
    expect(join(s)).toBe('machine learning model');
    const o = splitHighlight('abcd', ['abc', 'bcd']);
    expect(join(o)).toBe('abcd');
    expect(hits(o)).toEqual(['abc']);
  });

  it('merges adjacent hits and drops duplicate terms', () => {
    expect(splitHighlight('++++', ['++', '++'])).toEqual([{ text: '++++', hit: true }]);
    expect(splitHighlight('abab', ['ab', 'ab', 'AB'])).toEqual([
      { text: 'ab', hit: true },
      { text: 'ab', hit: false },
    ]);
  });

  it('never produces HTML, only text segments', () => {
    const s = splitHighlight('<b>bold</b> tag', ['bold']);
    expect(join(s)).toBe('<b>bold</b> tag');
    expect(hits(s)).toEqual(['bold']);
  });
});

describe('splitHighlight with hyphen and slash', () => {
  it('does not throw and matches literally', () => {
    expect(hits(splitHighlight('state-of-the-art and/or', ['state-of', 'and/or']))).toEqual(['state-of', 'and/or']);
  });
});

describe('splitHighlight word start', () => {
  it('short terms do not mark inside words', () => {
    expect(hits(splitHighlight('Against maintaining quality', ['ai', 'it']))).toEqual([]);
    expect(hits(splitHighlight('AI and ML in AI-driven ai.', ['AI', 'ML']))).toEqual(['AI', 'ML', 'AI', 'ai']);
    expect(hits(splitHighlight('ИТ в информатике, ИТ-сфера, обитает', ['ИТ']))).toEqual(['ИТ', 'ИТ']);
  });
  it('allows suffixes (stems) for Kazakh and Russian', () => {
    expect(hits(splitHighlight('қазақстандағы және Қазақша', ['қазақ']))).toEqual(['қазақ', 'Қазақ']);
    expect(hits(splitHighlight('нейрондық желілер', ['нейрон']))).toEqual(['нейрон']);
  });
  it('word start considers every Kazakh letter', () => {
    for (const ch of ['ә', 'ғ', 'қ', 'ң', 'ө', 'ұ', 'ү', 'һ', 'і']) {
      const t = `${ch}${ch}x`;
      expect(hits(splitHighlight(`${t} a${t} ${t.toUpperCase()}`, [t])), ch).toEqual([t, t.toUpperCase()]);
    }
  });
  it('digits count as word characters', () => {
    expect(hits(splitHighlight('3d 23d 3D', ['3d']))).toEqual(['3d', '3D']);
  });
  it('NFC-normalises text and terms', () => {
    const decomposed = 'e\u0301cole';
    const s = splitHighlight(decomposed, ['\u00e9c']);
    expect(join(s)).toBe(decomposed.normalize('NFC'));
    expect(hits(s)).toEqual(['\u00e9c']);
  });
});

describe('splitHighlight case-folding limit', () => {
  it('documents that only simple case folding is applied', () => {
    expect(hits(splitHighlight('İstanbul', ['istanbul']))).toEqual([]);
    expect(hits(splitHighlight('STRASSE', ['straße']))).toEqual([]);
    expect(hits(splitHighlight('Straße', ['STRAßE']))).toEqual(['Straße']);
  });
});
