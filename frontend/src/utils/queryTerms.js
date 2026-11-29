// Terms of a query worth marking in result titles (plain words and quoted phrases, no syntax).
const CLAUSES = [
  /\bNOT\s+[A-Z-]+\([^)]*\)/gi, // excluded
  /\b(?:PUBYEAR\s*[<>=]+\s*\d+|(?:LANGUAGE|SRCTITLE|DOI|AUTH|AUTHOR-NAME)\([^)]*\))/gi, // not about the title
];
const SYNTAX = new Set(['and', 'or', 'not', 'title', 'abs', 'key', 'title-abs-key', 'title-abs']);

export function highlightTerms(query, mode = 'simple') {
  let q = String(query ?? '');
  if (mode === 'advanced') for (const re of CLAUSES) q = q.replace(re, ' ');
  const out = [];
  for (const m of q.matchAll(/"([^"]+)"|[\p{L}\p{N}][\p{L}\p{N}-]*/gu)) {
    const term = (m[1] ?? m[0]).trim();
    if (mode === 'advanced' && m[1] === undefined && SYNTAX.has(term.toLowerCase())) continue;
    if ([...term].length >= 2 && !out.includes(term)) out.push(term);
  }
  return out;
}
