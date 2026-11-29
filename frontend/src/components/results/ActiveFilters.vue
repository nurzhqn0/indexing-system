<script setup>
import { UiChip, UiButton } from '../ui/index.js';

defineProps({
  t: { type: Object, required: true },
  filters: { type: Array, required: true }, // [{ id, label }]
});
defineEmits(['remove', 'clear']);
</script>

<template>
  <div v-if="filters.length" class="af" role="group" :aria-label="t.resActiveFilters">
    <UiChip
      v-for="f in filters"
      :key="f.id"
      removable
      :remove-label="t.resRemoveFilter.replace('{name}', f.label)"
      @remove="$emit('remove', f.id)"
    >{{ f.label }}</UiChip>
    <UiButton variant="ghost" size="sm" @click="$emit('clear')">{{ t.resClearAll }}</UiButton>
  </div>
</template>

<style scoped>
.af {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2);
}
</style>
