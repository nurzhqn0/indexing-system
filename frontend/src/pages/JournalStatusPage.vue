<script setup>
import { ref, watch } from 'vue';
import { UiCard, UiField, UiSearchField, UiAlert, UiChip, UiButton, UiBadge } from '../components/ui/index.js';
import { IconBookOpen } from '../components/icons/index.js';
import JournalsSubnav from '../components/shell/JournalsSubnav.vue';
import PageIntro from '../components/results/PageIntro.vue';
import { STATUS_SAMPLES } from '../utils/demoInputs.js';

const props = defineProps({
  t: { type: Object, required: true },
  loading: { type: Boolean, default: false },
  result: { type: Object, default: null },
  query: { type: String, default: '' }, // the q in the URL; the field follows it
  queries: { type: Object, default: () => ({}) },
});
const emit = defineEmits(['check', 'open-card']);

const text = ref(props.query);
watch(() => props.query, (q) => { text.value = q; });

function check(value = text.value) {
  const v = String(value).trim();
  if (!v) return;
  text.value = v;
  emit('check', v);
}
</script>

<template>
  <div class="sp">
    <PageIntro :title="t.titleStatus" :lead="t.isRecommendedTitle">
      <template #nav><JournalsSubnav :t="t" current="status" :queries="queries" /></template>
    </PageIntro>

    <UiCard as="section" class="sp__card">
      <UiField v-slot="bind" :label="t.statusFieldLabel">
        <UiSearchField
          v-bind="bind"
          v-model="text"
          :placeholder="t.statusSearchPlaceholder"
          :clear-label="t.clearBtn"
          :submit-label="loading ? t.checkingBtn : t.checkBtn"
          :loading="loading"
          @submit="check"
        />
      </UiField>
      <div class="sp__samples">
        <span class="sp__samples-label">{{ t.sampleQueries }}</span>
        <ul class="sp__chips">
          <li v-for="s in STATUS_SAMPLES" :key="s"><UiChip button @click="check(s)">{{ s }}</UiChip></li>
        </ul>
      </div>
    </UiCard>

    <div class="sp__result" :aria-busy="loading ? 'true' : 'false'">
      <template v-if="!loading && result && result.found">
        <UiAlert tone="success" :title="t.statusFoundTitle.replace('{level}', result.level)">
          {{ t.sourceDoc }}: {{ t.sourceDocValue }}
        </UiAlert>
        <UiCard as="article">
          <h2 class="sp__title">{{ result.title }}</h2>
          <div class="sp__badges">
            <UiBadge tone="success">{{ t.jStatusActive }}</UiBadge>
            <UiBadge tone="info"><template #icon><IconBookOpen :size="16" /></template>{{ t.jLevelN.replace('{n}', result.level) }}</UiBadge>
          </div>
          <dl class="sp__kv">
            <template v-if="result.issns && result.issns.length">
              <dt>{{ t.issnLabel }}</dt>
              <dd>{{ result.issns.join(', ') }}</dd>
            </template>
            <dt>{{ t.publisherLabel }}</dt>
            <dd>{{ result.publisher || '—' }}</dd>
            <dt>{{ t.inclusionOrder }}</dt>
            <dd>{{ result.order || '—' }}</dd>
          </dl>
          <UiButton variant="secondary" size="sm" class="sp__open" @click="$emit('open-card', result)">{{ t.openCard }}</UiButton>
        </UiCard>
      </template>

      <UiAlert v-else-if="!loading && result && result.issnUnknown" tone="warning" :title="t.statusIssnTitle">
        {{ t.statusIssnDesc }}
      </UiAlert>

      <template v-else-if="!loading && result && !result.found">
        <UiAlert tone="warning" :title="t.statusNotFoundTitle">
          “{{ result.query }}” {{ t.notFoundDesc }}
        </UiAlert>
        <UiCard v-if="result.suggestions && result.suggestions.length" as="section">
          <h2 class="sp__sub">{{ t.didYouMean }}</h2>
          <ul class="sp__chips">
            <li v-for="s in result.suggestions" :key="s.journal_id">
              <UiChip button @click="check(s.title)">{{ s.title }} ({{ t.jLevelN.replace('{n}', s.level) }})</UiChip>
            </li>
          </ul>
        </UiCard>
      </template>
    </div>

    <p class="sp__disclaimer">{{ t.disclaimer }}</p>
  </div>
</template>

<style scoped>
.sp {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  max-width: 48rem;
}
.sp :deep(.intro) {
  margin-bottom: 0;
}
.sp :deep(.ui-card__body) {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.sp__open {
  align-self: flex-start;
}
.sp__samples {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
}
.sp__samples-label {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-weight: 600;
}
.sp__chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.sp__result {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.sp__title {
  margin: 0;
  font-size: var(--text-xl);
  overflow-wrap: anywhere;
}
.sp__sub {
  margin: 0;
  font-size: var(--text-lg);
}
.sp__badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.sp__kv {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-1);
  margin: 0;
}
.sp__kv dt {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
.sp__kv dd {
  margin: 0 0 var(--space-2);
  overflow-wrap: anywhere;
}
.sp__disclaimer {
  margin: 0;
  padding: var(--space-3) var(--space-4);
  background: var(--color-surface-2);
  border-left: var(--space-1) solid var(--color-primary);
  border-radius: 0 var(--radius-md) var(--radius-md) 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
</style>
