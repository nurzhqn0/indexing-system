import { ref, computed } from 'vue';
import { searchClient, checkJournalStatus, journals as allJournals } from '../utils/searchEngine.js';
import { exportToCsv } from '../utils/exportCsv.js';
import { apiGet } from '../utils/api.js';

// Registry state (journal search, status check, journal modal, API health). Moved out of App.vue
// without behaviour changes; the journals/status routes now drive it (see applyRoute).

const DEFAULTS = { q: '', level: 'all', subject: 'all', method: 'hybrid', itCsOnly: false };

// route query (#/journals?...) -> search params used by SearchSection / performSearch
export function paramsFromQuery(query = {}) {
  return {
    q: query.q || DEFAULTS.q,
    level: query.level || DEFAULTS.level,
    subject: query.subject || DEFAULTS.subject,
    method: query.method || DEFAULTS.method,
    itCsOnly: query.itcs === '1',
  };
}

// search params -> route query; defaults are omitted so the URL stays short
export function queryFromParams(p) {
  const query = {};
  if (p.q) query.q = p.q;
  if (p.level && p.level !== DEFAULTS.level) query.level = p.level;
  if (p.subject && p.subject !== DEFAULTS.subject) query.subject = p.subject;
  if (p.method && p.method !== DEFAULTS.method) query.method = p.method;
  if (p.itCsOnly) query.itcs = '1';
  return query;
}

