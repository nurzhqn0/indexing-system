<script setup>
import { computed } from 'vue';
import { splitHighlight } from '../../utils/highlight.js';

const props = defineProps({
  text: { type: String, default: '' },
  terms: { type: Array, default: () => [] },
});
const segments = computed(() => splitHighlight(props.text, props.terms));
</script>

<template>
  <template v-for="(s, i) in segments" :key="i"><mark v-if="s.hit" class="ui-mark">{{ s.text }}</mark><template v-else>{{ s.text }}</template></template>
</template>

<style scoped>
.ui-mark {
  padding: 0 calc(var(--space-1) / 2);
  background: var(--color-warning-bg);
  color: var(--color-warning-fg);
  border-bottom: 1px solid var(--color-warning);
  border-radius: var(--radius-sm);
}
</style>
