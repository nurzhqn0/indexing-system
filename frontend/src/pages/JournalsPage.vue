<script setup>
import { ref, computed, watch } from 'vue';
import { UiField, UiSearchField, UiSelect, UiCheckbox, UiChip, UiButton, UiEmptyState, UiPagination } from '../components/ui/index.js';
import { IconSearch, IconChevronDown, IconCopy } from '../components/icons/index.js';
import JournalsSubnav from '../components/shell/JournalsSubnav.vue';
import ResultsLayout from '../components/results/ResultsLayout.vue';
import ActiveFilters from '../components/results/ActiveFilters.vue';
import ResultCount from '../components/results/ResultCount.vue';
import ResultSkeleton from '../components/results/ResultSkeleton.vue';
import JournalResults from '../components/results/JournalResults.vue';
import { JOURNAL_METHODS, JOURNAL_LEVELS } from '../utils/hashRoute.js';
import { journalActiveFilters, clearJournalFilter } from '../utils/resultFilters.js';
import { queryFromParams } from '../composables/useRegistry.js';
import { HOME_EXAMPLES } from '../utils/demoInputs.js';
import { useDelayedFlag } from '../composables/useDelayedFlag.js';
import { useMediaQuery } from '../composables/useMediaQuery.js';

const props = defineProps({
  t: { type: Object, required: true },
  params: { type: Object, required: true }, // search params currently in the URL
  items: { type: Array, default: () => [] },
  total: { type: Number, default: 0 },
  loading: { type: Boolean, default: false },
  searchTimeMs: { type: Number, default: null },
  page: { type: Number, default: 1 },
  pageSize: { type: Number, default: 10 },
  totalPages: { type: Number, default: 1 },
  queries: { type: Object, default: () => ({}) }, // last query per journals sub page
  uiLang: { type: String, default: 'en' },
});
const emit = defineEmits(['search', 'export-csv', 'select-journal', 'update:page', 'update:pageSize']);

// Subject values are the substrings the registry search filters on; labels are the registry's own wording.
const SUBJECTS = [
  ['компьютер', 'Компьютер / Информатика'], ['математик', 'Математика'], ['биолог', 'Биология'], ['химия', 'Химия'],
  ['экономик', 'Экономика'], ['тарих', 'Тарих / История'], ['заң', 'Заң / Право'], ['техник', 'Техника / Инженерия'],
];
const METHOD_KEYS = { hybrid: 'methodHybrid', fts: 'methodFts', trgm: 'methodTrgm', vector: 'methodVector', ilike: 'methodIlike' };

const table = useMediaQuery('(min-width: 64rem)');
const slow = useDelayedFlag(computed(() => props.loading), 300);
const skeleton = computed(() => props.loading && slow.value);
const resultKey = ref(0);
watch(() => props.loading, (l) => { if (!l) resultKey.value++; });

// drafts follow the URL (back/forward, shared links)
const qInput = ref(props.params.q);
const methodInput = ref(props.params.method);
const draft = ref({ level: props.params.level, subject: props.params.subject, itCsOnly: props.params.itCsOnly });
function resetDraft() {
  draft.value = { level: props.params.level, subject: props.params.subject, itCsOnly: props.params.itCsOnly };
}
watch(() => props.params, (p) => {
  qInput.value = p.q;
  methodInput.value = p.method;
  resetDraft();
});

function search(patch = {}) {
  emit('search', { ...props.params, q: qInput.value.trim(), ...patch });
}
// filters: live on desktop, on "Apply" in the sheet
function commit() {
  search({ method: methodInput.value, ...draft.value });
}
function onFilter(live) {
  if (live) commit();
}
function onMethod() {
  search({ method: methodInput.value });
}

const filters = computed(() =>
  journalActiveFilters(queryFromParams(props.params)).map((f) => {
    const label = {
      level: props.t.jLevelN.replace('{n}', f.value),
      subject: `${props.t.jfSubject}: ${(SUBJECTS.find((s) => s[0] === f.value) || [0, f.value])[1]}`,
      itcs: props.t.itcsOnly,
      method: `${props.t.jfMethod}: ${props.t[METHOD_KEYS[f.value]] || f.value}`,
    }[f.kind];
    return { ...f, label };
  }),
);
const removeFilter = (id) => emit('search', clearJournalFilter(props.params, id));
const clearAll = () => emit('search', clearJournalFilter(props.params));

const samples = computed(() => (HOME_EXAMPLES[props.uiLang] || HOME_EXAMPLES.en).journals);
function useSample(s) {
  qInput.value = s;
  search({ q: s });
}
const levels = JOURNAL_LEVELS;
</script>

