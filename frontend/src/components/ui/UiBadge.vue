<script setup>
import { TONE_ICON } from './tones.js';

const props = defineProps({
  tone: { type: String, default: 'neutral' }, // neutral | info | success | warning | danger
});
const defaultIcon = () => TONE_ICON[props.tone] || null;
</script>

<template>
  <span class="ui-badge" :class="`ui-badge--${tone}`">
    <span v-if="$slots.icon || defaultIcon()" class="ui-badge__icon">
      <slot name="icon"><component :is="defaultIcon()" :size="16" /></slot>
    </span>
    <span><slot /></span>
  </span>
</template>

<style scoped>
.ui-badge {
  --tone-bg: var(--color-surface-2);
  --tone-fg: var(--color-fg-muted);
  --tone-line: var(--color-border);
  --tone-icon: var(--color-fg-muted);
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-height: var(--badge-h);
  padding: 0 var(--space-2);
  background: var(--tone-bg);
  color: var(--tone-fg);
  border: 1px solid var(--tone-line);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  line-height: var(--leading-xs);
  font-weight: 600;
  white-space: nowrap;
}
.ui-badge__icon {
  flex: none;
  display: inline-flex;
  color: var(--tone-icon);
}
.ui-badge--info {
  --tone-bg: var(--color-surface);
  --tone-fg: var(--color-fg);
  --tone-line: var(--color-link);
  --tone-icon: var(--color-link);
}
.ui-badge--success {
  --tone-bg: var(--color-success-bg);
  --tone-fg: var(--color-success-fg);
  --tone-line: var(--color-success);
  --tone-icon: var(--color-success);
}
.ui-badge--warning {
  --tone-bg: var(--color-warning-bg);
  --tone-fg: var(--color-warning-fg);
  --tone-line: var(--color-warning);
  --tone-icon: var(--color-warning);
}
.ui-badge--danger {
  --tone-bg: var(--color-danger-bg);
  --tone-fg: var(--color-danger-fg);
  --tone-line: var(--color-danger);
  --tone-icon: var(--color-danger);
}
</style>
