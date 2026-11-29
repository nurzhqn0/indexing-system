<script setup>
import { computed, useId } from 'vue';
import IconAlertTriangle from '../icons/IconAlertTriangle.vue';

const props = defineProps({
  label: { type: String, required: true },
  hint: { type: String, default: '' },
  error: { type: String, default: '' },
  announce: { type: Boolean, default: false }, // error appeared after a submit: role="alert"
  id: { type: String, default: '' },
});

const uid = useId();
const fieldId = computed(() => props.id || `f-${uid}`);
const hintId = computed(() => `${fieldId.value}-hint`);
const errorId = computed(() => `${fieldId.value}-error`);
const describedby = computed(
  () => [props.hint && hintId.value, props.error && errorId.value].filter(Boolean).join(' ') || undefined,
);
// Bind to the control: <UiInput v-bind="slotProps" />
const bind = computed(() => ({
  id: fieldId.value,
  'aria-describedby': describedby.value,
  invalid: !!props.error,
}));
</script>

<template>
  <div class="ui-field">
    <label class="ui-field__label" :for="fieldId">{{ label }}</label>
    <slot v-bind="bind" />
    <p v-if="hint" :id="hintId" class="ui-field__hint">{{ hint }}</p>
    <p v-if="error" :id="errorId" class="ui-field__error" :role="announce ? 'alert' : undefined">
      <IconAlertTriangle :size="16" />
      <span>{{ error }}</span>
    </p>
  </div>
</template>

<style scoped>
.ui-field {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.ui-field__label {
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  font-weight: 600;
  color: var(--color-fg);
}
.ui-field__hint,
.ui-field__error {
  margin: 0;
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ui-field__hint {
  color: var(--color-fg-muted);
}
.ui-field__error {
  display: flex;
  align-items: flex-start;
  gap: var(--space-1);
  color: var(--color-danger-fg);
}
.ui-field__error svg {
  flex: none;
  margin-top: calc(var(--space-1) / 2);
}
</style>
