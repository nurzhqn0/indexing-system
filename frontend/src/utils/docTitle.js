// Document title: "<page> · <app>"; detail pages (article, author) use their own name as the page part.
const MAX_DETAIL = 80;

export function buildDocTitle(page, app, detail = '') {
  let d = String(detail || '').replace(/\s+/g, ' ').trim();
  if (d.length > MAX_DETAIL) d = `${d.slice(0, MAX_DETAIL - 1).trimEnd()}…`;
  return `${d || page} · ${app}`;
}
