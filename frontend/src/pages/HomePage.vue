<script setup>
import { computed, ref } from 'vue';
import { buildHash } from '../utils/hashRoute.js';
import { SCOPE_DEFS, HOME_SCOPES, parseScope, buildTarget, scopeQuery } from '../utils/homeScopes.js';
import { HOME_EXAMPLES } from '../utils/demoInputs.js';
import { UiSegmented, UiField, UiSearchField, UiChip, UiCard, UiSkeleton } from '../components/ui/index.js';
import {
  IconFileText, IconBookOpen, IconUsers, IconSparkles, IconGlobe, IconMessageCircle, IconChevronRight,
} from '../components/icons/index.js';

const props = defineProps({
  t: { type: Object, required: true },
  query: { type: Object, default: () => ({}) }, // home route query: { scope? }
  uiLang: { type: String, default: 'en' },
  health: { type: Object, default: null }, // /health payload when connected
  apiConnected: { type: Boolean, default: null }, // null while the health check is pending
});
const emit = defineEmits(['navigate']);

const ICONS = { articles: IconFileText, journals: IconBookOpen, authors: IconUsers, ask: IconSparkles };

const scope = computed({
  get: () => parseScope(props.query.scope),
  set: (v) => emit('navigate', 'home', {}, scopeQuery(v)), // the scope lives in the URL: #/?scope=authors
});
const def = computed(() => SCOPE_DEFS[scope.value]);
const options = computed(() => HOME_SCOPES.map((s) => ({ value: s, label: props.t[SCOPE_DEFS[s].tab], icon: ICONS[s] })));
const examples = computed(() => (HOME_EXAMPLES[props.uiLang] || HOME_EXAMPLES.en)[scope.value]);

const text = ref('');
function submit(value = text.value) {
  const { name, params, query } = buildTarget(scope.value, value);
  emit('navigate', name, params, query);
}
// Ask AI only prefills the next page (its own Ask button runs the question); the others search at once.
function useExample(ex) {
  text.value = ex;
  if (scope.value !== 'ask') submit(ex);
}

// Counts: from /health only, never invented. null = pending, false = offline.
const fmt = computed(() => new Intl.NumberFormat(props.uiLang));
const stats = computed(() => {
  const h = props.health;
  if (props.apiConnected !== true || !h) return null;
  const list = [
    { key: 'journals', label: props.t.homeStatJournals, n: h.journals },
    { key: 'articles', label: props.t.homeStatArticles, n: h.articles },
    { key: 'authors', label: props.t.homeStatAuthors, n: h.author_variants },
  ];
  return list.every((s) => Number.isFinite(s.n)) ? list.map((s) => ({ ...s, value: fmt.value.format(s.n) })) : null;
});

const cards = [
  { key: '1', icon: IconGlobe, route: 'articles' },
  { key: '2', icon: IconUsers, route: 'authors' },
  { key: '3', icon: IconMessageCircle, route: 'ask' },
];
</script>

