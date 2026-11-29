<script setup>
import { computed } from 'vue';

defineOptions({ inheritAttrs: false }); // attrs (aria-describedby ...) go to the control

defineProps({
  invalid: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  id: { type: String, default: undefined },
  rows: { type: [Number, String], default: 4 },
  maxlength: { type: Number, default: 0 },
});
const model = defineModel({ type: String, default: '' });
const length = computed(() => (model.value || '').length);
</script>

<template>
  <div class="ui-textarea">
    <textarea
      v-bind="$attrs"
      :id="id"
      v-model="model"
      class="ui-textarea__control"
      :class="{ 'is-invalid': invalid, 'has-counter': maxlength > 0 }"
      :rows="rows"
      :maxlength="maxlength > 0 ? maxlength : undefined"
      :disabled="disabled"
      :aria-invalid="invalid ? 'true' : undefined"
    />
    <div v-if="maxlength > 0" class="ui-textarea__counter">
      <slot name="counter" :length="length" :max="maxlength">{{ length }} / {{ maxlength }}</slot>
    </div>
  </div>
</template>

<style scoped>
.ui-textarea {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.ui-textarea__control {
  display: block;
  width: 100%;
  min-height: calc(var(--control-h) * 2);
  padding: var(--space-2) var(--control-px);
  background: var(--color-surface);
  color: var(--color-fg);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--control-radius);
  font: inherit;
  line-height: var(--leading-base);
  resize: vertical;
  transition: border-color var(--dur-base) var(--ease-standard);
}
.ui-textarea__control::placeholder {
  color: var(--color-placeholder);
  opacity: 1;
}
.ui-textarea__control:hover:not(:disabled) {
  border-color: var(--color-fg);
}
.ui-textarea__control:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 0;
  border-color: var(--color-focus);
}
.ui-textarea__control.is-invalid {
  border-color: var(--color-danger);
}
.ui-textarea__control:disabled {
  color: var(--color-disabled-fg);
  background: var(--color-disabled-bg);
  cursor: not-allowed;
}
.ui-textarea__counter {
  align-self: flex-end;
  font-size: var(--text-xs);
  line-height: var(--leading-xs);
  color: var(--color-fg-muted);
  font-variant-numeric: tabular-nums;
}
</style>
