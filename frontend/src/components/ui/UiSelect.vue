<script setup>
import IconChevronDown from '../icons/IconChevronDown.vue';

defineOptions({ inheritAttrs: false }); // attrs (aria-describedby ...) go to the control

defineProps({
  invalid: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  id: { type: String, default: undefined },
});
const model = defineModel({ type: [String, Number], default: '' });
</script>

<template>
  <div class="ui-select">
    <select
      v-bind="$attrs"
      :id="id"
      v-model="model"
      class="ui-select__control"
      :class="{ 'is-invalid': invalid }"
      :disabled="disabled"
      :aria-invalid="invalid ? 'true' : undefined"
    >
      <slot />
    </select>
    <span class="ui-select__chevron" aria-hidden="true"><IconChevronDown :size="20" /></span>
  </div>
</template>

<style scoped>
.ui-select {
  position: relative;
  display: block;
}
.ui-select__control {
  display: block;
  width: 100%;
  min-height: var(--control-h);
  padding: 0 calc(var(--control-px) + var(--space-6)) 0 var(--control-px);
  appearance: none;
  background: var(--color-surface);
  color: var(--color-fg);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--control-radius);
  font: inherit;
  cursor: pointer;
  transition: border-color var(--dur-base) var(--ease-standard);
}
@media (pointer: coarse) {
  .ui-select__control {
    min-height: var(--touch-min);
  }
}
.ui-select__control:hover:not(:disabled) {
  border-color: var(--color-fg);
}
.ui-select__control:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 0;
  border-color: var(--color-focus);
}
.ui-select__control.is-invalid {
  border-color: var(--color-danger);
}
.ui-select__control:disabled {
  color: var(--color-disabled-fg);
  background: var(--color-disabled-bg);
  cursor: not-allowed;
}
.ui-select__chevron {
  position: absolute;
  top: 50%;
  right: var(--space-3);
  display: inline-flex;
  color: var(--color-fg-muted);
  pointer-events: none;
  translate: 0 -50%;
}
</style>
