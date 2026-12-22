<script setup>
import { ref, computed, watch, nextTick, onBeforeUnmount } from 'vue';
import {
  UiSegmented, UiField, UiSearchField, UiSelect, UiChip, UiButton, UiAlert, UiEmptyState, UiPagination,
} from '../components/ui/index.js';
import { IconSearch, IconChevronDown } from '../components/icons/index.js';
import ResultsLayout from '../components/results/ResultsLayout.vue';
import ActiveFilters from '../components/results/ActiveFilters.vue';
import ResultCount from '../components/results/ResultCount.vue';
import ResultSkeleton from '../components/results/ResultSkeleton.vue';
import ArticleCard from '../components/results/ArticleCard.vue';
import ArticleFacets from '../components/results/ArticleFacets.vue';
import { apiGet } from '../utils/api.js';
import { errorText } from '../utils/errors.js';
import { caretLine, addFacet, FIELD_CODES, EXAMPLE_QUERIES } from '../utils/queryHelp.js';
import { QUERY_TEMPLATES, insertAtCaret } from '../utils/queryBuilder.js';
import { articleActiveFilters, facetFilters, hasFacetValues, removeClause } from '../utils/resultFilters.js';
import { highlightTerms } from '../utils/queryTerms.js';
import { HOME_EXAMPLES } from '../utils/demoInputs.js';
import { langName } from '../utils/lang.js';
import { useDelayedFlag } from '../composables/useDelayedFlag.js';

const props = defineProps({
  t: { type: Object, required: true },
  query: { type: Object, default: () => ({}) }, // route.query from the hash
  uiLang: { type: String, default: 'en' },
});
const emit = defineEmits(['navigate']);

const METHODS = ['H', 'M1', 'M2', 'M3e', 'M3g', 'He', 'Hg', 'H4', 'B0'];
const PAGE_SIZE = 20;
const FIELD_ID = 'ap-q';
const CARET_ID = 'ap-caret';

// The hash is the single source of truth; the inputs are drafts until submitted.
const mode = computed(() => props.query.mode || 'simple');
const q = computed(() => props.query.q || '');
const method = computed(() => props.query.method || 'H');
const sort = computed(() => props.query.sort || 'relevance');
const page = computed(() => props.query.page || 1);

const qInput = ref(q.value);
const methodInput = ref(method.value);
const limit = ref(10);

const data = ref(null);
const loading = ref(false);
const error = ref(null);
const resultKey = ref(0);
let ctl = null;

const slow = useDelayedFlag(loading, 300);
const skeleton = computed(() => loading.value && slow.value);
const pageCount = computed(() => Math.ceil((data.value?.total || 0) / PAGE_SIZE));
const syntaxError = computed(() => (error.value && error.value.position !== null ? error.value : null));
const requestError = computed(() => (error.value && error.value.position === null ? error.value : null));
const terms = computed(() => highlightTerms(q.value, mode.value));
const count = computed(() => {
  if (!data.value || loading.value) return null;
  return mode.value === 'advanced' ? data.value.total : data.value.results.length;
});
const examples = computed(() => (mode.value === 'advanced' ? EXAMPLE_QUERIES : (HOME_EXAMPLES[props.uiLang] || HOME_EXAMPLES.en).articles));

// ---- navigation (every user action is one hash change, hence one request) ------------------------------
function go(patch) {
  const next = { mode: mode.value, q: q.value, ...patch };
  if (next.mode === 'simple') next.method = patch.method ?? method.value;
  else Object.assign(next, { sort: patch.sort ?? sort.value, page: patch.page ?? page.value });
  emit('navigate', 'articles', {}, next);
}
function submit() {
  if (mode.value === 'simple') go({ q: qInput.value.trim(), method: methodInput.value });
  else go({ q: qInput.value.trim(), page: 1 });
}
const modeModel = computed({
  get: () => mode.value,
  set: (m) => {
    if (m !== mode.value) emit('navigate', 'articles', {}, { mode: m, q: qInput.value.trim() });
  },
});
const goPage = (p) => go({ page: p });
function useExample(ex) {
  qInput.value = ex;
  submit();
}
function onMethod(e) {
  methodInput.value = e.target.value;
  go({ q: q.value, method: e.target.value });
}
function onSort(e) {
  go({ sort: e.target.value, page: 1 });
}

