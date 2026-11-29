import { describe, it, expect, vi, afterEach } from 'vitest';
import { apiPost, ApiError } from './api.js';
import { errorText } from './errors.js';
import { translations } from '../i18n/translations.js';

afterEach(() => vi.unstubAllGlobals());

describe('POST /api/ask client behaviour (mocked fetch)', () => {
  it('503 becomes ApiError(503) with the server detail', async () => {
    const f = vi.fn(async () => ({ ok: false, status: 503, json: async () => ({ detail: 'LLM unavailable: no key' }) }));
    vi.stubGlobal('fetch', f);
    const e = await apiPost('/api/ask', { question: 'abc' }, { timeoutMs: 45000 }).catch((x) => x);
    expect(e).toBeInstanceOf(ApiError);
    expect(e.status).toBe(503);
    expect(e.message).toBe('LLM unavailable: no key');
    expect(f).toHaveBeenCalledTimes(1);
    expect(JSON.parse(f.mock.calls[0][1].body)).toEqual({ question: 'abc' });
  });

  it('422 message is shown, abort is silent', () => {
    const t = translations.en;
    expect(errorText(t, new ApiError(422, 'too short'))).toBe('too short');
    expect(errorText(t, new ApiError(0, 'aborted'))).toBe('');
  });

  it('caller abort rejects with aborted', async () => {
    vi.stubGlobal('fetch', (url, { signal }) => new Promise((_, rej) => signal.addEventListener('abort', () => rej(new DOMException('x', 'AbortError')))));
    const ctl = new AbortController();
    const p = apiPost('/api/ask', { question: 'abc' }, { signal: ctl.signal });
    ctl.abort();
    expect((await p.catch((x) => x)).message).toBe('aborted');
  });

  it('all ask strings exist in kk, ru and en', () => {
    const keys = Object.keys(translations.en).filter((k) => k.startsWith('ask'));
    expect(keys.length).toBeGreaterThan(20);
    for (const l of ['kk', 'ru', 'en']) for (const k of keys) expect(translations[l][k], `${l}.${k}`).toBeTruthy();
  });
});
