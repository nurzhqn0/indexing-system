<script setup>
defineProps({
  title: { type: String, required: true },
  lead: { type: String, default: '' },
});
</script>

<template>
  <header class="intro">
    <h1 id="page-title" class="intro__title" tabindex="-1">{{ title }}</h1>
    <p v-if="lead" class="intro__lead">{{ lead }}</p>
    <slot name="nav" />
  </header>
</template>

<style scoped>
.intro {
  margin-bottom: var(--space-5);
}
.intro__title {
  margin: 0 0 var(--space-2);
  font-size: var(--text-3xl);
  line-height: var(--leading-3xl);
}
.intro__title:focus {
  outline: none;
}
.intro__lead {
  max-width: var(--reading-max);
  margin: 0 0 var(--space-3);
  color: var(--color-fg-muted);
}
@media (max-width: 40rem) {
  .intro__title {
    font-size: var(--text-2xl);
    line-height: var(--leading-2xl);
  }
}
</style>
