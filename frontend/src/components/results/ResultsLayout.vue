<script setup>
import { ref, watch } from 'vue';
import { UiModal, UiButton } from '../ui/index.js';
import { IconFilter } from '../icons/index.js';
import { useMediaQuery } from '../../composables/useMediaQuery.js';
import PageIntro from './PageIntro.vue';

// Page header (h1 + nav), search block, active filters, toolbar (count + sort/view options) and a body made of
// the filter panel and the list. From 64rem the panel is a sticky sidebar (filters apply live); below it a
// "Filters" button opens the same panel in a bottom sheet with an Apply button.
const props = defineProps({
  t: { type: Object, required: true },
  title: { type: String, required: true },
  lead: { type: String, default: '' },
  hasFilters: { type: Boolean, default: false }, // render the filter panel at all
  filterCount: { type: Number, default: 0 }, // badge on the mobile button
});
const emit = defineEmits(['apply', 'sheet-open']);

const desktop = useMediaQuery('(min-width: 64rem)');
const sheet = ref(false);
watch(desktop, (d) => {
  if (d) sheet.value = false;
});
watch(sheet, (open) => {
  if (open) emit('sheet-open'); // the page resets its draft to the applied filters
});
function apply() {
  emit('apply');
  sheet.value = false;
}
</script>

<template>
  <div class="rl">
    <PageIntro :title="title" :lead="lead">
      <template #nav><slot name="nav" /></template>
    </PageIntro>

    <section class="rl__search"><slot name="search" /></section>
    <div v-if="$slots.active" class="rl__active"><slot name="active" /></div>

    <div class="rl__toolbar">
      <div class="rl__toolbar-start"><slot name="count" /></div>
      <div class="rl__toolbar-end">
        <UiButton v-if="hasFilters && !desktop" size="sm" class="rl__filter-btn" @click="sheet = true">
          <template #iconLeft><IconFilter :size="20" /></template>
          {{ t.resFilters }}
          <span v-if="filterCount" class="rl__badge">{{ filterCount }}</span>
        </UiButton>
        <slot name="toolbar" />
      </div>
    </div>

    <div class="rl__body" :class="{ 'has-sidebar': hasFilters && desktop }">
      <aside v-if="hasFilters && desktop" class="rl__filters" :aria-label="t.resFiltersTitle">
        <slot name="filters" :live="true" />
      </aside>
      <div class="rl__main"><slot /></div>
    </div>

    <UiModal
      v-if="hasFilters && !desktop"
      v-model:open="sheet"
      placement="bottom"
      :title="t.resFiltersTitle"
      :close-label="t.close"
    >
      <slot name="filters" :live="false" />
      <template #footer>
        <UiButton variant="primary" @click="apply">{{ t.resFiltersApply }}</UiButton>
      </template>
    </UiModal>
  </div>
</template>

<style scoped>
.rl {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.rl :deep(.intro) {
  margin-bottom: 0;
}
.rl__search {
  max-width: 56rem;
}
.rl__active:empty {
  display: none;
}
.rl__toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  padding-bottom: var(--space-3);
  border-bottom: 1px solid var(--color-border);
}
.rl__toolbar-end {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
}
.rl__badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: var(--space-5);
  height: var(--space-5);
  padding: 0 var(--space-1);
  background: var(--color-primary);
  color: var(--color-on-primary);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  line-height: var(--leading-xs);
}
.rl__body {
  display: block;
  min-width: 0;
}
.rl__body.has-sidebar {
  display: grid;
  grid-template-columns: var(--sidebar-w) minmax(0, 1fr);
  gap: var(--space-6);
  align-items: start;
}
.rl__main {
  min-width: 0;
}
.rl__filters {
  position: sticky;
  top: calc(var(--header-h, 4rem) + var(--space-4));
  max-height: calc(100dvh - var(--header-h, 4rem) - var(--space-8));
  padding: var(--space-4);
  overflow-y: auto;
  background: var(--color-surface);
  border: var(--card-border);
  border-radius: var(--card-radius);
}
</style>
