<script setup>
import { computed } from 'vue';
import { UiCard, UiBadge } from '../ui/index.js';
import { IconBookOpen, IconFileText } from '../icons/index.js';
import { isRemoved } from '../../utils/searchEngine.js';

const props = defineProps({
  t: { type: Object, required: true },
  items: { type: Array, required: true },
  table: { type: Boolean, default: false }, // real <table> from 75rem, cards below
});
defineEmits(['select']);

const key = (j) => j.journal_id || j.no;
const score = (j) => (j.score !== undefined && j.score !== null ? Number(j.score).toFixed(3) : '');
const scored = computed(() => props.items.some((j) => score(j))); // browsing the full list ranks nothing
</script>

<template>
  <div v-if="table" class="jr__wrap">
    <table class="jr__table">
      <caption class="visually-hidden">{{ t.jTableCaption }}</caption>
      <thead>
        <tr>
          <th scope="col">{{ t.thTitle }}</th>
          <th scope="col">{{ t.thPublisher }}</th>
          <th scope="col">{{ t.thLevel }}</th>
          <th scope="col">{{ t.thStatus }}</th>
          <th scope="col">{{ t.thItcs }}</th>
          <th v-if="scored" scope="col" class="jr__num">{{ t.thScore }}</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="j in items" :key="key(j)" class="jr__row" @click="$emit('select', j)">
          <td>
            <button type="button" class="jr__title" :aria-label="t.jOpen.replace('{title}', j.title)" @click.stop="$emit('select', j)">{{ j.title }}</button>
            <span v-if="j.alt_title" class="jr__alt">{{ j.alt_title }}</span>
          </td>
          <td class="jr__pub">{{ j.publisher }}<span v-if="j.subject" class="jr__subject">{{ j.subject }}</span></td>
          <td>
            <UiBadge tone="info"><template #icon><IconBookOpen :size="16" /></template>{{ t.jLevelN.replace('{n}', j.level) }}</UiBadge>
          </td>
          <td><UiBadge :tone="isRemoved(j) ? 'warning' : 'success'">{{ isRemoved(j) ? t.jStatusRemoved : t.jStatusActive }}</UiBadge></td>
          <td>
            <UiBadge v-if="j.is_itcs"><template #icon><IconFileText :size="16" /></template>{{ t.jItcs }}</UiBadge>
            <template v-else><span class="visually-hidden">{{ t.jNotItcs }}</span><span aria-hidden="true">—</span></template>
          </td>
          <td v-if="scored" class="jr__num">{{ score(j) }}</td>
        </tr>
      </tbody>
    </table>
  </div>

  <ul v-else class="jr__cards">
    <li v-for="j in items" :key="key(j)">
      <UiCard as="article" interactive>
        <h2 class="jr__card-title">
          <button type="button" class="jr__title jr__title--card" @click="$emit('select', j)">{{ j.title }}</button>
        </h2>
        <p v-if="j.alt_title" class="jr__alt">{{ j.alt_title }}</p>
        <p class="jr__pub">{{ j.publisher }}</p>
        <div class="jr__badges">
          <UiBadge tone="info"><template #icon><IconBookOpen :size="16" /></template>{{ t.jLevelN.replace('{n}', j.level) }}</UiBadge>
          <UiBadge :tone="isRemoved(j) ? 'warning' : 'success'">{{ isRemoved(j) ? t.jStatusRemoved : t.jStatusActive }}</UiBadge>
          <UiBadge v-if="j.is_itcs"><template #icon><IconFileText :size="16" /></template>{{ t.jItcs }}</UiBadge>
          <span v-if="score(j)" class="jr__score">{{ t.thScore }}: {{ score(j) }}</span>
        </div>
      </UiCard>
    </li>
  </ul>
</template>

<style scoped>
.jr__wrap {
  overflow-x: auto;
  background: var(--color-surface);
  border: var(--card-border);
  border-radius: var(--card-radius);
}
.jr__table {
  width: 100%;
  border-collapse: collapse;
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.jr__table th {
  padding: var(--space-3);
  text-align: left;
  background: var(--color-surface-2);
  color: var(--color-fg-muted);
  font-weight: 600;
  border-bottom: 1px solid var(--color-border);
}
.jr__table td {
  padding: var(--space-3);
  vertical-align: top;
  border-bottom: 1px solid var(--color-border);
}
.jr__table tr:last-child td {
  border-bottom: 0;
}
.jr__table .ui-badge {
  min-width: max-content;
}
.jr__row {
  cursor: pointer;
}
.jr__row:hover td {
  background: var(--color-surface-2);
}
.jr__num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.jr__title {
  display: block;
  min-height: var(--space-6);
  padding: var(--space-1) 0;
  background: none;
  border: 0;
  color: var(--color-link);
  font: inherit;
  font-weight: 600;
  text-align: left;
  text-decoration: underline;
  text-underline-offset: 0.15em;
  cursor: pointer;
}
.jr__title:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
.jr__title--card {
  min-height: 0;
  padding: 0;
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
}
.jr__title--card::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: var(--card-radius);
}
.jr__alt,
.jr__subject {
  display: block;
  color: var(--color-fg-muted);
}
.jr__pub {
  margin: 0;
  color: var(--color-fg-muted);
  overflow-wrap: anywhere;
}
.jr__card-title {
  margin: 0;
}
.jr__cards {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  margin: 0;
  padding: 0;
  list-style: none;
}
.jr__cards p {
  margin: 0;
}
.jr__badges {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}
.jr__score {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-variant-numeric: tabular-nums;
}
</style>