<template>
  <ResultsLayout
    :t="t"
    :title="t.titleJournals"
    has-filters
    :filter-count="filters.filter((f) => f.kind !== 'method').length"
    @apply="commit"
    @sheet-open="resetDraft"
  >
    <template #nav><JournalsSubnav :t="t" current="journals" :queries="queries" /></template>

    <template #search>
      <div class="jp__search">
        <UiField v-slot="bind" :label="t.homeLabelJournals">
          <UiSearchField
            v-bind="bind"
            v-model="qInput"
            :placeholder="t.searchPlaceholder"
            :clear-label="t.clearBtn"
            :submit-label="t.searchBtn"
            :loading="loading"
            @submit="search()"
          />
        </UiField>
        <details class="jp__disclosure">
          <summary class="jp__summary">
            <IconChevronDown :size="16" class="jp__chev" />
            <span>{{ t.resOptions }}</span>
          </summary>
          <div class="jp__options">
            <UiField v-slot="b" :label="t.jfMethod">
              <UiSelect v-bind="b" v-model="methodInput" @change="onMethod">
                <option v-for="m in JOURNAL_METHODS" :key="m" :value="m">{{ t[METHOD_KEYS[m]] }}</option>
              </UiSelect>
            </UiField>
          </div>
        </details>
      </div>
    </template>

    <template #active>
      <ActiveFilters :t="t" :filters="filters" @remove="removeFilter" @clear="clearAll" />
    </template>

    <template #count>
      <ResultCount :t="t" :count="loading ? null : total" :ms="searchTimeMs" :announce-key="resultKey" />
    </template>

    <template #toolbar>
      <UiButton size="sm" :disabled="total === 0" @click="$emit('export-csv')">
        <template #iconLeft><IconCopy :size="20" /></template>
        {{ t.exportCsv }}
      </UiButton>
    </template>

    <template #filters="{ live }">
      <h2 v-if="live" class="jp__ft">{{ t.resFilters }}</h2>
      <div class="jp__filters">
        <UiField v-slot="b" :label="t.jfLevel">
          <UiSelect v-bind="b" v-model="draft.level" @change="onFilter(live)">
            <option value="all">{{ t.levelAll }}</option>
            <option v-for="l in levels" :key="l" :value="l">{{ t.jLevelN.replace('{n}', l) }}</option>
          </UiSelect>
        </UiField>
        <UiField v-slot="b" :label="t.jfSubject">
          <UiSelect v-bind="b" v-model="draft.subject" @change="onFilter(live)">
            <option value="all">{{ t.subjectAll }}</option>
            <option v-for="s in SUBJECTS" :key="s[0]" :value="s[0]">{{ s[1] }}</option>
          </UiSelect>
        </UiField>
        <UiCheckbox v-model="draft.itCsOnly" @change="onFilter(live)">{{ t.itcsOnly }}</UiCheckbox>
      </div>
    </template>

    <div class="jp__results" :aria-busy="loading ? 'true' : 'false'">
      <ResultSkeleton v-if="skeleton" :t="t" />
      <template v-else-if="!loading">
        <JournalResults v-if="items.length" :t="t" :items="items" :table="table" @select="$emit('select-journal', $event)" />
        <UiEmptyState v-else as="h2" :title="t.noResults" :description="`${t.resEmptyTips} ${t.noResultsSub}`">
          <template #icon><IconSearch :size="24" /></template>
          <template #action>
            <p class="jp__samples-label">{{ t.sampleQueries }}</p>
            <ul class="jp__samples">
              <li v-for="s in samples" :key="s"><UiChip button @click="useSample(s)">{{ s }}</UiChip></li>
            </ul>
          </template>
        </UiEmptyState>

        <div v-if="total > 0" class="jp__pager">
          <div class="jp__size">
            <label for="jp-size" class="jp__size-label">{{ t.resPageSize }}</label>
            <UiSelect id="jp-size" :model-value="pageSize" @change="$emit('update:pageSize', Number($event.target.value))">
              <option :value="10">10</option>
              <option :value="25">25</option>
              <option :value="50">50</option>
            </UiSelect>
          </div>
          <UiPagination
            :page="page"
            :pages="totalPages"
            :label="t.resPagination"
            :prev-label="t.artPrev"
            :next-label="t.artNext"
            :page-label="t.page"
            :of-label="t.of"
            @update:page="$emit('update:page', $event)"
          />
        </div>
      </template>
    </div>
  </ResultsLayout>
</template>

<style scoped>
.jp__search {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.jp__disclosure {
  font-size: var(--text-sm);
}
.jp__summary {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-height: var(--control-h-sm);
  color: var(--color-link);
  font-weight: 600;
  cursor: pointer;
  list-style: none;
}
.jp__summary::-webkit-details-marker {
  display: none;
}
.jp__chev {
  transition: rotate var(--dur-fast) var(--ease-standard);
}
.jp__disclosure[open] .jp__chev {
  rotate: 180deg;
}
.jp__options {
  max-width: 20rem;
  margin-top: var(--space-2);
}
.jp__ft {
  margin: 0 0 var(--space-3);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
}
.jp__filters {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.jp__results {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.jp__samples-label {
  margin: 0 0 var(--space-2);
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
.jp__samples {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.jp__pager {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}
.jp__size {
  display: flex;
  align-items: center;
  gap: var(--space-2);
}
.jp__size-label {
  font-size: var(--text-sm);
  font-weight: 600;
}
</style>
