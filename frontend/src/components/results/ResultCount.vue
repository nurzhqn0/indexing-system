<script setup>
import { computed } from 'vue';
import { UiLiveRegion } from '../ui/index.js';

const props = defineProps({
  t: { type: Object, required: true },
  count: { type: Number, default: null }, // null while loading: nothing is shown or announced
  ms: { type: Number, default: null },
  announceKey: { type: Number, default: 0 }, // bump it for every new result set so an identical count is announced again
});
const text = computed(() => (props.count === null ? '' : props.t.resCount.replace('{count}', props.count)));
</script>

<template>
  <p class="count">
    <span>{{ text }}</span>
    <span v-if="count !== null && ms !== null && ms >= 1" class="count__ms">{{ t.resTime.replace('{ms}', ms) }}</span>
    <UiLiveRegion :message="text" :announce-key="announceKey" />
  </p>
</template>

<style scoped>
.count {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--space-1) var(--space-3);
  min-height: var(--leading-base);
  margin: 0;
  font-weight: 600;
}
.count__ms {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-weight: 400;
}
</style>
