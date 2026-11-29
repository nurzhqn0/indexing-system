<script setup>
defineProps({
  invalid: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  id: { type: String, default: undefined },
  type: { type: String, default: 'text' },
});
const model = defineModel({ type: [String, Number], default: '' });
</script>

<template>
  <input
    :id="id"
    v-model="model"
    class="ui-input"
    :class="{ 'is-invalid': invalid }"
    :type="type"
    :disabled="disabled"
    :aria-invalid="invalid ? 'true' : undefined"
  />
</template>

<style scoped>
/* Controls always sit on --color-surface (placeholder contrast is only guaranteed there). */
.ui-input {
  display: block;
  width: 100%;
  min-height: var(--control-h);
  padding: 0 var(--control-px);
  background: var(--color-surface);
  color: var(--color-fg);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--control-radius);
  font: inherit;
  transition: border-color var(--dur-base) var(--ease-standard);
}
@media (pointer: coarse) {
  .ui-input {
    min-height: var(--touch-min);
  }
}
.ui-input::placeholder {
  color: var(--color-placeholder);
  opacity: 1;
}
.ui-input:hover:not(:disabled) {
  border-color: var(--color-fg);
}
.ui-input:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 0;
  border-color: var(--color-focus);
}
.ui-input.is-invalid {
  border-color: var(--color-danger);
}
.ui-input:disabled {
  color: var(--color-disabled-fg);
  background: var(--color-disabled-bg);
  cursor: not-allowed;
}
</style>
