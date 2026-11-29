<script setup>
defineProps({
  as: { type: String, default: 'div' }, // article | section | div
  interactive: { type: Boolean, default: false },
});
</script>

<template>
  <component :is="as" class="ui-card" :class="{ 'is-interactive': interactive }">
    <header v-if="$slots.header" class="ui-card__header"><slot name="header" /></header>
    <div class="ui-card__body"><slot /></div>
    <!-- stretched link: the anchor's ::after covers the whole card -->
    <div v-if="$slots.link" class="ui-card__link"><slot name="link" /></div>
    <footer v-if="$slots.footer" class="ui-card__footer"><slot name="footer" /></footer>
  </component>
</template>

<style scoped>
.ui-card {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  padding: var(--card-padding);
  background: var(--color-surface);
  color: var(--color-fg);
  border: var(--card-border);
  border-radius: var(--card-radius);
  box-shadow: var(--shadow-1);
}
.ui-card__footer {
  padding-top: var(--space-3);
  border-top: 1px solid var(--color-border);
}
.ui-card.is-interactive {
  transition:
    border-color var(--dur-base) var(--ease-standard),
    box-shadow var(--dur-base) var(--ease-standard);
}
.ui-card.is-interactive:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-2);
}
.ui-card__link :deep(a)::after {
  content: '';
  position: absolute;
  inset: 0;
  border-radius: var(--card-radius);
}
/* the ring goes around the whole card; the link keeps its own ring where :has() is unsupported */
.ui-card.is-interactive:has(.ui-card__link :focus-visible) {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
.ui-card__link :deep(a:focus-visible) {
  outline: none;
}
@supports not selector(:has(*)) {
  .ui-card__link :deep(a:focus-visible) {
    outline: var(--focus-ring);
    outline-offset: var(--focus-ring-offset);
  }
}
/* every other interactive control (header, body, footer) stays above the stretched link */
.ui-card.is-interactive > :not(.ui-card__link) :deep(:is(a, button, input, select, textarea, summary, [tabindex])) {
  position: relative;
  z-index: var(--z-raised);
}
</style>
