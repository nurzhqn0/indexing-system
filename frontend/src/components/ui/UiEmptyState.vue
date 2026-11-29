<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  as: { type: String, default: 'h3' }, // heading level of the title
});
</script>

<template>
  <div class="ui-empty">
    <div v-if="$slots.icon" class="ui-empty__icon"><slot name="icon" /></div>
    <component :is="as" class="ui-empty__title">{{ title }}</component>
    <p v-if="description" class="ui-empty__desc">{{ description }}</p>
    <div v-if="$slots.action" class="ui-empty__action"><slot name="action" /></div>
  </div>
</template>

<style scoped>
.ui-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-9) var(--space-4);
  text-align: center;
  color: var(--color-fg);
}
.ui-empty__icon {
  display: inline-flex;
  color: var(--color-fg-muted);
}
.ui-empty__title {
  margin: 0;
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
  font-weight: 600;
}
.ui-empty__desc {
  margin: 0;
  max-width: var(--reading-max);
  color: var(--color-fg-muted);
}
.ui-empty__action {
  margin-top: var(--space-2);
}
</style>
