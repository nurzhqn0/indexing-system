<script setup>
import { computed } from 'vue';
import IconLoader from '../icons/IconLoader.vue';

const props = defineProps({
  variant: { type: String, default: 'secondary' }, // primary | secondary | ghost | danger
  size: { type: String, default: 'md' }, // md | sm
  type: { type: String, default: 'button' },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  href: { type: String, default: '' },
});

const isLink = computed(() => !!props.href);
const inactive = computed(() => props.disabled || props.loading);

// aria-disabled (loading, links) keeps focus; clicks are swallowed here.
function onClick(e) {
  if (!inactive.value) return;
  e.preventDefault();
  e.stopImmediatePropagation();
}
</script>

<template>
  <component
    :is="isLink ? 'a' : 'button'"
    class="ui-btn"
    :class="[`ui-btn--${variant}`, `ui-btn--${size}`, { 'is-disabled': disabled, 'is-loading': loading }]"
    :href="isLink && !inactive ? href : undefined"
    :type="isLink ? undefined : type"
    :disabled="!isLink && disabled ? true : undefined"
    :aria-disabled="inactive && (isLink || loading) ? 'true' : undefined"
    :aria-busy="loading ? 'true' : undefined"
    @click="onClick"
  >
    <span v-if="loading" class="ui-btn__icon ui-btn__spinner"><IconLoader :size="20" /></span>
    <span v-else-if="$slots.iconLeft" class="ui-btn__icon"><slot name="iconLeft" /></span>
    <span class="ui-btn__label"><slot /></span>
    <span v-if="$slots.iconRight" class="ui-btn__icon"><slot name="iconRight" /></span>
  </component>
</template>

<style scoped>
.ui-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-2);
  min-height: var(--control-h);
  min-width: var(--control-h);
  padding: 0 var(--space-6);
  border: 1px solid transparent;
  border-radius: var(--control-radius);
  font: inherit;
  font-weight: 600;
  line-height: var(--leading-sm);
  text-decoration: none;
  cursor: pointer;
  transition:
    background-color var(--dur-base) var(--ease-standard),
    border-color var(--dur-base) var(--ease-standard),
    color var(--dur-base) var(--ease-standard);
}
.ui-btn--sm {
  min-height: var(--control-h-sm);
  min-width: var(--control-h-sm);
  padding: 0 var(--space-4);
  font-size: var(--text-sm);
}
@media (pointer: coarse) {
  .ui-btn {
    min-height: var(--touch-min);
    min-width: var(--touch-min);
  }
}
.ui-btn:focus-visible {
  outline: var(--focus-ring-width) solid var(--ui-focus, var(--color-focus));
  outline-offset: var(--focus-ring-offset);
}

.ui-btn__icon {
  display: inline-flex;
  flex: none;
}
.ui-btn__spinner {
  animation: ui-spin 1s linear infinite;
}
@keyframes ui-spin {
  to {
    transform: rotate(360deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .ui-btn__spinner {
    animation: none;
  }
}

/* variants */
.ui-btn--primary {
  background: var(--color-accent);
  color: var(--color-on-accent);
}
.ui-btn--primary:hover:not(.is-disabled) {
  background: var(--color-accent-hover);
}
.ui-btn--primary:active:not(.is-disabled) {
  background: var(--color-accent-active);
}

.ui-btn--secondary {
  background: transparent;
  color: var(--color-primary);
  border-color: var(--color-primary);
}
.ui-btn--secondary:hover:not(.is-disabled) {
  background: var(--color-surface-2);
}
.ui-btn--secondary:active:not(.is-disabled) {
  background: var(--color-border);
}

.ui-btn--ghost {
  background: transparent;
  color: var(--ui-fg, var(--color-fg));
}
.ui-btn--ghost:hover:not(.is-disabled) {
  background: var(--ui-hover-bg, var(--color-surface-2));
}
.ui-btn--ghost:active:not(.is-disabled) {
  background: var(--ui-active-bg, var(--color-border));
}

.ui-btn--danger {
  background: var(--color-danger);
  color: var(--color-on-danger);
}
.ui-btn--danger:hover:not(.is-disabled),
.ui-btn--danger:active:not(.is-disabled) {
  background: var(--color-danger-fg);
}

/* disabled (loading keeps the variant look but ignores clicks) */
.ui-btn.is-disabled {
  background: var(--color-disabled-bg);
  color: var(--color-disabled-fg);
  border-color: transparent;
  cursor: not-allowed;
}
.ui-btn.is-loading:not(.is-disabled) {
  cursor: progress;
}
</style>
