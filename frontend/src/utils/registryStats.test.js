import { describe, it, expect } from 'vitest';
import { computeRegistryStats } from './registryStats.js';
import { journals } from './searchEngine.js';

describe('computeRegistryStats', () => {
  it('counts levels, IT/CS and shares', () => {
    const s = computeRegistryStats([
      { level: '2', is_itcs: true }, { level: '1', is_itcs: false }, { level: '2', is_itcs: false }, { level: 3, is_itcs: true },
    ]);
    expect(s.total).toBe(4);
    expect(s.itcs).toBe(2);
    expect(s.levels).toEqual([
      { level: '1', count: 1, share: 0.25 },
      { level: '2', count: 2, share: 0.5 },
      { level: '3', count: 1, share: 0.25 },
    ]);
    expect(s.max).toBe(2);
  });
  it('sorts levels numerically and handles empty input', () => {
    expect(computeRegistryStats([{ level: '10' }, { level: '9' }]).levels.map((l) => l.level)).toEqual(['9', '10']);
    expect(computeRegistryStats([])).toEqual({ total: 0, itcs: 0, levels: [], max: 0 });
    expect(computeRegistryStats(null).total).toBe(0);
  });
  it('the real registry: level counts add up to the total', () => {
    const s = computeRegistryStats(journals);
    expect(s.total).toBe(journals.length);
    expect(s.levels.reduce((n, l) => n + l.count, 0)).toBe(s.total);
    expect(s.itcs).toBe(journals.filter((j) => j.is_itcs).length);
  });
});
