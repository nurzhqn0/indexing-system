<script>
// Module level: lives for the browser session, so the list survives leaving the page for a cited article and coming Back.
import { ref } from 'vue';
export const recent = ref([]);
</script>

<script setup>
import { computed, watch, onBeforeUnmount } from 'vue';
import { UiField, UiSearchField, UiChip, UiButton, UiAlert, UiCard, UiSkeleton, UiLiveRegion } from '../components/ui/index.js';
import { IconSearch, IconSparkles } from '../components/icons/index.js';
import PageIntro from '../components/results/PageIntro.vue';
import AnswerPanel from '../components/ask/AnswerPanel.vue';
import { apiPost } from '../utils/api.js';
import { errorText } from '../utils/errors.js';
import { askCache } from '../utils/askCache.js';
import { pushRecent } from '../utils/askAnswer.js';

const props = defineProps({
  t: { type: Object, required: true },
  query: { type: Object, default: () => ({}) }, // route.query from the hash
});
const emit = defineEmits(['navigate']);

const MIN = 3;
const MAX = 500;

const q = computed(() => props.query.q || '');
const draft = ref(q.value);
// Restore a cached answer (back from a cited article); never starts a request.
const result = ref(askCache.get(q.value));
const loading = ref(false);
const elapsed = ref(0);
const errMsg = ref('');
const unavailable = ref(false);
const attempted = ref(false);
const announceKey = ref(0);
let ctl = null;
let timer = null;
// Set by submit(); lets the route watcher tell a fresh submit from reload/back/forward.
let pending = null;

const len = computed(() => draft.value.trim().length);
const valid = computed(() => len.value >= MIN && len.value <= MAX);
const rangeError = computed(() => {
  if (valid.value || (len.value === 0 && !attempted.value)) return '';
  return len.value < MIN
    ? props.t.askTooShort.replace('{min}', MIN)
    : props.t.askTooLong.replace('{max}', MAX).replace('{n}', len.value);
});
const hint = computed(() => `${props.t.askCounter.replace('{n}', len.value).replace('{max}', MAX)} · ${props.t.askHint}`);
const examples = computed(() => [props.t.askEx1, props.t.askEx2, props.t.askEx3]);
const announcement = computed(() =>
  result.value ? `${props.t.askAnswerTitle}: ${(result.value.citations || []).length} ${props.t.askSources}` : '',
);

function stopTimer() {
  clearInterval(timer);
  timer = null;
}

function submit() {
  attempted.value = true;
  if (!valid.value) return;
  const question = draft.value.trim();
  pending = question;
  emit('navigate', 'ask', {}, { q: question });
}

function useExample(ex) {
  draft.value = ex;
  submit();
}

// A recent question: fill the box and show its cached answer, no request.
function openRecent(question) {
  draft.value = question;
  emit('navigate', 'ask', {}, { q: question });
}

function cancel() {
  if (ctl) ctl.abort();
  stopTimer();
  loading.value = false;
}

function fallbackSearch() {
  emit('navigate', 'articles', {}, { mode: 'simple', q: q.value.slice(0, 300) });
}

async function run(question) {
  const mine = new AbortController();
  ctl = mine;
  loading.value = true;
  elapsed.value = 0;
  const started = Date.now();
  stopTimer();
  timer = setInterval(() => (elapsed.value = Math.floor((Date.now() - started) / 1000)), 500);
  try {
    const res = await apiPost('/api/ask', { question }, { timeoutMs: 45000, signal: mine.signal });
    askCache.set(question, res);
    recent.value = pushRecent(recent.value, question);
    if (mine === ctl) {
      result.value = res;
      announceKey.value++;
    }
  } catch (e) {
    if (mine !== ctl || e.message === 'aborted') return;
    if (e.status === 503) unavailable.value = true;
    else errMsg.value = errorText(props.t, e);
  } finally {
    if (mine === ctl) {
      loading.value = false;
      stopTimer();
    }
  }
}

// Every hash state change aborts the old request and clears the panel. Only a state that this
// component's own submit() produced starts a request; reload and back/forward just prefill
// the box, so no LLM call fires without a click.
watch(
  () => props.query,
  () => {
    if (ctl) ctl.abort();
    stopTimer();
    loading.value = false;
    result.value = null;
    errMsg.value = '';
    unavailable.value = false;
    attempted.value = false;
    draft.value = q.value;
    const go = pending !== null && pending === q.value;
    pending = null;
    if (go) run(q.value);
    else result.value = askCache.get(q.value);
  },
  { deep: true },
);

