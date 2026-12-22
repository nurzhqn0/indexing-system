<script setup>
import { nextTick, onBeforeUnmount, ref, useId, watch } from 'vue';
import { getFocusable, trapTab } from '../../utils/focusTrap.js';
import IconX from '../icons/IconX.vue';

const props = defineProps({
  open: { type: Boolean, default: false }, // use as v-model:open
  title: { type: String, required: true },
  closeLabel: { type: String, required: true }, // accessible name of the close button
  placement: { type: String, default: 'center' }, // center | bottom (bottom sheet)
});
const emit = defineEmits(['update:open']);

const titleId = `modal-title-${useId()}`;
const dialog = ref(null);
let opener = null;
let pressedOnOverlay = false;
let prevOverflow = null;
let prevPadding = '';

function close() {
  emit('update:open', false);
}
function lockScroll() {
  if (prevOverflow !== null) return;
  prevOverflow = document.body.style.overflow;
  prevPadding = document.body.style.paddingRight;
  const bar = window.innerWidth - document.documentElement.clientWidth; // scrollbar width
  document.body.style.overflow = 'hidden';
  if (bar > 0) {
    const current = parseFloat(getComputedStyle(document.body).paddingRight) || 0;
    document.body.style.paddingRight = `${current + bar}px`;
  }
}
function unlockScroll() {
  if (prevOverflow === null) return;
  document.body.style.overflow = prevOverflow;
  document.body.style.paddingRight = prevPadding;
  prevOverflow = null;
}
function onKeydown(e) {
  if (e.key === 'Escape') {
    e.stopPropagation();
    close();
    return;
  }
  trapTab(e, dialog.value);
}
function onOverlayClick() {
  if (pressedOnOverlay) close();
  pressedOnOverlay = false;
}

watch(
  () => props.open,
  async (isOpen) => {
    if (isOpen) {
      opener = document.activeElement;
      lockScroll();
      await nextTick();
      // first control in the body; else the close button (never a footer button)
      const body = dialog.value.querySelector('.ui-modal__body');
      const target = (body && getFocusable(body)[0]) || dialog.value.querySelector('.ui-modal__close');
      (target || dialog.value).focus();
    } else {
      unlockScroll();
      const el = opener;
      opener = null;
      await nextTick();
      if (el && el.isConnected) el.focus();
    }
  },
  { immediate: true },
);
onBeforeUnmount(unlockScroll);
</script>

<template>
  <Teleport to="body">
    <Transition name="ui-modal">
      <div
        v-if="open"
        class="ui-modal-overlay"
        :class="`is-${placement}`"
        @mousedown.self="pressedOnOverlay = true"
        @click.self="onOverlayClick"
      >
        <div
          ref="dialog"
          class="ui-modal"
          role="dialog"
          aria-modal="true"
          :aria-labelledby="titleId"
          tabindex="-1"
          @keydown="onKeydown"
        >
          <header class="ui-modal__header">
            <h2 :id="titleId" class="ui-modal__title">{{ title }}</h2>
            <button type="button" class="ui-modal__close" :aria-label="closeLabel" @click="close">
              <IconX :size="20" />
            </button>
          </header>
          <div class="ui-modal__body"><slot /></div>
          <footer v-if="$slots.footer" class="ui-modal__footer"><slot name="footer" /></footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<style scoped>
.ui-modal-overlay {
  position: fixed;
  inset: 0;
  z-index: var(--z-modal);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-4);
  background: var(--color-overlay);
  overscroll-behavior: contain;
}
.ui-modal-overlay.is-bottom {
  align-items: flex-end;
  padding: 0;
}
.ui-modal {
  display: flex;
  flex-direction: column;
  width: 100%;
  max-width: 35rem;
  max-height: calc(100dvh - var(--space-8));
  background: var(--color-surface);
  color: var(--color-fg);
  border-radius: var(--card-radius);
  box-shadow: var(--shadow-3);
}
.is-bottom .ui-modal {
  max-width: none;
  max-height: 85dvh;
  border-radius: var(--card-radius) var(--card-radius) 0 0;
}
.ui-modal:focus-visible {
  outline: var(--focus-ring);
  outline-offset: calc(var(--focus-ring-offset) * -1);
}
.ui-modal__header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-3);
  padding: var(--space-5) var(--space-6) var(--space-2);
}
.ui-modal__title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
  font-weight: 600;
}
.ui-modal__close {
  display: inline-flex;
  flex: none;
  align-items: center;
  justify-content: center;
  width: var(--control-h-sm);
  height: var(--control-h-sm);
  padding: 0;
  background: transparent;
  color: var(--color-fg-muted);
  border: 0;
  border-radius: var(--radius-full);
  cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-standard);
}
.ui-modal__close:hover {
  background: var(--color-surface-2);
  color: var(--color-fg);
}
.ui-modal__close:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 0;
}
@media (pointer: coarse) {
  .ui-modal__close {
    width: var(--touch-min);
    height: var(--touch-min);
  }
}
.ui-modal__body {
  flex: 1;
  padding: var(--space-1) var(--space-6) var(--space-5); /* room for the first control's focus ring */
  overflow-y: auto;
}
.ui-modal__footer {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--space-2);
  padding: var(--space-4) var(--space-6);
  border-top: 1px solid var(--color-border);
}

.ui-modal-enter-active,
.ui-modal-leave-active {
  transition: opacity var(--dur-base) var(--ease-standard);
}
.ui-modal-enter-active .ui-modal,
.ui-modal-leave-active .ui-modal {
  transition: translate var(--dur-base) var(--ease-out);
}
.ui-modal-enter-from,
.ui-modal-leave-to {
  opacity: 0;
}
.ui-modal-enter-from .ui-modal,
.ui-modal-leave-to .ui-modal {
  translate: 0 var(--space-4);
}
.is-bottom.ui-modal-enter-from .ui-modal,
.is-bottom.ui-modal-leave-to .ui-modal {
  translate: 0 100%;
}
</style>
