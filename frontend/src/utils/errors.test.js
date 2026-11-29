import { describe, it, expect } from 'vitest';
import { errorText } from './errors.js';
import { ApiError } from './api.js';
import { translations } from '../i18n/translations.js';

const t = translations.en;

describe('errorText', () => {
  it('timeout', () => expect(errorText(t, new ApiError(0, 'timeout'))).toBe(t.errTimeout));
  it('network', () => expect(errorText(t, new ApiError(0, 'network'))).toBe(t.errNetwork));
  it('aborted is silent', () => expect(errorText(t, new ApiError(0, 'aborted'))).toBe(''));
  it('404', () => expect(errorText(t, new ApiError(404, 'x'))).toBe(t.errNotFound));
  it('400 uses server message', () => expect(errorText(t, new ApiError(400, 'Empty query'))).toBe('Empty query'));
  it('422 uses server message', () => expect(errorText(t, new ApiError(422, 'q must not be blank'))).toBe('q must not be blank'));
  it('400 without message falls back', () => expect(errorText(t, new ApiError(400, ''))).toBe(t.errServer));
  it('503 and 500', () => {
    expect(errorText(t, new ApiError(503, 'x'))).toBe(t.errServer);
    expect(errorText(t, new ApiError(500, 'x'))).toBe(t.errServer);
  });
  it('unknown error object', () => expect(errorText(t, new Error('boom'))).toBe(t.errServer));
  it('all locales define the strings', () => {
    for (const l of ['kk', 'ru', 'en']) {
      for (const k of ['tabArticles', 'tabAsk', 'tabAuthors', 'comingSoon', 'errTimeout', 'errNetwork', 'errNotFound', 'errServer']) {
        expect(translations[l][k], `${l}.${k}`).toBeTruthy();
      }
    }
  });
});
