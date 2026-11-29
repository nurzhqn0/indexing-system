import { describe, it, expect, vi, afterEach } from 'vitest';
import { apiGet, apiPost, ApiError } from './api.js';

const json = (status, body) => ({ ok: status >= 200 && status < 300, status, json: async () => body });

afterEach(() => vi.unstubAllGlobals());

function mockFetch(impl) {
  const f = vi.fn(impl);
  vi.stubGlobal('fetch', f);
  return f;
}

async function catchErr(p) {
  try {
    await p;
  } catch (e) {
    return e;
  }
  throw new Error('did not throw');
}

describe('apiGet', () => {
  it('returns parsed JSON on 2xx', async () => {
    mockFetch(async () => json(200, { a: 1 }));
    expect(await apiGet('/x')).toEqual({ a: 1 });
  });

  it('skips null, undefined and empty params and encodes the rest', async () => {
    const f = mockFetch(async () => json(200, {}));
    await apiGet('/x', { q: 'a b&c', n: 0, e: '', z: null, u: undefined });
    expect(f.mock.calls[0][0]).toBe('/x?q=a+b%26c&n=0');
  });

  it('adds no "?" when there are no params', async () => {
    const f = mockFetch(async () => json(200, {}));
    await apiGet('/x', { q: '' });
    expect(f.mock.calls[0][0]).toBe('/x');
  });

  it('detail string -> message', async () => {
    mockFetch(async () => json(404, { detail: 'Article not found' }));
    const e = await catchErr(apiGet('/x'));
    expect(e).toBeInstanceOf(ApiError);
    expect([e.status, e.message]).toEqual([404, 'Article not found']);
  });

  it('detail array -> msgs joined', async () => {
    mockFetch(async () => json(422, { detail: [{ msg: 'one' }, { msg: 'two' }] }));
    const e = await catchErr(apiGet('/x'));
    expect([e.status, e.message]).toEqual([422, 'one; two']);
  });

  it('error + position', async () => {
    mockFetch(async () => json(400, { error: 'bad token', position: 13 }));
    const e = await catchErr(apiGet('/x'));
    expect([e.status, e.message, e.position]).toEqual([400, 'bad token', 13]);
  });

  it('non-JSON body -> HTTP <status>', async () => {
    mockFetch(async () => ({ ok: false, status: 502, json: async () => { throw new Error('x'); } }));
    const e = await catchErr(apiGet('/x'));
    expect([e.status, e.message]).toEqual([502, 'HTTP 502']);
  });

  it('non-JSON body after a caller abort -> "aborted", not HTTP <status>', async () => {
    const ctl = new AbortController();
    mockFetch(async () => ({
      ok: false,
      status: 200,
      json: async () => { ctl.abort(); throw new Error('aborted body'); },
    }));
    const e = await catchErr(apiGet('/x', {}, { signal: ctl.signal }));
    expect([e.status, e.message]).toEqual([0, 'aborted']);
  });

  it('non-JSON success body after timeout -> "timeout"', async () => {
    mockFetch(async () => ({
      ok: true,
      status: 200,
      json: () => new Promise((_, rej) => setTimeout(() => rej(new Error('cut')), 40)),
    }));
    const e = await catchErr(apiGet('/x', {}, { timeoutMs: 10 }));
    expect([e.status, e.message]).toEqual([0, 'timeout']);
  });

  it('network failure -> status 0 "network"', async () => {
    mockFetch(async () => { throw new TypeError('Failed to fetch'); });
    const e = await catchErr(apiGet('/x'));
    expect([e.status, e.message]).toEqual([0, 'network']);
  });

  const hangUntilAbort = (url, init) =>
    new Promise((_, reject) => {
      init.signal.addEventListener('abort', () => reject(init.signal.reason));
    });

  it('timeout -> status 0 "timeout"', async () => {
    mockFetch(hangUntilAbort);
    const e = await catchErr(apiGet('/x', {}, { timeoutMs: 20 }));
    expect([e.status, e.message]).toEqual([0, 'timeout']);
  });

  it('caller abort -> status 0 "aborted"', async () => {
    mockFetch(hangUntilAbort);
    const ctl = new AbortController();
    const p = catchErr(apiGet('/x', {}, { signal: ctl.signal }));
    ctl.abort();
    const e = await p;
    expect([e.status, e.message]).toEqual([0, 'aborted']);
  });
});

describe('without AbortSignal.any', () => {
  it('combines signals manually; caller abort still reported', async () => {
    const orig = AbortSignal.any;
    AbortSignal.any = undefined;
    try {
      mockFetch((url, init) => new Promise((_, reject) => {
        init.signal.addEventListener('abort', () => reject(init.signal.reason));
      }));
      const ctl = new AbortController();
      const p = catchErr(apiGet('/x', {}, { signal: ctl.signal }));
      ctl.abort();
      expect((await p).message).toBe('aborted');

      const e = await catchErr(apiGet('/x', {}, { timeoutMs: 20, signal: new AbortController().signal }));
      expect([e.status, e.message]).toEqual([0, 'timeout']);
    } finally {
      AbortSignal.any = orig;
    }
  });
});

describe('apiPost', () => {
  it('sends JSON body and returns JSON', async () => {
    const f = mockFetch(async () => json(200, { ok: true }));
    expect(await apiPost('/ask', { question: 'hi there' })).toEqual({ ok: true });
    const [url, init] = f.mock.calls[0];
    expect(url).toBe('/ask');
    expect(init.method).toBe('POST');
    expect(init.headers['Content-Type']).toBe('application/json');
    expect(JSON.parse(init.body)).toEqual({ question: 'hi there' });
  });

  it('503 detail -> ApiError', async () => {
    mockFetch(async () => json(503, { detail: 'LLM unavailable' }));
    const e = await catchErr(apiPost('/ask', {}));
    expect([e.status, e.message]).toEqual([503, 'LLM unavailable']);
  });
});
