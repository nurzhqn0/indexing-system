<script setup>
import { computed } from 'vue';
import IconX from '../icons/IconX.vue';

const props = defineProps({
  href: { type: String, default: '' }, // renders <a>
  button: { type: Boolean, default: false }, // renders <button> (emits click)
  removable: { type: Boolean, default: false },
  removeLabel: { type: String, default: '' }, // required when removable
  pressed: { type: Boolean, default: null }, // toggle chip (button): aria-pressed; null = not a toggle
});
const emit = defineEmits(['click', 'remove']);
if (import.meta.env.DEV && props.removable && !props.removeLabel) {
  console.warn('UiChip: removable chips need a removeLabel (accessible name of the remove button)');
}
const tag = computed(() => (props.href ? 'a' : props.button ? 'button' : 'span'));
const interactive = computed(() => tag.value !== 'span');
</script>

<template>
  <span class="ui-chip" :class="{ 'is-removable': removable, 'is-pressed': pressed === true }">
    <component
      :is="tag"
      class="ui-chip__body"
      :class="{ 'is-interactive': interactive }"
      :href="href || undefined"
      :type="tag === 'button' ? 'button' : undefined"
      :aria-pressed="tag === 'button' && pressed !== null ? String(pressed) : undefined"
      @click="interactive && emit('click', $event)"
    >
      <slot />
    </component>
    <button v-if="removable" type="button" class="ui-chip__remove" :aria-label="removeLabel" @click="emit('remove')">
      <IconX :size="16" />
    </button>
  </span>
</template>

<style scoped>
.ui-chip {
  display: inline-flex;
  align-items: center;
  min-height: calc(var(--space-6) + var(--space-1));
  background: var(--color-surface-2);
  color: var(--color-fg);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-full);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  transition: border-color var(--dur-fast) var(--ease-standard);
}
.ui-chip.is-pressed {
  background: var(--color-primary);
  color: var(--color-on-primary);
  border-color: var(--color-primary);
}
.ui-chip.is-pressed:hover:has(.is-interactive) {
  background: var(--color-primary-hover);
  border-color: var(--color-primary-hover);
}
.ui-chip:hover:has(.is-interactive) {
  border-color: var(--color-border-strong);
}
.ui-chip__body {
  display: inline-flex;
  align-items: center;
  min-height: inherit;
  padding: 0 var(--space-3);
  background: transparent;
  color: inherit;
  border: 0;
  border-radius: var(--radius-full);
  font: inherit;
  text-decoration: none;
}
.is-removable .ui-chip__body {
  padding-right: var(--space-1);
}
.ui-chip__body.is-interactive {
  cursor: pointer;
}
.ui-chip__body:focus-visible,
.ui-chip__remove:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 0;
}
.ui-chip__remove {
  flex: none;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: var(--space-6);
  height: var(--space-6);
  margin-right: var(--space-1);
  padding: 0;
  background: transparent;
  color: var(--color-fg-muted);
  border: 0;
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-standard);
}
.ui-chip__remove:hover {
  background: var(--color-border);
  color: var(--color-fg);
}
@media (pointer: coarse) {
  .ui-chip__body.is-interactive {
    min-height: var(--touch-min);
  }
  .ui-chip__remove {
    width: var(--touch-min);
    height: var(--touch-min);
  }
}
</style>
