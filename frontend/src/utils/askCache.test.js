import { describe, it, expect } from 'vitest';
import { createCache } from './askCache.js';

describe('createCache', () => {
  it('returns stored values and null for misses', () => {
    const c = createCache(3);
    c.set('a', 1);
    expect(c.get('a')).toBe(1);
    expect(c.get('b')).toBeNull();
  });
  it('is bounded and evicts the least recently used', () => {
    const c = createCache(2);
    c.set('a', 1);
    c.set('b', 2);
    c.get('a'); // a is now fresher than b
    c.set('c', 3);
    expect(c.size).toBe(2);
    expect(c.get('b')).toBeNull();
    expect(c.get('a')).toBe(1);
    expect(c.get('c')).toBe(3);
  });
  it('overwriting a key does not grow the cache', () => {
    const c = createCache(2);
    c.set('a', 1);
    c.set('a', 2);
    expect(c.size).toBe(1);
    expect(c.get('a')).toBe(2);
  });
});
