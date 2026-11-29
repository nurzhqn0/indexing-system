import { ref, onMounted, onBeforeUnmount } from 'vue';

// Reactive matchMedia (false where it is unavailable, e.g. in tests).
export function useMediaQuery(query) {
  const mq = typeof window !== 'undefined' && window.matchMedia ? window.matchMedia(query) : null;
  const matches = ref(mq ? mq.matches : false);
  const update = () => {
    matches.value = mq.matches;
  };
  onMounted(() => mq && mq.addEventListener('change', update));
  onBeforeUnmount(() => mq && mq.removeEventListener('change', update));
  return matches;
}
