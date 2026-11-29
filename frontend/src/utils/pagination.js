// Page numbers with ellipsis: pageWindow(5, 20) -> [1, '…', 4, 5, 6, '…', 20].
// An ellipsis is only used when it hides at least two pages.
export const ELLIPSIS = '…';

export function pageWindow(page, pages, siblings = 1) {
  const total = Math.floor(pages);
  if (!(total > 0)) return [];
  const range = (a, b) => Array.from({ length: b - a + 1 }, (_, i) => a + i);
  if (total <= siblings * 2 + 5) return range(1, total);
  const cur = Math.min(Math.max(Math.floor(page) || 1, 1), total);
  const left = Math.max(cur - siblings, 1);
  const right = Math.min(cur + siblings, total);
  const dotsLeft = left > 3;
  const dotsRight = right < total - 2;
  const edge = 3 + siblings * 2;
  if (!dotsLeft) return [...range(1, edge), ELLIPSIS, total];
  if (!dotsRight) return [1, ELLIPSIS, ...range(total - edge + 1, total)];
  return [1, ELLIPSIS, ...range(left, right), ELLIPSIS, total];
}
