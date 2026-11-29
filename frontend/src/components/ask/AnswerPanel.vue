<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue';
import { UiBadge, UiButton, UiCard, UiLiveRegion } from '../ui/index.js';
import { IconCopy, IconCheck, IconAlertTriangle, IconInfo, IconExternalLink } from '../icons/index.js';
import AnswerParts from './AnswerParts.vue';
import { answerBlocks, formatAnswerForCopy, sourcesByN } from '../../utils/askAnswer.js';
import { decodeEntities } from '../../utils/articleText.js';
import { doiUrl } from '../../utils/links.js';
import { copyText } from '../../utils/clipboard.js';

const props = defineProps({
  t: { type: Object, required: true },
  result: { type: Object, required: true }, // POST /api/ask response
});

const COPIED_MS = 2000;
const citations = computed(() => props.result.citations || []);
const blocks = computed(() => answerBlocks(props.result.answer, citations.value));
const byN = computed(() => sourcesByN(citations.value));
const invalidCount = computed(() => (props.result.invalid_citations || []).length);
const title = (c) => decodeEntities(c.title) || props.t.artNoTitle;
const sourceLabel = (n) => props.t.askSourceAria.replace('{n}', n).replace('{title}', title(byN.value[n]));
const seconds = computed(() => (props.result.latency_ms != null ? (props.result.latency_ms / 1000).toFixed(1) : ''));

// hover/focus on a marker highlights its source card (aria-current, plus a thicker edge: not colour alone)
const active = ref(0);

// ---- copy -----------------------------------------------------------------------------------------------
const copied = ref(false);
const copyMsg = ref('');
const copyFailed = ref(false);
const announceKey = ref(0);
let timer = null;
async function copy() {
  const text = formatAnswerForCopy(props.result.answer, citations.value, { sourcesLabel: props.t.askSources });
  const ok = await copyText(text);
  clearTimeout(timer);
  copyFailed.value = !ok;
  copied.value = ok;
  copyMsg.value = ok ? props.t.askCopyDone : props.t.artCopyFailed;
  announceKey.value++;
  timer = setTimeout(() => (copied.value = false), COPIED_MS);
}
watch(() => props.result, () => {
  copied.value = false;
  copyMsg.value = '';
  active.value = 0;
});
onBeforeUnmount(() => clearTimeout(timer));
</script>

<template>
  <section class="ap" :class="{ 'has-side': citations.length }" aria-labelledby="ask-answer-h">
    <div class="ap__main">
      <div class="ap__head">
        <h2 id="ask-answer-h" class="ap__h">{{ t.askAnswerTitle }}</h2>
        <UiButton size="sm" @click="copy">
          <template #iconLeft><component :is="copied ? IconCheck : IconCopy" :size="20" /></template>
          {{ copied ? t.askCopied : t.askCopy }}
        </UiButton>
      </div>

      <div v-if="result.not_covered || result.grounded === false || result.degraded || result.truncated || invalidCount" class="ap__badges">
        <UiBadge v-if="result.not_covered" tone="neutral">
          <template #icon><IconInfo :size="16" /></template>
          {{ t.askNotCovered }}
        </UiBadge>
        <UiBadge v-if="result.grounded === false" tone="warning">{{ t.askUngrounded }}</UiBadge>
        <UiBadge v-if="result.degraded" tone="info">{{ t.askDegraded }}</UiBadge>
        <UiBadge v-if="result.truncated" tone="info">{{ t.askTruncated }}</UiBadge>
        <UiBadge v-if="invalidCount" tone="info">{{ invalidCount }} {{ t.askInvalid }}</UiBadge>
      </div>

      <div class="ap__text" :lang="result.lang || undefined">
        <template v-for="(b, i) in blocks" :key="i">
          <p v-if="b.type === 'p'" class="ap__p">
            <AnswerParts :parts="b.parts" :by-n="byN" :label="sourceLabel" @active="active = $event" />
          </p>
          <ul v-else class="ap__list">
            <li v-for="(item, k) in b.items" :key="k">
              <AnswerParts :parts="item" :by-n="byN" :label="sourceLabel" @active="active = $event" />
            </li>
          </ul>
        </template>
      </div>

      <p class="ap__note">
        <IconInfo :size="16" />
        <span>{{ t.askNote }}</span>
      </p>

      <p v-if="copyMsg" class="ap__copy" :class="{ 'is-error': copyFailed }">
        <IconAlertTriangle v-if="copyFailed" :size="16" />
        <span>{{ copyMsg }}</span>
      </p>

      <p v-if="result.model || seconds" class="ap__foot">
        <span v-if="result.model">{{ result.model }}</span>
        <span v-if="seconds">{{ seconds }} {{ t.askSec }}</span>
      </p>
    </div>

    <aside v-if="citations.length" class="ap__side" aria-labelledby="ask-sources-h">
      <UiCard as="div">
        <h2 id="ask-sources-h" class="ap__h">{{ t.askSources }}</h2>
        <ol class="ap__srcs">
          <li
            v-for="c in citations"
            :key="c.n"
            class="ap__src"
            :class="{ 'is-active': active === c.n }"
            :aria-current="active === c.n ? 'true' : undefined"
          >
            <span class="ap__src-n" aria-hidden="true">{{ c.n }}</span>
            <div class="ap__src-body">
              <a class="ap__src-title" :href="`#/article/${c.article_id}`">{{ title(c) }}</a>
              <p class="ap__src-meta">
                <span v-if="c.journal">{{ c.journal }}</span>
                <span v-if="c.year">{{ c.year }}</span>
              </p>
              <a v-if="doiUrl(c.doi)" class="ap__ext" :href="doiUrl(c.doi)" target="_blank" rel="noopener noreferrer">
                <span>{{ t.artDoi }}: {{ c.doi }}</span>
                <IconExternalLink :size="16" />
                <span class="visually-hidden">{{ t.resNewTab }}</span>
              </a>
            </div>
          </li>
        </ol>
      </UiCard>
    </aside>

    <UiLiveRegion :message="copyMsg" :announce-key="announceKey" :delay="0" />
  </section>