onBeforeUnmount(() => {
  if (ctl) ctl.abort();
  stopTimer();
});
</script>

<template>
  <div class="ask" :aria-busy="loading ? 'true' : 'false'">
    <PageIntro :title="t.titleAsk" :lead="t.askLead" />

    <UiCard as="section" class="ask__card">
      <UiField v-slot="bind" :label="t.askLabel" :hint="hint" :error="rangeError" announce>
        <UiSearchField
          v-bind="bind"
          v-model="draft"
          multiline
          :rows="3"
          :placeholder="t.askPlaceholder"
          :clear-label="t.clearBtn"
          :submit-label="t.askBtn"
          @submit="submit"
        >
          <template #submit-icon><IconSparkles :size="20" /></template>
        </UiSearchField>
      </UiField>

      <div class="ask__examples">
        <span class="ask__label">{{ t.askExamples }}</span>
        <ul class="ask__chips">
          <li v-for="(ex, i) in examples" :key="i">
            <UiChip button @click="useExample(ex)">{{ ex }}</UiChip>
          </li>
        </ul>
        <p class="ask__small">{{ t.askExHint }}</p>
      </div>

      <div v-if="recent.length" class="ask__examples">
        <span class="ask__label">{{ t.askRecent }}</span>
        <ul class="ask__chips">
          <li v-for="r in recent" :key="r">
            <UiChip button :pressed="r === q" @click="openRecent(r)">{{ r }}</UiChip>
          </li>
        </ul>
      </div>
    </UiCard>

    <div class="ask__out">
      <div v-if="loading" class="ask__loading">
        <div class="ask__loadhead">
          <p class="ask__status" role="status">{{ t.askLoading }}</p>
          <span class="ask__elapsed" aria-hidden="true">{{ elapsed }} {{ t.askSec }}</span>
          <UiButton size="sm" @click="cancel">{{ t.askCancel }}</UiButton>
        </div>
        <p class="ask__small">{{ t.askLoadingNote }}</p>
        <UiSkeleton height="1.5rem" width="45%" />
        <UiSkeleton :lines="6" />
      </div>

      <UiAlert v-else-if="unavailable" tone="warning" :title="t.askUnavailable">
        {{ t.askUnavailableDesc }}
        <template #retry>
          <UiButton size="sm" @click="fallbackSearch">
            <template #iconLeft><IconSearch :size="20" /></template>
            {{ t.askFallback }}
          </UiButton>
        </template>
      </UiAlert>

      <UiAlert v-else-if="errMsg" tone="danger" :title="t.askErrorTitle">{{ errMsg }}</UiAlert>

      <p v-else-if="!result" class="ask__idle">{{ q ? t.askPrefilled : t.askIdle }}</p>

      <AnswerPanel v-else :t="t" :result="result" />
    </div>

    <UiLiveRegion :message="announcement" :announce-key="announceKey" />
  </div>
</template>

<style scoped>
.ask {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
  padding-bottom: var(--space-9);
  min-width: 0;
}
.ask :deep(.intro) {
  margin-bottom: 0;
}
.ask__card {
  max-width: 56rem;
}
.ask__card :deep(.ui-card__body) {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.ask__examples {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
}
.ask__label {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-weight: 600;
}
.ask__chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
  min-width: 0;
}
.ask__chips li {
  min-width: 0;
}
.ask__chips :deep(.ui-chip) {
  max-width: 100%;
  height: auto;
}
.ask__chips :deep(.ui-chip__body) {
  padding-block: var(--space-1);
  text-align: left;
  overflow-wrap: anywhere;
}
.ask__small {
  flex-basis: 100%;
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ask__idle {
  margin: 0;
  color: var(--color-fg-muted);
}
.ask__loading {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  max-width: var(--reading-max);
}
.ask__loadhead {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}
.ask__status {
  margin: 0;
  font-weight: 600;
}
.ask__elapsed {
  color: var(--color-fg-muted);
  font-variant-numeric: tabular-nums;
}
.ask__out :deep(.ui-alert) {
  max-width: var(--reading-max);
}
</style>
