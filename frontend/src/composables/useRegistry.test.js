import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('../utils/api.js', () => ({ apiGet: vi.fn() }));
import { apiGet } from '../utils/api.js';
import { paramsFromQuery, queryFromParams, useRegistry } from './useRegistry.js';
import { searchClient } from '../utils/searchEngine.js';

beforeEach(() => {
  apiGet.mockReset();
});

describe('registry params <-> route query', () => {
  it('defaults', () => {
    expect(paramsFromQuery({})).toEqual({ q: '', level: 'all', subject: 'all', method: 'hybrid', itCsOnly: false });
    expect(queryFromParams(paramsFromQuery({}))).toEqual({});
  });

  it('round trips every key', () => {
    const q = { q: 'astana', level: '2', subject: 'заң', method: 'trgm', itcs: '1' };
    expect(queryFromParams(paramsFromQuery(q))).toEqual(q);
  });
});

describe('useRegistry', () => {
  it('start: health is checked before the first search, so a deep link uses the API', async () => {
    const order = [];
    apiGet.mockImplementation(async (path) => {
      order.push(path);
      if (path === '/health') { await new Promise((r) => setTimeout(r, 30)); return { status: 'ok', journals: 243, articles: 1 }; }
      return { results: [], method: 'hybrid' };
    });
    const r = useRegistry({ navigate: vi.fn() });
    await r.start({ name: 'journals', params: {}, query: { q: 'astana' } });
    expect(order).toEqual(['/health', '/api/search']);
    order.length = 0;
    await r.start({ name: 'status', params: {}, query: { q: '2707-9031' } });
    expect(order).toEqual(['/health', '/api/status']);
  });

  it('journals route without API: client fallback, one search per applyRoute, no network', async () => {
    apiGet.mockImplementation(async () => { throw new Error('offline'); });
    const nav = vi.fn();
    const r = useRegistry({ navigate: nav });
    await r.checkHealth();
    expect(r.apiConnected.value).toBe(false);
    apiGet.mockClear();
    await r.applyRoute({ name: 'journals', params: {}, query: { q: 'Astana' } });
    expect(apiGet).not.toHaveBeenCalled();
    expect(r.totalResults.value).toBeGreaterThan(0);
    expect(r.currentSearchParams.value.q).toBe('Astana');
  });

  it('journals route with API: one /api/search request with the 30 s timeout', async () => {
    apiGet.mockImplementation(async (path) => (path === '/health' ? { status: 'ok', journals: 243, articles: 444 } : { results: [], method: 'hybrid' }));
    const r = useRegistry({ navigate: vi.fn() });
    await r.checkHealth();
    expect(r.health.value.articles).toBe(444);
    apiGet.mockClear();
    await r.applyRoute({ name: 'journals', params: {}, query: { q: 'math', method: 'fts' } });
    expect(apiGet).toHaveBeenCalledTimes(1);
    expect(apiGet).toHaveBeenCalledWith('/api/search', { q: 'math', method: 'fts', limit: 50 }, { timeoutMs: 30000 });
  });

  it('status route runs the check only when q is present; stats runs nothing', async () => {
    apiGet.mockImplementation(async () => { throw new Error('offline'); });
    const r = useRegistry({ navigate: vi.fn() });
    await r.applyRoute({ name: 'status', params: {}, query: {} });
    expect(r.statusResult.value).toBe(null);
    await r.applyRoute({ name: 'status', params: {}, query: { q: '2707-9031' } });
    expect(r.statusResult.value).not.toBe(null);
    apiGet.mockClear();
    await r.applyRoute({ name: 'stats', params: {}, query: {} });
    expect(apiGet).not.toHaveBeenCalled();
  });

  it('user actions navigate instead of searching directly', () => {
    const nav = vi.fn();
    const r = useRegistry({ navigate: nav });
    r.submitSearch({ q: 'x', level: '1', subject: 'all', method: 'hybrid', itCsOnly: true });
    expect(nav).toHaveBeenCalledWith('journals', {}, { q: 'x', level: '1', itcs: '1' });
    r.selectedJournal.value = { title: 'J' };
    r.checkStatusFromCard('J');
    expect(r.selectedJournal.value).toBe(null);
    expect(nav).toHaveBeenLastCalledWith('status', {}, { q: 'J' });
  });

  it('apiConnected is unknown (null) until the health check answers, then true or false', async () => {
    apiGet.mockImplementation(async () => ({ status: 'ok', journals: 1, articles: 2 }));
    const r = useRegistry({ navigate: vi.fn() });
    expect(r.apiConnected.value).toBe(null);
    await r.checkHealth();
    expect(r.apiConnected.value).toBe(true);
    apiGet.mockImplementation(async () => { throw new Error('offline'); });
    const r2 = useRegistry({ navigate: vi.fn() });
    const p = r2.checkHealth();
    expect(r2.apiConnected.value).toBe(null);
    await p;
    expect(r2.apiConnected.value).toBe(false);
  });

  it('start: loading is on while health is pending on #/journals, so no "0 results" flash', async () => {
    let release;
    apiGet.mockImplementation(async (path) => {
      if (path === '/health') { await new Promise((r) => { release = r; }); return { status: 'ok' }; }
      return { results: [], method: 'hybrid' };
    });
    const r = useRegistry({ navigate: vi.fn() });
    const p = r.start({ name: 'journals', params: {}, query: { q: 'astana' } });
    expect(r.loading.value).toBe(true);
    release();
    await p;
    expect(r.loading.value).toBe(false);
    // status with q: the same for its own flag; status without q and other routes stay idle
    const r2 = useRegistry({ navigate: vi.fn() });
    const p2 = r2.start({ name: 'status', params: {}, query: { q: '2707-9031' } });
    expect(r2.statusLoading.value).toBe(true);
    expect(r2.loading.value).toBe(false);
    release();
    await p2;
    const r3 = useRegistry({ navigate: vi.fn() });
    const p3 = r3.start({ name: 'stats', params: {}, query: {} });
    expect(r3.loading.value).toBe(false);
    release();
    await p3;
  });

  it('start: a navigation during the health wait wins; the stale startup route is not applied', async () => {
    let release;
    apiGet.mockImplementation(async (path) => {
      if (path === '/health') { await new Promise((r) => { release = r; }); return { status: 'ok' }; }
      return { results: [], method: 'hybrid' };
    });
    const r = useRegistry({ navigate: vi.fn() });
    const p = r.start({ name: 'journals', params: {}, query: { q: 'old' } });
    await r.applyRoute({ name: 'journals', params: {}, query: { q: 'newer' } }); // user searched while waiting
    release();
    await p;
    expect(r.currentSearchParams.value.q).toBe('newer');
    expect(apiGet.mock.calls.some(([path, params]) => path === '/api/search' && params.q === 'old')).toBe(false);
    expect(r.loading.value).toBe(false);
  });

  it('start: navigating to a page without a request clears the loading flag and applies nothing', async () => {
    let release;
    apiGet.mockImplementation(async (path) => {
      if (path === '/health') { await new Promise((r) => { release = r; }); return { status: 'ok' }; }
      return { results: [] };
    });
    let current = { name: 'journals', params: {}, query: { q: 'old' } };
    const r = useRegistry({ navigate: vi.fn() });
    const p = r.start(() => current);
    current = { name: 'ask', params: {}, query: {} };
    release();
    await p;
    expect(r.loading.value).toBe(false);
    expect(apiGet.mock.calls.map(([path]) => path)).toEqual(['/health']);
  });

  it('start: the current route is applied when the route changed to another request page without a request yet', async () => {
    let release;
    apiGet.mockImplementation(async (path) => {
      if (path === '/health') { await new Promise((r) => { release = r; }); return { status: 'ok' }; }
      return { results: [], method: 'hybrid' };
    });
    let current = { name: 'stats', params: {}, query: {} };
    const r = useRegistry({ navigate: vi.fn() });
    const p = r.start(() => current);
    current = { name: 'journals', params: {}, query: { q: 'late' } };
    release();
    await p;
    expect(apiGet).toHaveBeenCalledWith('/api/search', expect.objectContaining({ q: 'late' }), expect.anything());
  });

  it('prepare (called during App setup): loading from the first paint for journals / status with q only', () => {
    const r = useRegistry({ navigate: vi.fn() });
    r.prepare({ name: 'home', params: {}, query: {} });
    r.prepare({ name: 'status', params: {}, query: {} });
    expect(r.loading.value || r.statusLoading.value).toBe(false);
    r.prepare({ name: 'journals', params: {}, query: {} });
    expect(r.loading.value).toBe(true);
    r.prepare({ name: 'status', params: {}, query: { q: 'x' } });
    expect(r.statusLoading.value).toBe(true);
  });

  it('journals route with API: the subject filter applies to a text search', async () => {
    const hits = searchClient('journal', { pageSize: 243 }).items;
    const bio = hits.find((j) => j.subject.toLowerCase().includes('биолог'));
    const other = hits.find((j) => !j.subject.toLowerCase().includes('биолог'));
    apiGet.mockImplementation(async (path) => (path === '/health'
      ? { status: 'ok' }
      : { results: [bio, other].map((j) => ({ journal_id: j.journal_id, title: j.title })), method: 'hybrid' }));
    const r = useRegistry({ navigate: vi.fn() });
    await r.checkHealth();
    await r.applyRoute({ name: 'journals', params: {}, query: { q: 'journal', subject: 'биолог' } });
    expect(r.displayedItems.value.map((j) => j.journal_id)).toEqual([bio.journal_id]);
    expect(r.totalResults.value).toBe(1);
  });

  it('an open journal dialog closes when the route changes without a click (Back)', async () => {
    apiGet.mockImplementation(async () => { throw new Error('offline'); });
    for (const name of ['journals', 'status', 'home']) {
      const r = useRegistry({ navigate: vi.fn() });
      r.openJournalCard({ title: 'J' });
      await r.applyRoute({ name, params: {}, query: {} });
      expect(r.selectedJournal.value, name).toBe(null);
    }
  });

  it('a status answer from the API has the details its card shows', async () => {
    const listed = searchClient('Gumilyov Journal of History').items[0];
    const order = '13.02.2026 ж. № 117 бұйрық';
    apiGet.mockImplementation(async (path) => (path === '/health'
      ? { status: 'ok' }
      : { found: true, journal_id: listed.journal_id, title: listed.title, source: { order_ref: order } }));
    const r = useRegistry({ navigate: vi.fn() });
    await r.checkHealth();
    await r.applyRoute({ name: 'status', params: {}, query: { q: 'x' } });
    expect(r.statusResult.value).toMatchObject({ found: true, order, subject: listed.subject, inclusion: listed.inclusion, query: 'x' });
  });

  it('every page of the full journal list has journals', async () => {
    apiGet.mockImplementation(async () => { throw new Error('offline'); });
    const r = useRegistry({ navigate: vi.fn() });
    await r.applyRoute({ name: 'journals', params: {}, query: {} });
    const seen = new Set();
    for (let page = 1; page <= r.totalPages.value; page++) {
      r.handlePageChange(page);
      r.displayedItems.value.forEach((j) => seen.add(j.journal_id));
    }
    expect(seen.size).toBe(r.totalResults.value);
  });

  it('a status answer goes away with its query (Back to the empty form)', async () => {
    apiGet.mockImplementation(async () => { throw new Error('offline'); });
    const r = useRegistry({ navigate: vi.fn() });
    await r.applyRoute({ name: 'status', params: {}, query: { q: 'Nature' } });
    await r.applyRoute({ name: 'status', params: {}, query: {} });
    expect(r.statusResult.value).toBe(null);
  });
});