</template>

<style scoped>
.ap {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
  align-items: start;
}
@media (min-width: 64rem) {
  .ap.has-side {
    grid-template-columns: minmax(0, var(--reading-max)) minmax(0, 24rem);
    column-gap: var(--space-8);
  }
  .ap__side {
    position: sticky;
    top: calc(var(--header-h, 4rem) + var(--space-4));
    max-height: calc(100vh - var(--header-h, 4rem) - var(--space-8));
    overflow-y: auto;
  }
}
.ap__main {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.ap__head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
}
.ap__h {
  margin: 0;
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
}
.ap__badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.ap__badges :deep(.ui-badge) {
  white-space: normal;
  padding-block: var(--space-1);
}
.ap__text {
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
  overflow-wrap: anywhere;
}
.ap__p {
  margin: 0 0 var(--space-4);
}
.ap__list {
  margin: 0 0 var(--space-4);
  padding-left: var(--space-6);
}
.ap__list li {
  margin-bottom: var(--space-3);
}
.ap__note,
.ap__copy {
  display: flex;
  align-items: flex-start;
  gap: var(--space-2);
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ap__note svg,
.ap__copy svg {
  flex: none;
  margin-top: calc(var(--space-1) / 2);
}
.ap__copy.is-error {
  color: var(--color-danger-fg);
}
.ap__foot {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin: 0;
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border);
  color: var(--color-fg-muted);
  font-size: var(--text-xs);
  line-height: var(--leading-xs);
}
.ap__side :deep(.ui-card__body) {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.ap__srcs {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}
.ap__src {
  display: flex;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-left: 2px solid var(--color-border);
  border-radius: var(--radius-sm);
  transition: background-color var(--dur-fast) var(--ease-standard);
}
.ap__src.is-active {
  padding-left: calc(var(--space-3) - 2px);
  border-left-width: 4px;
  border-left-color: var(--color-primary);
  background: var(--color-surface-2);
}
.ap__src-n {
  flex: none;
  min-width: var(--space-5);
  color: var(--color-fg-muted);
  font-weight: 600;
}
.ap__src.is-active .ap__src-n {
  color: var(--color-fg);
}
.ap__src-body {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  overflow-wrap: anywhere;
}
.ap__src-title {
  font-weight: 600;
  padding-block: var(--space-1);
  margin-block: calc(var(--space-1) * -1);
}
.ap__src-meta {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-3);
  margin: 0;
  color: var(--color-fg-muted);
}
.ap__ext {
  display: inline-flex;
  min-height: var(--space-6);
  align-items: center;
  gap: var(--space-1);
}
.ap__ext svg {
  flex: none;
}
</style>
