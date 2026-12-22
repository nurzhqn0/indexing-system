import { ref, onMounted, onBeforeUnmount } from 'vue';
import { HOME_SCOPES, DEFAULT_SCOPE } from './homeScopes.js';

// Hash routes: #/ (home, #/?scope=journals|authors|ask), #/articles?q=..&mode=..&method=..&sort=..&page=.., #/article/:id, #/ask?q=..,
// #/authors?q=.., #/author/:id, #/journals?q=..&method=..&level=..&itcs=1&subject=.., #/journals/status?q=..,
// #/journals/stats. Old links #/search #/status #/registry parse to journals/status/stats.
const ALIASES = { search: ['journals'], status: ['journals', 'status'], registry: ['journals', 'stats'] };
export const JOURNAL_METHODS = ['hybrid', 'fts', 'trgm', 'vector', 'ilike'];
export const JOURNAL_LEVELS = ['1', '2', '3', '4'];
export const JOURNAL_SUBJECTS = ['компьютер', 'математик', 'биолог', 'химия', 'экономик', 'тарих', 'заң', 'техник'];
const MODES = ['simple', 'advanced'];
const METHODS = ['B0', 'M1', 'M2', 'M3e', 'M3g', 'H', 'He', 'Hg', 'H4'];
const SORTS = ['relevance', 'date'];

const FALLBACK = () => ({ name: 'home', params: {}, query: {} });

function posInt(s) {
  return /^\d+$/.test(s || '') && Number(s) > 0 ? Number(s) : null;
}

export function parseHash(hash) {
  const raw = String(hash || '').replace(/^#\/?/, '');
  const i = raw.indexOf('?');
  const path = i < 0 ? raw : raw.slice(0, i);
  const qs = i < 0 ? '' : raw.slice(i + 1);
  let parts = path.split('/').filter((p, i, a) => p || i < a.length - 1);
  if (parts.length === 1 && Object.hasOwn(ALIASES, parts[0])) parts = ALIASES[parts[0]];
  const sp = new URLSearchParams(qs);
  const name = parts[0];

  if (parts.length === 0) {
    // home: optional ?scope=journals|authors|ask (articles is the default and is omitted)
    const scope = sp.get('scope');
    return { name: 'home', params: {}, query: HOME_SCOPES.includes(scope) && scope !== DEFAULT_SCOPE ? { scope } : {} };
  }

  if (parts.length === 2 && name === 'journals' && parts[1] === 'status') {
    const q = sp.get('q');
    return { name: 'status', params: {}, query: q ? { q } : {} };
  }
  if (parts.length === 2 && name === 'journals' && parts[1] === 'stats') return { name: 'stats', params: {}, query: {} };

  if (parts.length === 1 && name === 'journals') {
    const query = {};
    if (sp.get('q')) query.q = sp.get('q');
    if (JOURNAL_METHODS.includes(sp.get('method'))) query.method = sp.get('method');
    if (JOURNAL_LEVELS.includes(sp.get('level'))) query.level = sp.get('level');
    if (sp.get('itcs') === '1') query.itcs = '1';
    if (JOURNAL_SUBJECTS.includes(sp.get('subject'))) query.subject = sp.get('subject');
    return { name, params: {}, query };
  }

  if (name === 'article' || name === 'author') {
    const id = parts.length === 2 ? posInt(parts[1]) : null;
    return id ? { name, params: { id }, query: {} } : FALLBACK();
  }

  if (parts.length === 1 && (name === 'ask' || name === 'authors')) {
    const q = sp.get('q');
    return { name, params: {}, query: q ? { q } : {} };
  }

  if (parts.length === 1 && name === 'articles') {
    const query = {};
    if (sp.get('q')) query.q = sp.get('q');
    if (MODES.includes(sp.get('mode'))) query.mode = sp.get('mode');
    if (METHODS.includes(sp.get('method'))) query.method = sp.get('method');
    if (SORTS.includes(sp.get('sort'))) query.sort = sp.get('sort');
    const page = posInt(sp.get('page'));
    if (page) query.page = page;
    return { name, params: {}, query };
  }

  return FALLBACK();
}

const PATHS = { home: '#/', status: '#/journals/status', stats: '#/journals/stats' };

export function buildHash(name, params = {}, query = {}) {
  let path = PATHS[name] || `#/${name}`;
  if ((name === 'article' || name === 'author') && params && params.id != null) {
    path += `/${encodeURIComponent(params.id)}`;
  }
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(query || {})) {
    if (v === null || v === undefined || v === '') continue;
    sp.set(k, String(v));
  }
  const qs = sp.toString();
  return qs ? `${path}?${qs}` : path;
}

// Reactive route state without lifecycle hooks; `sync` is the hashchange handler.
export function createHashRoute() {
  const route = ref(parseHash(location.hash));
  const hash = ref(location.hash);
  let last = location.hash;

  // Idempotent: navigate() syncs itself and the browser then fires hashchange for the same hash.
  function sync() {
    if (location.hash === last) return;
    last = location.hash;
    route.value = parseHash(last);
    hash.value = last;
  }

  function navigate(name, params = {}, query = {}) {
    const before = location.hash;
    location.hash = buildHash(name, params, query);
    if (location.hash === before) {
      // Same hash (e.g. "search again"): no hashchange will come, so re-publish once by hand.
      route.value = parseHash(location.hash);
    } else {
      sync();
    }
  }

  return { route, hash, navigate, sync };
}

export function useHashRoute() {
  const { route, hash, navigate, sync } = createHashRoute();
  onMounted(() => window.addEventListener('hashchange', sync));
  onBeforeUnmount(() => window.removeEventListener('hashchange', sync));
  return { route, hash, navigate };
}

// Route name -> i18n key of its page title (document.title and the screen-reader announcement).
const TITLE_KEYS = {
  home: 'titleHome', journals: 'titleJournals', status: 'titleStatus', stats: 'titleStats',
  articles: 'titleArticles', article: 'titleArticle', ask: 'titleAsk', authors: 'titleAuthors', author: 'titleAuthor',
};
export const routeTitleKey = (name) => TITLE_KEYS[name] || TITLE_KEYS.home;

// Primary-nav section a route belongs to (home belongs to none).
const SECTIONS = {
  articles: 'articles', article: 'articles', journals: 'journals', status: 'journals', stats: 'journals',
  authors: 'authors', author: 'authors', ask: 'ask',
};
export const routeSection = (name) => SECTIONS[name] || '';
