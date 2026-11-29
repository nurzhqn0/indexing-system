<script setup>
import { computed, ref } from 'vue';

const props = defineProps({
  options: { type: Array, required: true }, // [{ value, label, icon? }]
  label: { type: String, required: true }, // aria-label of the group
  compact: { type: Boolean, default: false }, // icons only (labels stay for screen readers)
  fill: { type: Boolean, default: false }, // narrow screens: fill the row, equal columns
});
const model = defineModel({ type: [String, Number], default: '' });
const buttons = ref([]);

const tabbable = computed(() => {
  const i = props.options.findIndex((o) => o.value === model.value);
  return i < 0 ? 0 : i;
});

function select(i) {
  const opt = props.options[i];
  if (!opt) return;
  model.value = opt.value;
  buttons.value[i]?.focus();
}
function onKeydown(e, i) {
  const n = props.options.length;
  const map = {
    ArrowRight: (i + 1) % n,
    ArrowDown: (i + 1) % n,
    ArrowLeft: (i - 1 + n) % n,
    ArrowUp: (i - 1 + n) % n,
    Home: 0,
    End: n - 1,
  };
  if (!(e.key in map)) return;
  e.preventDefault();
  select(map[e.key]);
}
</script>

<template>
  <div class="ui-seg" :class="{ 'is-compact': compact, 'is-fill': fill }" role="radiogroup" :aria-label="label">
    <button
      v-for="(o, i) in options"
      :key="o.value"
      :ref="(el) => (buttons[i] = el)"
      type="button"
      role="radio"
      class="ui-seg__item"
      :class="{ 'is-checked': o.value === model, 'has-icon': !!o.icon }"
      :aria-checked="o.value === model ? 'true' : 'false'"
      :tabindex="i === tabbable ? 0 : -1"
      @click="select(i)"
      @keydown="onKeydown($event, i)"
    >
      <component :is="o.icon" v-if="o.icon" :size="20" />
      <span :class="{ 'visually-hidden': compact }">{{ o.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.ui-seg {
  display: inline-flex;
  gap: var(--space-1);
  padding: var(--space-1);
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--control-radius);
}
.ui-seg__item {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  min-height: calc(var(--control-h) - var(--space-2) - 2 * 1px);
  min-width: var(--control-h-sm);
  padding: 0 var(--space-4);
  background: transparent;
  color: var(--color-fg);
  border: 0;
  border-radius: var(--radius-sm);
  font: inherit;
  font-weight: 600;
  font-size: var(--text-sm);
  cursor: pointer;
  transition:
    background-color var(--dur-base) var(--ease-standard),
    color var(--dur-base) var(--ease-standard);
}
@media (pointer: coarse) {
  .ui-seg__item {
    min-height: var(--touch-min);
    min-width: var(--touch-min);
  }
}
.ui-seg__item :deep(svg) {
  flex: none;
}
/* narrow: the group fills the row, options share it equally; icons sit above short wrapping text */
@media (max-width: 40rem) {
  .ui-seg.is-fill {
    display: flex;
    width: 100%;
  }
  .ui-seg.is-fill .ui-seg__item {
    flex: 1 1 0;
    min-width: 0;
    padding: var(--space-1) var(--space-2);
    font-size: var(--text-xs);
    line-height: var(--leading-xs);
    text-align: center;
    overflow-wrap: anywhere;
  }
  .ui-seg.is-fill .ui-seg__item.has-icon {
    flex-direction: column;
    gap: var(--space-1);
  }
}
.ui-seg__item:hover:not(.is-checked) {
  background: var(--color-surface-2);
}
.ui-seg__item.is-checked {
  background: var(--color-primary);
  color: var(--color-on-primary);
}
.ui-seg__item:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
</style>
