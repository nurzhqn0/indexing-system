import { describe, it, expect } from 'vitest';
import { decodeEntities, paragraphs } from './articleText.js';

describe('decodeEntities', () => {
  it('decodes the entities found in the harvested metadata', () => {
    expect(decodeEntities('a&nbsp;b &lt;c&gt; d &amp; e')).toBe('a b <c> d & e');
  });
  it('is not double-decoding and ignores unknown entities', () => {
    expect(decodeEntities('&amp;lt; &foo;')).toBe('&lt; &foo;');
  });
  it('returns an empty string for non-strings', () => {
    expect(decodeEntities(null)).toBe('');
    expect(decodeEntities(undefined)).toBe('');
  });
  it('never produces markup that is rendered: the result is plain text', () => {
    expect(decodeEntities('&lt;img src=x&gt;')).toBe('<img src=x>');
  });
});

describe('paragraphs', () => {
  it('splits on line breaks and drops empty ones', () => {
    expect(paragraphs('one\n\ntwo\n three ')).toEqual(['one', 'two', 'three']);
  });
  it('gives one paragraph without breaks and none for empty input', () => {
    expect(paragraphs('just one')).toEqual(['just one']);
    expect(paragraphs('')).toEqual([]);
    expect(paragraphs(undefined)).toEqual([]);
  });
});
