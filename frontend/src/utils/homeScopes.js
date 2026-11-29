// Scopes of the home page search block. Pure data and helpers; the page only renders them.
export const HOME_SCOPES = ['articles', 'journals', 'authors', 'ask'];
export const DEFAULT_SCOPE = 'articles';

// Per scope: the i18n keys of its tab, field label, placeholder and submit text, and the route it opens.
export const SCOPE_DEFS = {
  articles: { tab: 'tabArticles', label: 'homeLabelArticles', placeholder: 'homePhArticles', submit: 'homeGoSearch', route: 'articles', extra: { mode: 'simple' } },
  journals: { tab: 'navJournals', label: 'homeLabelJournals', placeholder: 'homePhJournals', submit: 'homeGoFind', route: 'journals', extra: {} },
  authors: { tab: 'tabAuthors', label: 'homeLabelAuthors', placeholder: 'homePhAuthors', submit: 'homeGoFind', route: 'authors', extra: {} },
  ask: { tab: 'tabAsk', label: 'homeLabelAsk', placeholder: 'homePhAsk', submit: 'homeGoAsk', route: 'ask', extra: {} },
};

// Unknown or missing value -> articles.
export function parseScope(value) {
  return HOME_SCOPES.includes(value) ? value : DEFAULT_SCOPE;
}

// Scope + typed text -> arguments of navigate(name, params, query). Empty text opens the page without q.
export function buildTarget(scope, text) {
  const def = SCOPE_DEFS[parseScope(scope)];
  const q = String(text || '').trim();
  return { name: def.route, params: {}, query: q ? { ...def.extra, q } : {} };
}

// Home route query for a scope (the default scope keeps the URL short: #/).
export const scopeQuery = (scope) => (parseScope(scope) === DEFAULT_SCOPE ? {} : { scope });
