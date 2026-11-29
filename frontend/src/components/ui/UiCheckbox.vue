<script setup>
import { ref, watch } from 'vue';

defineOptions({ inheritAttrs: false }); // aria-describedby etc. go to the input

const props = defineProps({
  indeterminate: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  id: { type: String, default: undefined },
});
const model = defineModel({ type: Boolean, default: false });
const input = ref(null);

// `indeterminate` is a DOM property, not an attribute; a native click clears it, so re-apply.
function apply() {
  if (input.value) input.value.indeterminate = props.indeterminate;
}
watch([() => props.indeterminate, model, input], apply, { flush: 'post', immediate: true });
</script>

<template>
  <label class="ui-check" :class="{ 'is-disabled': disabled }">
    <input
      :id="id"
      ref="input"
      v-model="model"
      v-bind="$attrs"
      class="ui-check__box"
      type="checkbox"
      :disabled="disabled"
      @change="apply"
    />
    <span class="ui-check__label"><slot /></span>
  </label>
</template>

<style scoped>
.ui-check {
  display: inline-flex;
  align-items: flex-start;
  gap: var(--space-2);
  min-height: var(--control-h-sm);
  padding: var(--space-1) 0;
  color: var(--color-fg);
  cursor: pointer;
}
@media (pointer: coarse) {
  .ui-check {
    min-height: var(--touch-min);
    align-items: center;
  }
}
.ui-check__box {
  flex: none;
  width: var(--space-5);
  height: var(--space-5);
  margin: calc(var(--space-1) / 2) 0 0;
  accent-color: var(--color-primary);
  cursor: inherit;
}
.ui-check__box:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
.ui-check__label {
  line-height: var(--leading-sm);
  padding-top: calc(var(--space-1) / 2);
}
.ui-check.is-disabled {
  color: var(--color-disabled-fg);
  cursor: not-allowed;
}
</style>