// ---- request ------------------------------------------------------------------------------------------
async function run() {
  if (ctl) ctl.abort();
  error.value = null;
  if (!q.value) {
    data.value = null;
    loading.value = false;
    return;
  }
  ctl = new AbortController();
  const mine = ctl;
  const asked = q.value;
  loading.value = true;
  try {
    const res =
      mode.value === 'advanced'
        ? await apiGet('/api/articles/advanced', { query: asked, sort: sort.value, page: page.value, size: PAGE_SIZE }, { timeoutMs: 30000, signal: mine.signal })
        : await apiGet('/api/articles/search', { q: asked, method: method.value, limit: limit.value }, { timeoutMs: 30000, signal: mine.signal });
    if (mine !== ctl) return;
    data.value = res;
    resultKey.value++;
  } catch (e) {
    if (mine !== ctl || e.message === 'aborted') return;
    data.value = null;
    error.value = {
      text: errorText(props.t, e),
      position: mode.value === 'advanced' && e.status === 400 && e.position != null ? e.position : null,
      query: asked,
    };
  } finally {
    if (mine === ctl) loading.value = false;
  }
}

// ---- facets: toggles change a draft; it is committed at once on desktop and on "Apply" in the sheet ---------
const activeFacets = computed(() => (mode.value === 'advanced' ? facetFilters(q.value) : []));
const draft = ref(new Set());
function resetDraft() {
  draft.value = new Set(activeFacets.value.map((f) => f.id));
}
function commitDraft() {
  const wanted = draft.value;
  let next = q.value;
  for (const f of activeFacets.value) if (!wanted.has(f.id)) next = removeClause(next, f.clause);
  const have = new Set(activeFacets.value.map((f) => f.id));
  for (const id of wanted) {
    if (have.has(id)) continue;
    const i = id.indexOf(':');
    next = addFacet(next, id.slice(0, i), id.slice(i + 1));
  }
  if (next === q.value) return;
  qInput.value = next;
  go({ q: next, page: 1 });
}
function toggleFacet({ kind, value }, live) {
  const next = new Set(draft.value);
  const id = `${kind}:${value}`;
  if (next.has(id)) next.delete(id);
  else next.add(id);
  draft.value = next;
  if (live) commitDraft();
}

// A new hash state (submit, facet, page, back/forward, reload) re-syncs the drafts and searches. The previous
// results stay on screen while the next ones load (a skeleton replaces them only after 300 ms).
watch(
  () => props.query,
  (_, old) => {
    qInput.value = q.value;
    methodInput.value = method.value;
    if (!old || (old.mode || 'simple') !== mode.value) data.value = null;
    resetDraft();
    run();
  },
  { immediate: true, deep: true },
);
onBeforeUnmount(() => ctl && ctl.abort());

// ---- active filter chips ------------------------------------------------------------------------------
const filters = computed(() =>
  articleActiveFilters(props.query).map((f) => {
    const value = f.kind === 'source' ? f.value.toUpperCase()
      : f.kind === 'lang' ? langName(props.t, f.value)
      : f.kind === 'method' ? props.t[`mp_${f.value}`] || f.value
      : f.value;
    const title = { year: props.t.artFacetYear, source: props.t.artFacetSource, lang: props.t.artFacetLang, method: props.t.artMethodLabel }[f.kind];
    return { ...f, label: `${title}: ${value}` };
  }),
);
function removeFilter(id) {
  if (id === 'method') return go({ method: 'H' });
  const f = activeFacets.value.find((x) => x.id === id);
  if (!f) return undefined;
  const next = removeClause(q.value, f.clause);
  qInput.value = next;
  return go({ q: next, page: 1 });
}
function clearFilters() {
  if (mode.value === 'simple') return go({ method: 'H' });
  let next = q.value;
  for (const f of activeFacets.value) next = removeClause(next, f.clause);
  qInput.value = next;
  return go({ q: next, page: 1 });
}
const hasFacets = computed(() => mode.value === 'advanced' && hasFacetValues(data.value?.facets));

// ---- query builder: insert a template at the caret and keep the focus in the field ----------------------------
async function insertTemplate(template) {
  const el = document.getElementById(FIELD_ID);
  const start = el ? el.selectionStart : qInput.value.length;
  const end = el ? el.selectionEnd : qInput.value.length;
  const r = insertAtCaret(qInput.value, start, end, template);
  qInput.value = r.value;
  await nextTick();
  if (el) {
    el.focus();
    el.setSelectionRange(r.caret, r.caret);
  }
}

// aria-describedby of the query field: the field's own hint/error plus the caret block
const describedBy = (bind) => [bind['aria-describedby'], syntaxError.value && CARET_ID].filter(Boolean).join(' ') || undefined;
const fieldError = computed(() => (syntaxError.value ? `${props.t.artErrorAt} ${syntaxError.value.position}: ${syntaxError.value.text}` : ''));
</script>

