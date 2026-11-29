<script setup>
import { markerSources } from '../../utils/askAnswer.js';

defineProps({
  parts: { type: Array, required: true }, // from answerBlocks
  byN: { type: Object, required: true },
  label: { type: Function, required: true }, // n -> accessible name of the marker
});
const emit = defineEmits(['active']); // source number under hover/focus, 0 when none
</script>

<template>
  <template v-for="(part, j) in parts" :key="j">
    <strong v-if="part.type === 'bold'">{{ part.text }}</strong>
    <span v-else-if="part.type === 'text'">{{ part.text }}</span>
    <template v-else>
      <a
        v-for="s in markerSources(part.nums, byN)"
        :key="s.n"
        class="ap-cite"
        :href="`#/article/${s.article_id}`"
        :aria-label="label(s.n)"
        @mouseenter="emit('active', s.n)"
        @mouseleave="emit('active', 0)"
        @focus="emit('active', s.n)"
        @blur="emit('active', 0)"
      >[{{ s.n }}]</a>
    </template>
  </template>
</template>

<style scoped>
.ap-cite {
  position: relative;
  display: inline-block;
  margin-inline: 1px;
  padding: 0 3px;
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  font-weight: 600;
  text-align: center;
  border-radius: var(--radius-sm);
  background: var(--color-surface-2);
}
html.ds .ap-cite {
  text-decoration: none;
}
/* larger hit area (about 32px tall, 44px on touch) without changing the layout */
.ap-cite::after {
  content: '';
  position: absolute;
  inset: calc(var(--space-1) * -1.5) calc(var(--space-1) / -2);
}
@media (pointer: coarse) {
  .ap-cite::after {
    inset: calc(var(--space-3) * -1) calc(var(--space-1) * -1);
  }
}
.ap-cite:hover {
  background: var(--color-border);
}
</style>
