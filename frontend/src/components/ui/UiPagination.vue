<script setup>
import { computed } from 'vue';
import { pageWindow, ELLIPSIS } from '../../utils/pagination.js';
import IconChevronLeft from '../icons/IconChevronLeft.vue';
import IconChevronRight from '../icons/IconChevronRight.vue';

const props = defineProps({
  page: { type: Number, required: true },
  pages: { type: Number, required: true },
  label: { type: String, required: true }, // aria-label of the nav landmark
  prevLabel: { type: String, required: true },
  nextLabel: { type: String, required: true },
  pageLabel: { type: String, default: '' }, // prefix of a page button's name, e.g. "Page"
  ofLabel: { type: String, required: true }, // "of", for the compact "Page 5 of 20" reading
  siblings: { type: Number, default: 1 },
});
const emit = defineEmits(['update:page']);
const items = computed(() => pageWindow(props.page, props.pages, props.siblings));
const atStart = computed(() => props.page <= 1);
const atEnd = computed(() => props.page >= props.pages);

function go(p) {
  if (p >= 1 && p <= props.pages && p !== props.page) emit('update:page', p);
}
</script>

<template>
  <nav v-if="pages > 1" class="ui-pager" :aria-label="label">
    <ul class="ui-pager__list">
      <li>
        <!-- aria-disabled (not disabled) keeps keyboard focus where it is -->
        <button
          type="button"
          class="ui-pager__btn"
          :aria-label="prevLabel"
          :aria-disabled="atStart ? 'true' : undefined"
          @click="go(page - 1)"
        >
          <IconChevronLeft :size="20" />
        </button>
      </li>
      <li v-for="(it, i) in items" :key="`${it}-${i}`" class="ui-pager__num">
        <span v-if="it === ELLIPSIS" class="ui-pager__gap" aria-hidden="true">{{ it }}</span>
        <button
          v-else
          type="button"
          class="ui-pager__btn"
          :class="{ 'is-current': it === page }"
          :aria-label="pageLabel ? `${pageLabel} ${it}` : undefined"
          :aria-current="it === page ? 'page' : undefined"
          @click="go(it)"
        >
          {{ it }}
        </button>
      </li>
      <!-- narrow screens: "n / N" instead of the page numbers (they would wrap) -->
      <li class="ui-pager__compact" aria-current="page">
        <span class="ui-pager__sr">{{ pageLabel }} {{ page }} {{ ofLabel }} {{ pages }}</span>
        <span aria-hidden="true">{{ page }} / {{ pages }}</span>
      </li>
      <li>
        <button
          type="button"
          class="ui-pager__btn"
          :aria-label="nextLabel"
          :aria-disabled="atEnd ? 'true' : undefined"
          @click="go(page + 1)"
        >
          <IconChevronRight :size="20" />
        </button>
      </li>
    </ul>
  </nav>
</template>

<style scoped>
.ui-pager__list {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: var(--space-1);
  margin: 0;
  padding: 0;
  list-style: none;
}
.ui-pager__btn,
.ui-pager__gap {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: var(--control-h);
  min-height: var(--control-h);
  padding: 0 var(--space-2);
  font: inherit;
  font-variant-numeric: tabular-nums;
}
.ui-pager__btn {
  background: transparent;
  color: var(--color-fg);
  border: 1px solid transparent;
  border-radius: var(--control-radius);
  font-weight: 600;
  cursor: pointer;
  transition: background-color var(--dur-base) var(--ease-standard);
}
@media (pointer: coarse) {
  .ui-pager__btn,
  .ui-pager__gap {
    min-width: var(--touch-min);
    min-height: var(--touch-min);
  }
}
.ui-pager__btn:hover:not([aria-disabled='true']):not(.is-current) {
  background: var(--color-surface-2);
}
.ui-pager__btn.is-current {
  background: var(--color-primary);
  color: var(--color-on-primary);
  cursor: default;
}
.ui-pager__btn[aria-disabled='true'] {
  color: var(--color-disabled-fg);
  cursor: not-allowed;
}
.ui-pager__btn:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
.ui-pager__gap {
  color: var(--color-fg-muted);
}
.ui-pager__sr {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
.ui-pager__compact {
  display: none;
  align-items: center;
  justify-content: center;
  min-width: calc(var(--space-9) + var(--space-6));
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
@media (max-width: 40rem) {
  .ui-pager__list {
    flex-wrap: nowrap;
  }
  .ui-pager__num {
    display: none;
  }
  .ui-pager__compact {
    display: inline-flex;
  }
}
</style>