export function useRegistry({ navigate }) {
  // null = unknown (health check pending), true = online, false = offline; null counts as not connected
  const apiConnected = ref(null);
  const health = ref(null); // { journals, articles, ... } from /health when connected
  const loading = ref(false);
  const searchTimeMs = ref(null);
  const currentSearchParams = ref({ ...DEFAULTS });
  const searchResults = ref([]);
  const totalResults = ref(0);
  const currentPage = ref(1);
  const pageSize = ref(10);
  const selectedJournal = ref(null);
  const statusLoading = ref(false);
  const statusResult = ref(null);
  const searchSectionRef = ref(null);

  const totalPages = computed(() => Math.ceil(totalResults.value / pageSize.value) || 1);

  const displayedItems = computed(() => {
    // If backend provided sliced results or client provided all
    if (searchResults.value.length <= pageSize.value) {
      return searchResults.value;
    }
    const start = (currentPage.value - 1) * pageSize.value;
    return searchResults.value.slice(start, start + pageSize.value);
  });

  // Check API Health on start
  async function checkHealth() {
    try {
      const data = await apiGet('/health', {}, { timeoutMs: 1500 });
      if (data.status === 'ok') {
        apiConnected.value = true;
        health.value = data;
      } else {
        apiConnected.value = false;
      }
    } catch (e) {
      apiConnected.value = false;
    }
  }

  // Count requests issued by performSearch / performStatusCheck; start() uses them to see whether a
  // navigation already ran its own request while the health check was pending.
  const seq = { search: 0, status: 0 };

  // Perform search
  async function performSearch(params) {
    seq.search++;
    currentSearchParams.value = { ...params };
    currentPage.value = 1;
    loading.value = true;
    const startTime = performance.now();

    try {
      if (apiConnected.value && params.q) {
        // Query backend FastAPI
        const data = await apiGet('/api/search', { q: params.q, method: params.method, limit: 50 }, { timeoutMs: 30000 });
        // Enrich backend results
        const enriched = (data.results || []).map(r => {
          const fallback = allJournals.find(j => j.journal_id === r.journal_id) || {};
          return {
            ...fallback,
            journal_id: r.journal_id,
            title: r.title || fallback.title,
            publisher: r.publisher || fallback.publisher,
            level: r.list_level || fallback.level,
            score: r.score,
            is_itcs: r.it_cs !== undefined ? r.it_cs : fallback.is_itcs,
            inclusion: r.inclusion || fallback.inclusion,
            matched_by: [data.method || 'hybrid']
          };
        });

        // Apply UI filters if specified
        let filtered = enriched;
        if (params.level !== 'all') {
          filtered = filtered.filter(j => String(j.level) === String(params.level));
        }
        if (params.itCsOnly) {
          filtered = filtered.filter(j => j.is_itcs);
        }
        if (params.subject !== 'all') {
          filtered = filtered.filter(j => j.subject?.toLowerCase().includes(params.subject.toLowerCase()));
        }

        searchResults.value = filtered;
        totalResults.value = filtered.length;
        searchTimeMs.value = Math.round(performance.now() - startTime);
        loading.value = false;
        return;
      }

      // Client-side fallback engine (fast, offline, 243 journals)
      const clientRes = searchClient(params.q, {
        method: params.method,
        level: params.level,
        itCsOnly: params.itCsOnly,
        subject: params.subject,
        page: 1,
        pageSize: allJournals.length
      });

      searchResults.value = clientRes.items;
      totalResults.value = clientRes.total;
      searchTimeMs.value = Math.round(performance.now() - startTime);
    } catch (err) {
      console.error('Search error, using client fallback:', err);
      const clientRes = searchClient(params.q, {
        method: params.method,
        level: params.level,
        itCsOnly: params.itCsOnly,
        subject: params.subject,
        page: 1,
        pageSize: allJournals.length
      });
      searchResults.value = clientRes.items;
      totalResults.value = clientRes.total;
      searchTimeMs.value = Math.round(performance.now() - startTime);
    } finally {
      loading.value = false;
    }
  }

  // Perform status check
  async function performStatusCheck(query) {
    seq.status++;
    statusLoading.value = true;
    try {
      if (apiConnected.value) {
        const data = await apiGet('/api/status', { q: query }, { timeoutMs: 30000 });
        const listed = allJournals.find(j => j.journal_id === data.journal_id);
        statusResult.value = { ...listed, ...data, order: data.source?.order_ref, query };
        statusLoading.value = false;
        return;
      }

      // Client fallback status check
      const result = checkJournalStatus(query);
      statusResult.value = result;
    } catch (err) {
      statusResult.value = checkJournalStatus(query);
    } finally {
      statusLoading.value = false;
    }
  }

  function handleExportCsv() {
    exportToCsv(searchResults.value, `koxnvo_journals_${Date.now()}.csv`);
  }

  function handlePageChange(newPage) {
    currentPage.value = newPage;
  }

  function handlePageSizeChange(newSize) {
    pageSize.value = newSize;
    currentPage.value = 1;
  }

  function openJournalCard(journal) {
    selectedJournal.value = journal;
  }

  function applySampleQuery(sample) {
    if (searchSectionRef.value) {
      searchSectionRef.value.setQuery(sample);
    } else {
      submitSearch({ ...currentSearchParams.value, q: sample });
    }
  }

  // User actions put the request in the URL; applyRoute then runs it (one request per navigation).
  function submitSearch(params) {
    navigate('journals', {}, queryFromParams(params));
  }
  function submitStatus(query) {
    navigate('status', {}, { q: query });
  }
  function checkStatusFromCard(title) {
    selectedJournal.value = null;
    submitStatus(title);
  }

  // Called for every published route: journals and status (with q) run their request.
  function applyRoute(route) {
    selectedJournal.value = null;
    if (route.name === 'journals') return performSearch(paramsFromQuery(route.query));
    if (route.name === 'status' && route.query.q) return performStatusCheck(route.query.q);
    statusResult.value = null;
    return undefined;
  }

  // Startup: health first, so deep links (#/journals?q=.., #/journals/status?q=..) use the API when online.
  // `route` is a route or a function returning the current one. While the health check is pending the
  // page shows its loading state (no "0 results" flash). Afterwards the current route is applied only if
  // no navigation has issued its own request in the meantime (a newer query must not be overwritten).
  // Synchronous part of start(): App calls it during setup so even the first paint shows the loading state.
  function prepare(route) {
    const wantSearch = route.name === 'journals';
    const wantStatus = route.name === 'status' && !!route.query.q;
    if (wantSearch) loading.value = true;
    if (wantStatus) statusLoading.value = true;
    return { wantSearch, wantStatus };
  }

  async function start(route) {
    const current = () => (typeof route === 'function' ? route() : route);
    const { wantSearch, wantStatus } = prepare(current());
    const seen = { ...seq };
    await checkHealth();
    // a request of the same kind that a navigation issued meanwhile owns the loading flag
    if (wantSearch && seq.search === seen.search) loading.value = false;
    if (wantStatus && seq.status === seen.status) statusLoading.value = false;
    if (seq.search !== seen.search || seq.status !== seen.status) return undefined;
    return applyRoute(current());
  }

  return {
    start, prepare,
    apiConnected, health, loading, searchTimeMs, currentSearchParams, totalResults, currentPage, pageSize,
    selectedJournal, statusLoading, statusResult, searchSectionRef, totalPages, displayedItems,
    checkHealth, performSearch, performStatusCheck, handleExportCsv, handlePageChange, handlePageSizeChange,
    openJournalCard, applySampleQuery, submitSearch, submitStatus, checkStatusFromCard, applyRoute,
  };
}
