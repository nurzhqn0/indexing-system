<script setup>
import SkipLink from './SkipLink.vue';
import AppHeader from './AppHeader.vue';
import AppFooter from './AppFooter.vue';

defineProps({
  t: { type: Object, required: true },
  route: { type: Object, required: true },
  lang: { type: String, required: true },
  apiConnected: { type: Boolean, default: null },
  health: { type: Object, default: null },
});
defineEmits(['update:lang', 'search']);
</script>

<template>
  <div class="app-shell">
  <SkipLink :label="t.skipLink" />
  <AppHeader
    :t="t"
    :route="route"
    :lang="lang"
    :api-connected="apiConnected"
    @update:lang="$emit('update:lang', $event)"
    @search="$emit('search', $event)"
  />
  <main id="main" class="app-main" tabindex="-1">
    <slot />
  </main>
  <AppFooter :t="t" :health="health" :api-connected="apiConnected" />
  </div>
</template>

<style scoped>
.app-shell {
  display: flex;
  flex-direction: column;
  min-height: 100dvh;
}
.app-main {
  flex: 1;
  width: 100%;
  max-width: var(--container-max);
  margin: 0 auto;
  padding: var(--space-6) var(--space-4) 0;
}
.app-main:focus {
  outline: none;
}
</style>
