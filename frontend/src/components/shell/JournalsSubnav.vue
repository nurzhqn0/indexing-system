<script setup>
import { buildHash } from '../../utils/hashRoute.js';

defineProps({
  t: { type: Object, required: true },
  current: { type: String, required: true }, // journals | status | stats
  queries: { type: Object, default: () => ({}) }, // last query per sub page, so switching back keeps results
});
const links = [
  { name: 'journals', key: 'searchTab' },
  { name: 'status', key: 'statusTab' },
  { name: 'stats', key: 'registryTab' },
];
</script>

<template>
  <nav class="subnav" :aria-label="t.subLabel">
    <a
      v-for="l in links"
      :key="l.name"
      class="subnav__link"
      :href="buildHash(l.name, {}, queries[l.name])"
      :aria-current="current === l.name ? 'page' : undefined"
    >{{ t[l.key] }}</a>
  </nav>
</template>

<style scoped>
.subnav {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1);
  margin-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}
.subnav__link {
  display: inline-flex;
  align-items: center;
  min-height: var(--control-h);
  padding: 0 var(--space-4);
  border-bottom: var(--space-1) solid transparent;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-weight: 600;
  text-decoration: none;
  transition: color var(--dur-fast) var(--ease-standard);
}
.subnav__link:hover {
  color: var(--color-fg);
}
.subnav__link[aria-current='page'] {
  color: var(--color-fg);
  border-bottom-color: var(--color-primary);
}
/* narrow screens: three equal columns, labels may wrap, so the bar never breaks into two rows */
@media (max-width: 39.99rem) {
  .subnav {
    flex-wrap: nowrap;
    gap: 0;
  }
  .subnav__link {
    flex: 1 1 0;
    justify-content: center;
    padding: var(--space-2);
    text-align: center;
    line-height: var(--leading-sm);
  }
}
@media (pointer: coarse) {
  .subnav__link {
    min-height: var(--touch-min);
  }
}
</style>
