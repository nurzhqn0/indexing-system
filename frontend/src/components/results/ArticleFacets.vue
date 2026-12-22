<script setup>
import { computed } from 'vue';
import { UiChip } from '../ui/index.js';
import { IconCheck, IconChevronDown } from '../icons/index.js';
import { langName } from '../../utils/lang.js';

// Facet groups (year, source, language) as toggle chips with counts. `selected` is a Set of "kind:value" ids;
// the page decides when a toggle takes effect (live on desktop, on Apply in the sheet).
const props = defineProps({
  t: { type: Object, required: true },
  facets: { type: Object, default: () => ({}) },
  selected: { type: Object, required: true }, // Set<string>
});
defineEmits(['toggle']);

const groups = computed(() => {
  const f = props.facets || {};
  return [
    { kind: 'year', title: props.t.artFacetYear, items: (f.year || []).filter((x) => x.value !== null).map((x) => ({ value: String(x.value), label: String(x.value), count: x.count })) },
    { kind: 'source', title: props.t.artFacetSource, items: (f.source || []).map((x) => ({ value: x.source_key, label: x.source_key.toUpperCase(), count: x.count, sub: x.journal })) },
    { kind: 'lang', title: props.t.artFacetLang, items: (f.lang || []).filter((x) => x.value !== null).map((x) => ({ value: String(x.value), label: langName(props.t, x.value), count: x.count })) },
  ].filter((g) => g.items.length);
});
const id = (g, it) => `${g.kind}:${it.value}`;
</script>

<template>
  <div class="fc">
    <details v-for="g in groups" :key="g.kind" class="fc__group" open>
      <summary class="fc__summary">
        <span>{{ g.title }}</span>
        <IconChevronDown :size="20" class="fc__icon" />
      </summary>
      <ul class="fc__list">
        <li v-for="it in g.items" :key="it.value" class="fc__item">
          <UiChip button :pressed="selected.has(id(g, it))" @click="$emit('toggle', { kind: g.kind, value: it.value })">
            <IconCheck v-if="selected.has(id(g, it))" :size="16" class="fc__check" />
            <span>{{ it.label }}</span>
            <span class="fc__count">{{ it.count }}</span>
          </UiChip>
          <span v-if="it.sub" class="fc__sub">{{ it.sub }}</span>
        </li>
      </ul>
    </details>
  </div>
</template>

<style scoped>
.fc {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.fc__group + .fc__group {
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}
.fc__summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  min-height: var(--control-h-sm);
  font-weight: 600;
  cursor: pointer;
  list-style: none;
}
.fc__summary::-webkit-details-marker {
  display: none;
}
.fc__icon {
  color: var(--color-fg-muted);
  transition: rotate var(--dur-fast) var(--ease-standard);
}
.fc__group[open] .fc__icon {
  rotate: 180deg;
}
.fc__list {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: var(--space-2) 0 0;
  padding: 0;
  list-style: none;
}
.fc__item {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-1);
  max-width: 100%;
}
.fc__check {
  margin-right: var(--space-1);
}
.fc__count {
  margin-left: var(--space-2);
  font-variant-numeric: tabular-nums;
  opacity: 1;
}
.fc__sub {
  color: var(--color-fg-muted);
  font-size: var(--text-xs);
  line-height: var(--leading-xs);
}
</style>
