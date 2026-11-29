<script setup>
import { onBeforeUnmount, ref, watch } from 'vue';

const props = defineProps({
  message: { type: String, default: '' },
  delay: { type: Number, default: 400 }, // debounce so rapid updates do not spam screen readers
  announceKey: { type: [Number, String], default: 0 }, // change it to repeat an identical message
});
const shown = ref('');
let timer = null;
let gap = null;

// The region is emptied first so a repeated identical message is announced again.
watch(
  () => [props.message, props.announceKey],
  ([m]) => {
    clearTimeout(timer);
    clearTimeout(gap);
    timer = setTimeout(() => {
      shown.value = '';
      gap = setTimeout(() => {
        shown.value = m;
      }, 100);
    }, props.delay);
  },
  { immediate: true },
);
onBeforeUnmount(() => {
  clearTimeout(timer);
  clearTimeout(gap);
});
</script>

<template>
  <div class="ui-live" aria-live="polite" aria-atomic="true">{{ shown }}</div>
</template>

<style scoped>
.ui-live {
  position: absolute;
  width: 1px;
  height: 1px;
  margin: -1px;
  padding: 0;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
  border: 0;
}
</style>
