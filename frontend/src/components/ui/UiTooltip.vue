<script setup>
import { computed, onBeforeUnmount, ref, useId, watch } from 'vue';

defineProps({
  text: { type: String, required: true },
  align: { type: String, default: 'center' }, // start | center | end (pick start/end near viewport edges)
});
const id = `tip-${useId()}`;
const hovered = ref(false);
const focused = ref(false);
const dismissed = ref(false); // Esc hides it until the pointer/focus leaves
const open = computed(() => (hovered.value || focused.value) && !dismissed.value);

// Esc works while hovering even when focus is elsewhere (WCAG 1.4.13). Capture phase so a tooltip
// that is visible consumes the Esc (a surrounding modal stays open); a hidden one does not.
function onDocKeydown(e) {
  if (e.key !== 'Escape' || !open.value) return;
  dismissed.value = true;
  e.stopPropagation();
}
const active = computed(() => hovered.value || focused.value);
watch(active, (on) => {
  if (on) document.addEventListener('keydown', onDocKeydown, true);
  else document.removeEventListener('keydown', onDocKeydown, true);
});
onBeforeUnmount(() => document.removeEventListener('keydown', onDocKeydown, true));

function onFocusin(e) {
  // only keyboard-style focus opens it, so a mouse click does not pin it open
  try {
    focused.value = e.target.matches(':focus-visible');
  } catch {
    focused.value = true;
  }
}
function onLeave() {
  hovered.value = false;
  if (!focused.value) dismissed.value = false;
}
function onFocusout() {
  focused.value = false;
  if (!hovered.value) dismissed.value = false;
}
</script>

<template>
  <!-- The trigger must be focusable; it gets aria-describedby from the scoped slot. -->
  <span
    class="ui-tip"
    :class="{ 'is-open': open }"
    @mouseenter="hovered = true"
    @mouseleave="onLeave"
    @focusin="onFocusin"
    @focusout="onFocusout"
  >
    <slot :describedby="id" />
    <span :id="id" class="ui-tip__bubble" :class="`is-${align}`" role="tooltip">{{ text }}</span>
  </span>
</template>

<style scoped>
.ui-tip {
  position: relative;
  display: inline-flex;
}
.ui-tip__bubble {
  position: absolute;
  bottom: 100%;
  z-index: var(--z-dropdown);
  width: max-content;
  max-width: min(20rem, calc(100vw - 2 * var(--space-4)));
  margin-bottom: var(--space-1);
  padding: var(--space-1) var(--space-3);
  background: var(--color-fg);
  color: var(--color-bg);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-2);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  font-weight: 500;
  opacity: 0;
  visibility: hidden;
  transition:
    opacity var(--dur-fast) var(--ease-standard),
    visibility var(--dur-fast) var(--ease-standard);
}
.ui-tip__bubble.is-center {
  left: 50%;
  text-align: center;
  translate: -50% 0;
}
.ui-tip__bubble.is-start {
  left: 0;
}
.ui-tip__bubble.is-end {
  right: 0;
  text-align: right;
}
/* invisible bridge so the pointer can travel onto the bubble (WCAG 1.4.13 hoverable) */
.ui-tip__bubble::after {
  content: '';
  position: absolute;
  top: 100%;
  right: 0;
  left: 0;
  height: var(--space-2);
}
.ui-tip.is-open .ui-tip__bubble {
  opacity: 1;
  visibility: visible;
}
</style>