<template>
  <ResultsLayout
    :t="t"
    :title="t.titleArticles"
    :has-filters="hasFacets"
    :filter-count="activeFacets.length"
    @apply="commitDraft"
    @sheet-open="resetDraft"
  >
    <template #search>
      <div class="ap__search">
        <UiSegmented v-model="modeModel" :label="t.artModeLabel" :options="[{ value: 'simple', label: t.artSimple }, { value: 'advanced', label: t.artAdvanced }]" />

        <UiField
          v-slot="bind"
          :id="FIELD_ID"
          :label="mode === 'advanced' ? t.artAdvLabel : t.homeLabelArticles"
          :hint="mode === 'advanced' ? t.artAdvHint : ''"
          :error="fieldError"
          announce
        >
          <UiSearchField
            v-bind="bind"
            v-model="qInput"
            :class="{ 'ap__mono': mode === 'advanced' }"
            :aria-describedby="describedBy(bind)"
            :placeholder="mode === 'advanced' ? t.artAdvPh : t.artQueryPh"
            :spellcheck="mode !== 'advanced'"
            maxlength="1000"
            :clear-label="t.clearBtn"
            :submit-label="t.artSearchBtn"
            :loading="loading"
            @submit="submit"
          />
        </UiField>
        <pre v-if="syntaxError" :id="CARET_ID" class="ap__caret">{{ syntaxError.query }}
{{ caretLine(syntaxError.query, syntaxError.position) }}</pre>

        <template v-if="mode === 'advanced'">
          <div class="ap__builder" role="group" :aria-label="t.artBuilderLabel">
            <span class="ap__builder-label">{{ t.artBuilderLabel }}</span>
            <UiChip v-for="tpl in QUERY_TEMPLATES" :key="tpl" button class="ap__tpl" @mousedown.prevent @click="insertTemplate(tpl)">{{ tpl }}</UiChip>
          </div>
          <details class="ap__disclosure">
            <summary class="ap__summary">
              <IconChevronDown :size="16" class="ap__chev" />
              <span>{{ t.artHelpBtn }}</span>
            </summary>
            <div class="ap__help">
              <p class="ap__help-title">{{ t.artHelpFields }}</p>
              <ul class="ap__codes">
                <li v-for="c in FIELD_CODES" :key="c"><code>{{ c }}</code></li>
              </ul>
              <p class="ap__help-ops">{{ t.artHelpOps }}</p>
              <p class="ap__help-title">{{ t.artHelpExamples }}</p>
              <ul class="ap__examples">
                <li v-for="ex in EXAMPLE_QUERIES" :key="ex"><UiChip button class="ap__tpl" @click="qInput = ex">{{ ex }}</UiChip></li>
              </ul>
            </div>
          </details>
        </template>

        <details v-else class="ap__disclosure">
          <summary class="ap__summary">
            <IconChevronDown :size="16" class="ap__chev" />
            <span>{{ t.resOptions }}</span>
          </summary>
          <div class="ap__options">
            <UiField v-slot="b" :label="t.artMethodLabel">
              <UiSelect v-bind="b" v-model="methodInput" @change="onMethod">
                <option v-for="m in METHODS" :key="m" :value="m">{{ t['mp_' + m] }} ({{ m }})</option>
              </UiSelect>
            </UiField>
            <UiField v-slot="b" :label="t.artLimitLabel">
              <UiSelect v-bind="b" v-model="limit" @change="run">
                <option v-for="n in [10, 20, 50]" :key="n" :value="n">{{ n }}</option>
              </UiSelect>
            </UiField>
          </div>
        </details>
      </div>
    </template>

    <template #active>
      <ActiveFilters :t="t" :filters="filters" @remove="removeFilter" @clear="clearFilters" />
    </template>

    <template #count>
      <ResultCount :t="t" :count="count" :announce-key="resultKey" />
    </template>

    <template #toolbar>
      <div v-if="mode === 'advanced'" class="ap__sort">
        <label for="ap-sort" class="ap__sort-label">{{ t.artSortLabel }}</label>
        <UiSelect id="ap-sort" :model-value="sort" @change="onSort">
          <option value="relevance">{{ t.artSortRelevance }}</option>
          <option value="date">{{ t.artSortDate }}</option>
        </UiSelect>
      </div>
    </template>

    <template #filters="{ live }">
      <h2 v-if="live" class="ap__ft">{{ t.artFacets }}</h2>
      <ArticleFacets :t="t" :facets="data?.facets || {}" :selected="draft" @toggle="toggleFacet($event, live)" />
    </template>

    <div class="ap__results" :aria-busy="loading ? 'true' : 'false'">
      <ResultSkeleton v-if="skeleton" :t="t" />

      <UiAlert v-else-if="requestError" tone="danger" :title="t.resErrorTitle">
        {{ requestError.text }}
        <template #retry><UiButton size="sm" @click="run">{{ t.resRetry }}</UiButton></template>
      </UiAlert>

      <template v-else-if="data">
        <UiAlert v-if="data.degraded" tone="warning" :title="t.resDegradedTitle" class="ap__degraded">{{ t.artDegraded }}</UiAlert>

        <UiEmptyState v-if="!data.results.length && data.total > 0" as="h2" :title="t.resPastEndTitle" :description="t.artPastEnd">
          <template #action><UiButton @click="goPage(1)">{{ t.artFirstPage }}</UiButton></template>
        </UiEmptyState>

        <UiEmptyState v-else-if="!data.results.length" as="h2" :title="t.artNoResults" :description="`${t.resEmptyTips} ${t.artNoResultsSub}`">
          <template #icon><IconSearch :size="24" /></template>
          <template #action>
            <ul class="ap__examples ap__examples--center">
              <li v-for="ex in examples" :key="ex"><UiChip button :class="{ ap__tpl: mode === 'advanced' }" @click="useExample(ex)">{{ ex }}</UiChip></li>
            </ul>
          </template>
        </UiEmptyState>

        <template v-else>
          <ul class="ap__list">
            <li v-for="r in data.results" :key="r.article_id">
              <ArticleCard :t="t" :article="r" :terms="terms" :mode="mode" :method="method" />
            </li>
          </ul>
          <UiPagination
            v-if="mode === 'advanced'"
            class="ap__pager"
            :page="page"
            :pages="pageCount"
            :label="t.resPagination"
            :prev-label="t.artPrev"
            :next-label="t.artNext"
            :page-label="t.page"
            :of-label="t.of"
            @update:page="goPage"
          />
        </template>
      </template>

      <UiEmptyState v-else-if="!q || syntaxError" as="h2" :title="t.resIdleTitle" :description="mode === 'advanced' ? t.artIdleAdv : t.artIdle">
        <template #icon><IconSearch :size="24" /></template>
        <template #action>
          <ul class="ap__examples ap__examples--center">
            <li v-for="ex in examples" :key="ex"><UiChip button :class="{ ap__tpl: mode === 'advanced' }" @click="useExample(ex)">{{ ex }}</UiChip></li>
          </ul>
        </template>
      </UiEmptyState>
    </div>
  </ResultsLayout>
