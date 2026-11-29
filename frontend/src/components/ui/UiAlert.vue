<script setup>
import { computed } from 'vue';
import { TONE_ICON } from './tones.js';

const props = defineProps({
  tone: { type: String, default: 'info' }, // info | success | warning | danger
  title: { type: String, default: '' },
});
const icon = computed(() => TONE_ICON[props.tone] || TONE_ICON.info);
// danger interrupts; the rest are polite status messages
const role = computed(() => (props.tone === 'danger' ? 'alert' : 'status'));
</script>

<template>
  <div class="ui-alert" :class="`ui-alert--${tone}`" :role="role">
    <span class="ui-alert__icon"><component :is="icon" :size="20" /></span>
    <div class="ui-alert__body">
      <p v-if="title" class="ui-alert__title">{{ title }}</p>
      <div class="ui-alert__text"><slot /></div>
    </div>
    <div v-if="$slots.retry" class="ui-alert__retry"><slot name="retry" /></div>
  </div>
</template>

<style scoped>
.ui-alert {
  --tone-bg: var(--color-surface);
  --tone-fg: var(--color-fg);
  --tone-line: var(--color-link);
  --tone-icon: var(--color-link);
  display: flex;
  align-items: flex-start;
  gap: var(--space-3);
  padding: var(--space-4);
  background: var(--tone-bg);
  color: var(--tone-fg);
  border: 1px solid var(--tone-line);
  border-radius: var(--control-radius);
}
.ui-alert--success {
  --tone-bg: var(--color-success-bg);
  --tone-fg: var(--color-success-fg);
  --tone-line: var(--color-success);
  --tone-icon: var(--color-success);
}
.ui-alert--warning {
  --tone-bg: var(--color-warning-bg);
  --tone-fg: var(--color-warning-fg);
  --tone-line: var(--color-warning);
  --tone-icon: var(--color-warning);
}
.ui-alert--danger {
  --tone-bg: var(--color-danger-bg);
  --tone-fg: var(--color-danger-fg);
  --tone-line: var(--color-danger);
  --tone-icon: var(--color-danger);
}
.ui-alert__icon {
  display: inline-flex;
  flex: none;
  color: var(--tone-icon);
}
.ui-alert__body {
  flex: 1;
  min-width: 0;
}
.ui-alert__title {
  margin: 0;
  font-weight: 600;
}
.ui-alert__text {
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ui-alert__retry {
  flex: none;
}
</style>
