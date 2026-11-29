// Helpers for the advanced (Scopus-style) query box.

export const FIELD_CODES = [
  'TITLE', 'ABS', 'KEY', 'TITLE-ABS-KEY', 'TITLE-ABS', 'AUTH', 'AUTHOR-NAME',
  'SRCTITLE', 'DOI', 'LANGUAGE', 'PUBYEAR',
];

export { ADVANCED_EXAMPLES as EXAMPLE_QUERIES } from './demoInputs.js';

// A line of spaces with "^" under the 0-based character offset `position` of `query`.
export function caretLine(query, position) {
  const len = Array.from(String(query ?? '')).length;
  const pos = Math.min(Math.max(Number(position) || 0, 0), len);
  return ' '.repeat(pos) + '^';
}

const FACET_CLAUSE = {
  year: (v) => `PUBYEAR = ${v}`,
  source: (v) => `SRCTITLE(${v})`,
  lang: (v) => `LANGUAGE(${v})`,
};

// Append a facet clause with AND. AND binds tighter than OR in this grammar, so a query that
// contains OR is wrapped in parentheses first to keep the facet applying to the whole query.
export function addFacet(query, kind, value) {
  const clause = FACET_CLAUSE[kind](value);
  const q = String(query ?? '').trim();
  if (!q) return clause;
  return /\bOR\b/i.test(q) ? `(${q}) AND ${clause}` : `${q} AND ${clause}`;
}
