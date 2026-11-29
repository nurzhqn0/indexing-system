<script setup>
import { UiSkeleton } from '../ui/index.js';

defineProps({
  t: { type: Object, required: true },
  count: { type: Number, default: 5 },
});
</script>

<template>
  <div class="rs" aria-busy="true">
    <span class="visually-hidden" role="status">{{ t.resLoading }}</span>
    <div v-for="n in count" :key="n" class="rs__card">
      <UiSkeleton height="1.5rem" width="70%" />
      <UiSkeleton :lines="2" />
    </div>
  </div>
</template>

<style scoped>
.rs {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.rs__card {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--card-padding);
  background: var(--color-surface);
  border: var(--card-border);
  border-radius: var(--card-radius);
}
</style>
