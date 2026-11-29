import { describe, it, expect } from 'vitest';
import { insertAtCaret, QUERY_TEMPLATES } from './queryBuilder.js';

describe('insertAtCaret', () => {
  it('field template into an empty field: caret between the parentheses', () => {
    expect(insertAtCaret('', 0, 0, 'TITLE()')).toEqual({ value: 'TITLE()', caret: 6 });
  });
  it('adds a space before the template after a word, none after a space or "("', () => {
    expect(insertAtCaret('robot', 5, 5, 'AND')).toEqual({ value: 'robot AND ', caret: 10 });
    expect(insertAtCaret('robot ', 6, 6, 'AUTH()')).toEqual({ value: 'robot AUTH()', caret: 11 });
    expect(insertAtCaret('TITLE()', 6, 6, 'AUTH()')).toEqual({ value: 'TITLE(AUTH())', caret: 11 });
  });
  it('operators leave the caret after a trailing space and reuse an existing space', () => {
    expect(insertAtCaret('a  b', 2, 2, 'OR')).toEqual({ value: 'a OR b', caret: 5 });
    expect(insertAtCaret('a b', 1, 1, 'AND NOT')).toEqual({ value: 'a AND NOT b', caret: 10 });
    expect(insertAtCaret('', 0, 0, 'PUBYEAR >')).toEqual({ value: 'PUBYEAR > ', caret: 10 });
  });
  it('replaces the selection', () => {
    expect(insertAtCaret('abc def', 0, 3, 'TITLE()')).toEqual({ value: 'TITLE() def', caret: 6 });
    expect(insertAtCaret('abc def', 7, 4, 'OR')).toEqual({ value: 'abc OR ', caret: 7 });
  });
  it('Cyrillic and Kazakh text, caret in the middle', () => {
    const r = insertAtCaret('қазақ тілі', 5, 5, 'LANGUAGE()');
    expect(r).toEqual({ value: 'қазақ LANGUAGE() тілі', caret: 15 });
    expect(r.value.slice(r.caret - 1, r.caret + 1)).toBe('()');
  });
  it('clamps bad offsets and tolerates a null value', () => {
    expect(insertAtCaret('ab', 99, 99, 'AND')).toEqual({ value: 'ab AND ', caret: 7 });
    expect(insertAtCaret(null, undefined, undefined, 'OR')).toEqual({ value: 'OR ', caret: 3 });
  });
  it('lists the eight templates of the spec', () => {
    expect(QUERY_TEMPLATES).toEqual(['TITLE()', 'AUTH()', 'PUBYEAR >', 'LANGUAGE()', 'SRCTITLE()', 'AND', 'OR', 'AND NOT']);
  });
});
