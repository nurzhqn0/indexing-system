// Pure helpers for the author views (contract: docs/stages/F_api.md, /api/authors).

// /api/authors gives variants as [str]; /api/authors/{id} as [{raw_name, papers}].
// Both become [{name, papers}] with papers = null when the count is unknown.
export function normalizeVariants(v) {
  if (!Array.isArray(v)) return [];
  return v
    .map((x) => (typeof x === 'string' ? { name: x, papers: null } : { name: x?.raw_name, papers: x?.papers ?? null }))
    .filter((x) => x.name);
}

// Group papers by year, newest first; papers without a year form a last group with year = null.
export function groupByYear(papers) {
  const by = new Map();
  for (const p of papers || []) {
    const y = p.year ?? null;
    if (!by.has(y)) by.set(y, []);
    by.get(y).push(p);
  }
  const years = [...by.keys()].filter((y) => y !== null).sort((a, b) => b - a);
  if (by.has(null)) years.push(null);
  return years.map((year) => ({ year, papers: by.get(year) }));
}
