<script setup>
defineProps({
  lines: { type: Number, default: 0 }, // > 0: text lines; 0: one block
  width: { type: String, default: '100%' },
  height: { type: String, default: '' }, // block height, any CSS length
});
</script>

<template>
  <div class="ui-skel" aria-hidden="true">
    <template v-if="lines > 0">
      <span v-for="n in lines" :key="n" class="ui-skel__bar ui-skel__line" :class="{ 'is-last': n === lines && lines > 1 }" />
    </template>
    <span v-else class="ui-skel__bar ui-skel__block" :style="{ width, height: height || undefined }" />
  </div>
</template>

<style scoped>
.ui-skel {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}
.ui-skel__bar {
  display: block;
  background: linear-gradient(90deg, var(--color-surface-2) 0%, var(--color-border) 50%, var(--color-surface-2) 100%);
  background-size: 200% 100%;
  border-radius: var(--radius-sm);
  animation: ui-shimmer 1.6s ease-in-out infinite;
}
.ui-skel__line {
  height: var(--space-3);
}
.ui-skel__line.is-last {
  width: 60%;
}
.ui-skel__block {
  min-height: var(--space-6);
  border-radius: var(--radius-md);
}
@keyframes ui-shimmer {
  from {
    background-position: 100% 0;
  }
  to {
    background-position: -100% 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .ui-skel__bar {
    animation: none;
    background: var(--color-surface-2);
  }
}
</style>
