// Active filters of the results pages, derived from the route query, and the helpers that remove one.

const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

// ---- Articles (advanced): facet clauses that addFacet() appended to the query -----------------------------
const CLAUSE = /PUBYEAR\s*=\s*(\d{4})|SRCTITLE\(([^()]*)\)|LANGUAGE\(([^()]*)\)/gi;

// "(a OR b)" -> "a OR b" when the first "(" closes at the very end
function unwrap(q) {
  const s = q.trim();
  if (!s.startsWith('(') || !s.endsWith(')')) return s;
  let depth = 0;
  for (let i = 0; i < s.length; i++) {
    if (s[i] === '(') depth++;
    else if (s[i] === ')') depth--;
    if (depth === 0 && i < s.length - 1) return s;
  }
  return s.slice(1, -1).trim();
}

// Remove one `AND <clause>` (or a leading `<clause> AND`, or the clause alone) from the query.
export function removeClause(query, clause) {
  const q = String(query ?? '').trim();
  const c = esc(clause).replace(/\\ /g, '\\s+');
  const patterns = [new RegExp(`\\s+AND\\s+${c}(?![\\w(])`, 'i'), new RegExp(`^${c}\\s+AND\\s+`, 'i'), new RegExp(`^${c}$`, 'i')];
  for (const re of patterns) if (re.test(q)) return unwrap(q.replace(re, ''));
  return q;
}

const KIND = (m) => (m[1] ? ['year', m[1]] : m[2] !== undefined ? ['source', m[2].trim()] : ['lang', m[3].trim()]);

// Facet filters present in an advanced query; a clause that cannot be removed cleanly (e.g. after NOT) is not listed.
export function facetFilters(query) {
  const q = String(query ?? '');
  const out = [];
  for (const m of q.matchAll(CLAUSE)) {
    const [kind, value] = KIND(m);
    if (removeClause(q, m[0]) !== q.trim() && !out.some((f) => f.clause === m[0])) {
      out.push({ id: `${kind}:${value}`, kind, value, clause: m[0] });
    }
  }
  return out;
}

// Active filters of #/articles: the method in simple mode (when not the default H), facets in advanced mode.
export function articleActiveFilters(query = {}) {
  if ((query.mode || 'simple') === 'advanced') return facetFilters(query.q || '');
  const method = query.method || 'H';
  return method === 'H' ? [] : [{ id: 'method', kind: 'method', value: method }];
}

// The facet response has every group even when nothing matched.
export const hasFacetValues = (facets) => Object.values(facets || {}).some((list) => list.some((x) => x.value !== null));

// ---- Journals -------------------------------------------------------------------------------------------
const J_DEFAULT = { level: 'all', subject: 'all', method: 'hybrid' };

export function journalActiveFilters(query = {}) {
  const out = [];
  if (query.level && query.level !== J_DEFAULT.level) out.push({ id: 'level', kind: 'level', value: query.level });
  if (query.subject && query.subject !== J_DEFAULT.subject) out.push({ id: 'subject', kind: 'subject', value: query.subject });
  if (query.itcs === '1') out.push({ id: 'itcs', kind: 'itcs', value: '1' });
  if (query.method && query.method !== J_DEFAULT.method) out.push({ id: 'method', kind: 'method', value: query.method });
  return out;
}

// search params (useRegistry shape) with one filter, or all of them, reset to the defaults
export function clearJournalFilter(params, kind) {
  const next = { ...params };
  if (!kind || kind === 'level') next.level = J_DEFAULT.level;
  if (!kind || kind === 'subject') next.subject = J_DEFAULT.subject;
  if (!kind || kind === 'method') next.method = J_DEFAULT.method;
  if (!kind || kind === 'itcs') next.itCsOnly = false;
  return next;
}
