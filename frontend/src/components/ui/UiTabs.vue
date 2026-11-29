<script setup>
import { computed, ref, useId } from 'vue';

const props = defineProps({
  tabs: { type: Array, required: true }, // [{ value, label, icon? }]
  label: { type: String, required: true }, // aria-label of the tablist
});
const model = defineModel({ type: [String, Number], default: '' });
const uid = useId();
const buttons = ref([]);

const active = computed(() => {
  const i = props.tabs.findIndex((t) => t.value === model.value);
  return i < 0 ? 0 : i;
});
const tabId = (v) => `${uid}-tab-${v}`;
const panelId = (v) => `${uid}-panel-${v}`;

function select(i) {
  const tab = props.tabs[i];
  if (!tab) return;
  model.value = tab.value;
  buttons.value[i]?.focus();
}
function onKeydown(e, i) {
  const n = props.tabs.length;
  const map = {
    ArrowRight: (i + 1) % n,
    ArrowLeft: (i - 1 + n) % n,
    Home: 0,
    End: n - 1,
  };
  if (!(e.key in map)) return;
  e.preventDefault();
  select(map[e.key]);
}
</script>

<template>
  <div class="ui-tabs">
    <div class="ui-tabs__list" role="tablist" :aria-label="label">
      <button
        v-for="(t, i) in tabs"
        :id="tabId(t.value)"
        :key="t.value"
        :ref="(el) => (buttons[i] = el)"
        type="button"
        role="tab"
        class="ui-tabs__tab"
        :class="{ 'is-active': i === active }"
        :aria-selected="i === active ? 'true' : 'false'"
        :aria-controls="panelId(t.value)"
        :tabindex="i === active ? 0 : -1"
        @click="select(i)"
        @keydown="onKeydown($event, i)"
      >
        <component :is="t.icon" v-if="t.icon" :size="20" />
        <span>{{ t.label }}</span>
      </button>
    </div>
    <div
      v-for="(t, i) in tabs"
      :id="panelId(t.value)"
      :key="t.value"
      role="tabpanel"
      class="ui-tabs__panel"
      tabindex="0"
      :aria-labelledby="tabId(t.value)"
      :hidden="i !== active"
    >
      <slot v-if="i === active" :name="`panel-${t.value}`" :tab="t" />
    </div>
  </div>
</template>

<style scoped>
.ui-tabs__list {
  display: flex;
  gap: var(--space-1);
  overflow-x: auto;
  border-bottom: 1px solid var(--color-border);
}
.ui-tabs__tab {
  display: inline-flex;
  flex: none;
  align-items: center;
  gap: var(--space-2);
  min-height: var(--control-h);
  padding: 0 var(--space-4);
  margin-bottom: -1px;
  background: transparent;
  color: var(--color-fg-muted);
  border: 0;
  border-bottom: var(--focus-ring-width) solid transparent;
  font: inherit;
  font-weight: 600;
  cursor: pointer;
  transition:
    color var(--dur-base) var(--ease-standard),
    border-color var(--dur-base) var(--ease-standard);
}
@media (pointer: coarse) {
  .ui-tabs__tab {
    min-height: var(--touch-min);
  }
}
.ui-tabs__tab:hover:not(.is-active) {
  color: var(--color-fg);
  border-bottom-color: var(--color-border-strong);
}
.ui-tabs__tab.is-active {
  color: var(--color-fg);
  border-bottom-color: var(--color-primary);
}
.ui-tabs__tab:focus-visible,
.ui-tabs__panel:focus-visible {
  outline: var(--focus-ring);
  outline-offset: calc(var(--focus-ring-offset) * -1);
}
.ui-tabs__panel {
  padding-top: var(--space-4);
}
.ui-tabs__panel[hidden] {
  display: none;
}
</style>
