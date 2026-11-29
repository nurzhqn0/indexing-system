<script setup>
import { computed } from 'vue';
import { IconCheck, IconAlertTriangle, IconLoader } from '../icons/index.js';

const props = defineProps({
  t: { type: Object, required: true },
  health: { type: Object, default: null }, // /health payload when connected
  apiConnected: { type: Boolean, default: null },
});

// counts come from /health only; without it the sentence is omitted
const counts = computed(() => {
  const h = props.health;
  if (!h || h.journals == null || h.articles == null) return '';
  return props.t.footerCounts.replace('{journals}', h.journals).replace('{articles}', h.articles);
});

// null = health check pending: neutral "Checking" (never a false "Offline" flash)
const apiIcon = computed(() => (props.apiConnected === null ? IconLoader : props.apiConnected ? IconCheck : IconAlertTriangle));
const apiText = computed(() => (props.apiConnected === null ? props.t.apiChecking : props.apiConnected ? props.t.apiOnline : props.t.apiOffline));
</script>

<template>
  <footer class="app-footer">
    <div class="app-footer__inner">
      <p class="app-footer__line">{{ t.footerProject }}</p>
      <p class="app-footer__line">{{ t.footerSources }}</p>
      <p v-if="counts" class="app-footer__line">{{ counts }}</p>
      <p class="app-footer__line app-footer__api">
        <component :is="apiIcon" :size="16" />
        <span>{{ apiText }}</span>
      </p>
    </div>
  </footer>
</template>

<style scoped>
.app-footer {
  margin-top: var(--space-10);
  background: var(--color-surface);
  border-top: 1px solid var(--color-border);
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.app-footer__inner {
  max-width: var(--container-max);
  margin: 0 auto;
  padding: var(--space-6) var(--space-4);
}
.app-footer__line {
  margin: 0 0 var(--space-1);
}
.app-footer__api {
  display: flex;
  align-items: center;
  gap: var(--space-1);
}
</style>
