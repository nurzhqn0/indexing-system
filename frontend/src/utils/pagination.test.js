import { describe, it, expect } from 'vitest';
import { pageWindow } from './pagination.js';

describe('pageWindow', () => {
  it('handles 0, 1 and small counts', () => {
    expect(pageWindow(1, 0)).toEqual([]);
    expect(pageWindow(1, -3)).toEqual([]);
    expect(pageWindow(1, 1)).toEqual([1]);
    expect(pageWindow(2, 3)).toEqual([1, 2, 3]);
    expect(pageWindow(4, 7)).toEqual([1, 2, 3, 4, 5, 6, 7]);
  });
  it('middle page of many', () => {
    expect(pageWindow(5, 20)).toEqual([1, '…', 4, 5, 6, '…', 20]);
    expect(pageWindow(10, 20)).toEqual([1, '…', 9, 10, 11, '…', 20]);
  });
  it('near the start and end keeps a constant length', () => {
    expect(pageWindow(1, 20)).toEqual([1, 2, 3, 4, 5, '…', 20]);
    expect(pageWindow(4, 20)).toEqual([1, 2, 3, 4, 5, '…', 20]);
    expect(pageWindow(20, 20)).toEqual([1, '…', 16, 17, 18, 19, 20]);
    expect(pageWindow(17, 20)).toEqual([1, '…', 16, 17, 18, 19, 20]);
  });
  it('never hides a single page behind an ellipsis', () => {
    for (let pages = 8; pages <= 30; pages++) {
      for (let p = 1; p <= pages; p++) {
        const w = pageWindow(p, pages);
        expect(w).toContain(p);
        expect(w[0]).toBe(1);
        expect(w.at(-1)).toBe(pages);
        expect(w.length).toBe(7);
        w.forEach((x, i) => {
          if (x === '…') expect(w[i + 1] - w[i - 1]).toBeGreaterThan(2);
        });
      }
    }
  });
  it('clamps out-of-range pages and supports siblings', () => {
    expect(pageWindow(99, 20)).toEqual(pageWindow(20, 20));
    expect(pageWindow(0, 20)).toEqual(pageWindow(1, 20));
    expect(pageWindow(10, 30, 2)).toEqual([1, '…', 8, 9, 10, 11, 12, '…', 30]);
  });
});
