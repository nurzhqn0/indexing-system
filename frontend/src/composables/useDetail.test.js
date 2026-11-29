import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../utils/api.js', () => ({ apiGet: vi.fn() }));
import { apiGet } from '../utils/api.js';
import { useDetail } from './useDetail.js';

const t = () => ({ errNotFound: 'nf', errServer: 'srv', errNetwork: 'net', errTimeout: 'to' });
const deferred = () => {
  let resolve, reject;
  const promise = new Promise((a, b) => { resolve = a; reject = b; });
  return { promise, resolve, reject };
};

beforeEach(() => {
  apiGet.mockReset();
});

describe('useDetail', () => {
  it('makes one request per load and stores the data', async () => {
    apiGet.mockResolvedValue({ id: 1 });
    const d = useDetail(() => '/api/articles/1', t);
    await d.load();
    expect(apiGet).toHaveBeenCalledTimes(1);
    expect(apiGet.mock.calls[0][0]).toBe('/api/articles/1');
    expect(d.data.value).toEqual({ id: 1 });
    expect(d.loading.value).toBe(false);
  });

  it('ignores a stale response that arrives after a newer load', async () => {
    const a = deferred();
    const b = deferred();
    apiGet.mockReturnValueOnce(a.promise).mockReturnValueOnce(b.promise);
    let path = '/a';
    const d = useDetail(() => path, t);
    const p1 = d.load();
    path = '/b';
    const p2 = d.load();
    b.resolve({ id: 'b' });
    await p2;
    a.resolve({ id: 'a' });
    await p1;
    expect(d.data.value).toEqual({ id: 'b' });
    expect(d.loading.value).toBe(false);
  });

  it('aborts the previous request when a new one starts', async () => {
    apiGet.mockReturnValue(new Promise(() => {}));
    const d = useDetail(() => '/x', t);
    d.load();
    d.load();
    expect(apiGet.mock.calls[0][2].signal.aborted).toBe(true);
    expect(apiGet.mock.calls[1][2].signal.aborted).toBe(false);
  });

  it('keeps the status of an error and ignores aborted ones', async () => {
    apiGet.mockRejectedValueOnce(Object.assign(new Error('x'), { status: 404 }));
    const d = useDetail(() => '/x', t);
    await d.load();
    expect(d.error.value).toEqual({ status: 404, text: 'nf' });
    expect(d.data.value).toBe(null);

    apiGet.mockRejectedValueOnce(Object.assign(new Error('aborted'), { status: 0 }));
    await d.load();
    expect(d.error.value).toBe(null);
  });

  it('calls onReset on every load', async () => {
    apiGet.mockResolvedValue({});
    const reset = vi.fn();
    const d = useDetail(() => '/x', t, reset);
    await d.load();
    await d.load();
    expect(reset).toHaveBeenCalledTimes(2);
  });
});
