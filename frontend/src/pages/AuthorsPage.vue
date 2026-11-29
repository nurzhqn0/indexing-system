<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue';
import { UiField, UiSearchField, UiChip, UiChipList, UiButton, UiAlert, UiEmptyState, UiCard } from '../components/ui/index.js';
import { IconSearch, IconUsers } from '../components/icons/index.js';
import ResultsLayout from '../components/results/ResultsLayout.vue';
import ResultCount from '../components/results/ResultCount.vue';
import ResultSkeleton from '../components/results/ResultSkeleton.vue';
import { apiGet } from '../utils/api.js';
import { errorText } from '../utils/errors.js';
import { normalizeVariants } from '../utils/authors.js';
import { HOME_EXAMPLES } from '../utils/demoInputs.js';
import { useDelayedFlag } from '../composables/useDelayedFlag.js';

const props = defineProps({
  t: { type: Object, required: true },
  query: { type: Object, default: () => ({}) }, // route.query from the hash
  uiLang: { type: String, default: 'en' },
});
const emit = defineEmits(['navigate']);

const LIMIT = 20;
const SHOWN = 3;

// The hash is the single source of truth; the field is a draft until submitted (one hash change = one request).
const q = computed(() => props.query.q || '');
const qInput = ref(q.value);
const data = ref(null);
const loading = ref(false);
const error = ref(null); // { text, field } field = the query itself is unusable (400), shown under the field
const resultKey = ref(0);
let ctl = null;

const slow = useDelayedFlag(loading, 300);
const skeleton = computed(() => loading.value && slow.value);
const count = computed(() => (data.value && !loading.value ? data.value.results.length : null));
const examples = computed(() => (HOME_EXAMPLES[props.uiLang] || HOME_EXAMPLES.en).authors);
const fieldError = computed(() => (error.value && error.value.field ? error.value.text : ''));
const requestError = computed(() => (error.value && !error.value.field ? error.value : null));

const variantNames = (a) => normalizeVariants(a.variants).map((v) => v.name);
const cyrOf = (a) => (a.cyr_display && a.cyr_display !== a.display_name ? a.cyr_display : '');
const fill = (tpl, vars) => Object.entries(vars).reduce((s, [k, v]) => s.replace(`{${k}}`, v), tpl);

function submit() {
  emit('navigate', 'authors', {}, { q: qInput.value.trim() });
}
function useExample(name) {
  qInput.value = name;
  submit();
}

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
  loading.value = true;
  try {
    const res = await apiGet('/api/authors', { q: q.value, limit: LIMIT }, { timeoutMs: 30000, signal: mine.signal });
    if (mine !== ctl) return;
    data.value = res;
    resultKey.value++;
  } catch (e) {
    if (mine !== ctl || e.message === 'aborted') return;
    data.value = null;
    error.value = e.status === 400 ? { text: props.t.autEmpty, field: true } : { text: errorText(props.t, e), field: false };
  } finally {
    if (mine === ctl) loading.value = false;
  }
}

// A new hash state (submit, back/forward, reload) re-syncs the field and searches; the previous results stay
// on screen while the next ones load (a skeleton replaces them only after 300 ms).
watch(
  () => props.query,
  () => {
    qInput.value = q.value;
    run();
  },
  { immediate: true, deep: true },
);
onBeforeUnmount(() => ctl && ctl.abort());
</script>

<template>
  <ResultsLayout :t="t" :title="t.titleAuthors">
    <template #search>
      <UiField v-slot="bind" :label="t.homeLabelAuthors" :error="fieldError" announce>
        <UiSearchField
          v-bind="bind"
          v-model="qInput"
          :placeholder="t.autQueryPh"
          maxlength="100"
          :clear-label="t.clearBtn"
          :submit-label="t.autSearchBtn"
          :loading="loading"
          @submit="submit"
        />
      </UiField>
    </template>

    <template #count>
      <ResultCount :t="t" :count="count" :announce-key="resultKey" />
    </template>

    <div class="aup" :aria-busy="loading ? 'true' : 'false'">
      <ResultSkeleton v-if="skeleton" :t="t" />

      <UiAlert v-else-if="requestError" tone="danger" :title="t.resErrorTitle">
        {{ requestError.text }}
        <template #retry><UiButton size="sm" @click="run">{{ t.resRetry }}</UiButton></template>
      </UiAlert>

      <template v-else-if="data">
        <UiEmptyState v-if="!data.results.length" as="h2" :title="t.autNone" :description="t.autNoneSub">
          <template #icon><IconSearch :size="24" /></template>
          <template #action>
            <ul class="aup__examples">
              <li v-for="ex in examples" :key="ex"><UiChip button @click="useExample(ex)">{{ ex }}</UiChip></li>
            </ul>
          </template>
        </UiEmptyState>

        <ul v-else class="aup__list">
          <li v-for="a in data.results" :key="a.author_id">
            <UiCard as="article" class="aup__card">
              <h2 class="aup__name"><a :href="`#/author/${a.author_id}`">{{ a.display_name }}</a></h2>
              <p v-if="cyrOf(a)" class="aup__cyr">{{ cyrOf(a) }}</p>
              <UiChipList
                v-if="variantNames(a).length"
                :items="variantNames(a)"
                :max="SHOWN"
                :more-label="t.autMore"
                :less-label="t.autFewer"
                :label="t.autVariants"
              >
                <template #default="{ item }"><UiChip>{{ item }}</UiChip></template>
              </UiChipList>
              <p class="aup__meta">
                <span>{{ fill(t.autStatPapers, { n: a.paper_count }) }}</span>
                <span v-for="(j, i) in a.journals || []" :key="i">{{ j }}</span>
              </p>
            </UiCard>
          </li>
        </ul>
      </template>

      <UiEmptyState v-else-if="!q || fieldError" as="h2" :title="t.homeLabelAuthors" :description="t.autIdle">
        <template #icon><IconUsers :size="24" /></template>
        <template #action>
          <ul class="aup__examples">
            <li v-for="ex in examples" :key="ex"><UiChip button @click="useExample(ex)">{{ ex }}</UiChip></li>
          </ul>
        </template>
      </UiEmptyState>
    </div>
  </ResultsLayout>
</template>

<style scoped>
.aup {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.aup__list {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  margin: 0;
  padding: 0;
  list-style: none;
}
.aup__card :deep(.ui-card__body) {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.aup__name {
  margin: 0;
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
  overflow-wrap: anywhere;
}
.aup__name a {
  color: var(--color-fg);
  text-decoration-color: var(--color-border-strong);
}
.aup__name a:hover {
  color: var(--color-link);
}
.aup__cyr {
  margin: 0;
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
  overflow-wrap: anywhere;
}
.aup__meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-3);
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.aup__examples {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
</style>
