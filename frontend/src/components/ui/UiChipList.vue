<script setup>
import { computed, ref } from 'vue';

const props = defineProps({
  items: { type: Array, required: true },
  max: { type: Number, default: 0 }, // 0 = show all
  moreLabel: { type: String, default: '' }, // read after "+n", e.g. "more authors"
  lessLabel: { type: String, default: '' }, // button text when expanded
  label: { type: String, default: '' }, // aria-label of the list
});
if (import.meta.env.DEV && props.max > 0 && (!props.moreLabel || !props.lessLabel)) {
  console.warn('UiChipList: with max, pass moreLabel and lessLabel (disclosure accessible names)');
}
const expanded = ref(false);
const limited = computed(() => props.max > 0 && props.items.length > props.max);
const visible = computed(() => (limited.value && !expanded.value ? props.items.slice(0, props.max) : props.items));
const hidden = computed(() => props.items.length - props.max);
const keyOf = (item, i) => (item && typeof item === 'object' ? (item.key ?? item.id ?? i) : item);
</script>

<template>
  <ul class="ui-chiplist" :aria-label="label || undefined">
    <li v-for="(item, i) in visible" :key="keyOf(item, i)">
      <slot :item="item" :index="i" />
    </li>
    <li v-if="limited">
      <button type="button" class="ui-chiplist__toggle" :aria-expanded="expanded ? 'true' : 'false'" @click="expanded = !expanded">
        <template v-if="expanded">{{ lessLabel }}</template>
        <template v-else>
          +{{ hidden }}<span v-if="moreLabel" class="visually-hidden"> {{ moreLabel }}</span>
        </template>
      </button>
    </li>
  </ul>
</template>

<style scoped>
.ui-chiplist {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.ui-chiplist__toggle {
  display: inline-flex;
  align-items: center;
  min-height: calc(var(--space-6) + var(--space-1));
  padding: 0 var(--space-3);
  background: transparent;
  color: var(--color-link);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-full);
  font: inherit;
  font-size: var(--text-sm);
  font-weight: 600;
  cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-standard);
}
.ui-chiplist__toggle:hover {
  background: var(--color-surface-2);
}
.ui-chiplist__toggle:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
@media (pointer: coarse) {
  .ui-chiplist__toggle {
    min-height: var(--touch-min);
  }
}
</style>
