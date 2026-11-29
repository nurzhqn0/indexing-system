// Small in-memory LRU keyed by question, so Back from a cited article restores the answer without
// a new LLM call. Memory only: a page reload empties it.
export function createCache(max = 10) {
  const map = new Map();
  return {
    get(key) {
      if (!map.has(key)) return null;
      const v = map.get(key);
      map.delete(key);
      map.set(key, v); // most recently used goes last
      return v;
    },
    set(key, value) {
      map.delete(key);
      map.set(key, value);
      while (map.size > max) map.delete(map.keys().next().value);
    },
    get size() {
      return map.size;
    },
  };
}

export const askCache = createCache(10);
