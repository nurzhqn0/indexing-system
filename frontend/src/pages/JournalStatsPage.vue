<script setup>
import { computed } from 'vue';
import { UiCard } from '../components/ui/index.js';
import JournalsSubnav from '../components/shell/JournalsSubnav.vue';
import PageIntro from '../components/results/PageIntro.vue';
import { journals } from '../utils/searchEngine.js';
import { computeRegistryStats } from '../utils/registryStats.js';

defineProps({
  t: { type: Object, required: true },
  queries: { type: Object, default: () => ({}) },
});

// numbers come from the registry list itself
const stats = computeRegistryStats(journals);
const cards = computed(() => [
  { key: 'total', n: stats.total },
  { key: 'itcs', n: stats.itcs },
]);
</script>

<template>
  <div class="st">
    <PageIntro :title="t.titleStats" :lead="`${t.subtitle} (${t.dataDate})`">
      <template #nav><JournalsSubnav :t="t" current="stats" :queries="queries" /></template>
    </PageIntro>

    <div class="st__cards">
      <UiCard v-for="c in cards" :key="c.key" as="section">
        <p class="st__n">{{ c.n }}</p>
        <p class="st__label">{{ c.key === 'total' ? t.statsTotal : t.statsItcs }}</p>
      </UiCard>
      <UiCard v-for="l in stats.levels" :key="l.level" as="section">
        <p class="st__n">{{ l.count }}</p>
        <p class="st__label">{{ t.jLevelN.replace('{n}', l.level) }}</p>
      </UiCard>
    </div>

    <UiCard as="section" aria-labelledby="st-levels">
      <h2 id="st-levels" class="st__h">{{ t.statsByLevel }}</h2>
      <ul class="st__bars">
        <li v-for="l in stats.levels" :key="l.level" class="st__bar">
          <span class="st__bar-label">{{ t.jLevelN.replace('{n}', l.level) }}</span>
          <span class="st__track" aria-hidden="true"><span class="st__fill" :style="{ width: `${(l.count / stats.max) * 100}%` }" /></span>
          <span class="st__bar-value">{{ t.statsBarValue.replace('{count}', l.count).replace('{total}', stats.total) }}</span>
        </li>
      </ul>
    </UiCard>

    <p class="st__source"><strong>{{ t.sourceDoc }}:</strong> {{ t.sourceDocValue }}</p>
    <p class="st__disclaimer">{{ t.disclaimer }}</p>
  </div>
</template>

<style scoped>
.st {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  max-width: var(--content-max);
  margin: 0 auto;
}
.st :deep(.intro) {
  margin-bottom: 0;
}
.st__cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
  gap: var(--space-4);
}
.st__cards p,
.st__bars,
.st__source,
.st__disclaimer {
  margin: 0;
}
.st__n {
  font-family: var(--font-serif);
  font-size: var(--text-3xl);
  line-height: var(--leading-3xl);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.st__label {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
.st__h {
  margin: 0 0 var(--space-3);
  font-size: var(--text-xl);
}
.st__bars {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: 0;
  list-style: none;
}
.st__bar {
  display: grid;
  grid-template-columns: 6rem minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-3);
  font-size: var(--text-sm);
}
.st__track {
  display: block;
  height: var(--space-4);
  background: var(--color-surface-2);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-full);
  overflow: hidden;
}
.st__fill {
  display: block;
  height: 100%;
  background: var(--color-primary);
}
.st__bar-value {
  font-variant-numeric: tabular-nums;
  text-align: right;
}
.st__source,
.st__disclaimer {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
@media (max-width: 40rem) {
  .st__bar {
    grid-template-columns: minmax(0, 1fr) auto;
  }
  .st__track {
    grid-column: 1 / -1;
    order: 3;
  }
}
</style>