</template>

<style scoped>
.ap__search {
  display: flex;
  flex-direction: column;
  align-items: stretch;
  gap: var(--space-3);
}
.ap__search :deep(.ui-seg) {
  align-self: flex-start;
}
.ap__search :deep(.ap__mono) {
  font-family: var(--font-mono);
  font-size: var(--text-sm);
}
.ap__caret {
  margin: 0;
  padding: var(--space-3);
  overflow-x: auto;
  background: var(--color-danger-bg);
  color: var(--color-danger-fg);
  border: 1px solid var(--color-danger);
  border-radius: var(--control-radius);
  white-space: pre;
}
.ap__builder {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}
.ap__builder-label {
  font-size: var(--text-sm);
  font-weight: 600;
}
.ap__tpl {
  font-family: var(--font-mono);
}
.ap__disclosure {
  font-size: var(--text-sm);
}
.ap__summary {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-height: var(--control-h-sm);
  color: var(--color-link);
  font-weight: 600;
  cursor: pointer;
  list-style: none;
}
.ap__summary::-webkit-details-marker {
  display: none;
}
.ap__chev {
  transition: rotate var(--dur-fast) var(--ease-standard);
}
.ap__disclosure[open] .ap__chev {
  rotate: 180deg;
}
.ap__options {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: var(--space-3);
  max-width: 40rem;
  margin-top: var(--space-2);
}
.ap__help {
  margin-top: var(--space-2);
  padding: var(--space-4);
  background: var(--color-surface);
  border: var(--card-border);
  border-radius: var(--control-radius);
}
.ap__help-title {
  margin: 0 0 var(--space-2);
  font-weight: 600;
}
.ap__help-ops {
  margin: var(--space-3) 0;
  color: var(--color-fg-muted);
}
.ap__codes,
.ap__examples {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.ap__codes code {
  padding: var(--space-1) var(--space-2);
  background: var(--color-surface-2);
  border-radius: var(--radius-sm);
}
.ap__examples--center {
  justify-content: center;
}
.ap__sort {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.ap__sort-label {
  font-size: var(--text-sm);
  font-weight: 600;
}
.ap__ft {
  margin: 0 0 var(--space-3);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
}
.ap__results {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.ap__list {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  margin: 0;
  padding: 0;
  list-style: none;
}
.ap__pager {
  align-self: center;
}
</style>
