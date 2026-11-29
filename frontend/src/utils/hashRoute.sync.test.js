import { describe, it, expect, vi, afterEach } from 'vitest';
import { watch, nextTick } from 'vue';
import { createHashRoute } from './hashRoute.js';

afterEach(() => vi.unstubAllGlobals());

function setup() {
  vi.stubGlobal('location', { hash: '#/articles?q=a' });
  const r = createHashRoute();
  let runs = 0;
  watch(() => r.route.value.query, () => runs++, { deep: true });
  return { r, runs: () => runs };
}

describe('createHashRoute', () => {
  it('one watcher run per navigate, even when hashchange follows', async () => {
    const { r, runs } = setup();
    r.navigate('articles', {}, { q: 'b', mode: 'simple' });
    await nextTick();
    r.sync(); // the browser's hashchange for the same hash
    await nextTick();
    expect(runs()).toBe(1);
    expect(r.route.value.query.q).toBe('b');
  });

  it('navigating to the same hash re-publishes exactly once', async () => {
    const { r, runs } = setup();
    r.navigate('articles', {}, { q: 'b' });
    await nextTick();
    r.navigate('articles', {}, { q: 'b' });
    await nextTick();
    r.sync();
    await nextTick();
    expect(runs()).toBe(2);
  });

  it('back/forward (location changed outside navigate) syncs once', async () => {
    const { r, runs } = setup();
    location.hash = '#/articles?q=z';
    r.sync();
    r.sync();
    await nextTick();
    expect(runs()).toBe(1);
    expect(r.route.value.query.q).toBe('z');
  });

  it('home scope switch: one publication per navigate and the hash carries the scope', async () => {
    vi.stubGlobal('location', { hash: '#/' });
    const r = createHashRoute();
    let runs = 0;
    watch(() => r.route.value, () => runs++);
    r.navigate('home', {}, { scope: 'authors' });
    await nextTick();
    r.sync(); // hashchange for the same hash
    await nextTick();
    expect(runs).toBe(1);
    expect(location.hash).toBe('#/?scope=authors');
    expect(r.route.value).toEqual({ name: 'home', params: {}, query: { scope: 'authors' } });
    r.navigate('home', {}, {}); // back to articles
    await nextTick();
    expect(location.hash).toBe('#/');
    expect(runs).toBe(2);
  });
});