<template>
  <div class="home">
    <section class="home__hero" aria-labelledby="page-title">
      <h1 id="page-title" class="home__title" tabindex="-1">{{ t.homeTitle }}</h1>
      <p class="home__subtitle">{{ t.homeSubtitle }}</p>

      <div class="home__search">
        <UiSegmented v-model="scope" fill :options="options" :label="t.homeScopeLabel" />
        <UiField v-slot="bind" :label="t[def.label]" :hint="scope === 'ask' ? t.homeAskHint : ''">
          <UiSearchField
            v-bind="bind"
            v-model="text"
            :multiline="scope === 'ask'"
            :rows="3"
            :placeholder="t[def.placeholder]"
            :clear-label="t.clearBtn"
            :submit-label="t[def.submit]"
            @submit="submit"
          >
            <template v-if="scope === 'ask'" #submit-icon><IconSparkles :size="20" /></template>
          </UiSearchField>
        </UiField>
        <p class="home__langhint">{{ t.homeLangHint }}</p>
        <div class="home__examples">
          <span class="home__examples-label">{{ t.homeExamples }}</span>
          <ul class="home__chips">
            <li v-for="ex in examples" :key="ex">
              <UiChip button @click="useExample(ex)">{{ ex }}</UiChip>
            </li>
          </ul>
        </div>
      </div>
    </section>

    <section class="home__stats" :aria-label="t.homeStatsLabel" :aria-busy="apiConnected === null ? 'true' : 'false'">
      <dl v-if="stats" class="home__stat-list">
        <div v-for="s in stats" :key="s.key" class="home__stat">
          <dt class="home__stat-label">{{ s.label }}</dt>
          <dd class="home__stat-n">{{ s.value }}</dd>
        </div>
      </dl>
      <div v-else-if="apiConnected === null" class="home__stat-list">
        <UiSkeleton v-for="n in 3" :key="n" height="3rem" />
      </div>
      <p v-else class="home__stats-off">{{ t.homeStatsOffline }}</p>
    </section>

    <section class="home__how" aria-labelledby="home-how">
      <h2 id="home-how" class="home__how-title">{{ t.homeHowTitle }}</h2>
      <div class="home__cards">
        <UiCard v-for="c in cards" :key="c.key" as="article" interactive>
          <template #header>
            <span class="home__card-icon"><component :is="c.icon" :size="24" /></span>
            <h3 class="home__card-title">{{ t[`homeHow${c.key}Title`] }}</h3>
          </template>
          <p class="home__card-body">{{ t[`homeHow${c.key}Body`] }}</p>
          <template #link>
            <a class="home__card-link" :href="buildHash(c.route)">
              <span>{{ t[`homeHow${c.key}Link`] }}</span>
              <IconChevronRight :size="16" />
            </a>
          </template>
        </UiCard>
      </div>
    </section>
  </div>
</template>

<style scoped>
.home {
  display: flex;
  flex-direction: column;
  gap: var(--space-9);
}
.home__hero {
  max-width: 48rem;
  width: 100%;
  margin: var(--space-6) auto 0;
}
.home__title {
  margin: 0 0 var(--space-3);
  font-size: var(--text-3xl);
  line-height: var(--leading-3xl);
  text-align: center;
}
.home__title:focus {
  outline: none;
}
.home__subtitle {
  margin: 0 auto var(--space-6);
  max-width: var(--reading-max);
  color: var(--color-fg-muted);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
  text-align: center;
}
.home__search {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.home__search :deep(.ui-seg) {
  align-self: flex-start; /* hug the options on wide screens; the fill prop takes the row below 40rem */
}
/* narrow: scope names are single words; tighter padding keeps them whole (no mid-word breaks in kk) */
@media (max-width: 40rem) {
  .home__search :deep(.ui-seg.is-fill .ui-seg__item) {
    padding-left: var(--space-1);
    padding-right: var(--space-1);
    overflow-wrap: normal;
  }
}
.home__langhint {
  margin: calc(var(--space-2) * -1) 0 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.home__examples {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
}
.home__examples-label {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-weight: 600;
}
.home__chips {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: 0;
  padding: 0;
  list-style: none;
}
.home__stats {
  max-width: var(--content-max);
  width: 100%;
  margin: 0 auto;
}
.home__stat-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-4);
  margin: 0;
  text-align: center;
}
.home__stat {
  display: flex;
  flex-direction: column-reverse; /* number above its label; dt stays first in the source */
  gap: var(--space-1);
}
.home__stat-n {
  margin: 0;
  font-family: var(--font-serif);
  font-size: var(--text-3xl);
  line-height: var(--leading-3xl);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}
.home__stat-label {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.home__stats-off {
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  text-align: center;
}
.home__how {
  width: 100%;
}
.home__how-title {
  margin: 0 0 var(--space-4);
  font-size: var(--text-2xl);
  line-height: var(--leading-2xl);
}
.home__cards {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-4);
}
.home__card-icon {
  display: inline-flex;
  color: var(--color-primary);
}
.home__card-title {
  margin: var(--space-2) 0 0;
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
}
.home__card-body {
  margin: 0;
  color: var(--color-fg-muted);
}
.home__card-link {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  color: var(--color-link);
  font-weight: 600;
}
.home__card-link:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
@media (min-width: 64rem) {
  .home__cards {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 40rem) {
  .home__stat-n {
    font-size: var(--text-2xl);
    line-height: var(--leading-2xl);
  }
}
</style>
