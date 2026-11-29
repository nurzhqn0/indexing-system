import { ref, watch, onBeforeUnmount } from 'vue';

// True only after `source` has been true for `delay` ms (loaders for waits over ~300 ms, no flash for fast
// responses); false again as soon as `source` is false.
export function useDelayedFlag(source, delay = 300) {
  const flag = ref(false);
  let timer = null;
  watch(
    source,
    (on) => {
      clearTimeout(timer);
      if (!on) {
        flag.value = false;
        return;
      }
      timer = setTimeout(() => {
        flag.value = true;
      }, delay);
    },
    { immediate: true },
  );
  onBeforeUnmount(() => clearTimeout(timer));
  return flag;
}
