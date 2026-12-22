<script setup>
import { computed, watch, ref, onBeforeUnmount } from 'vue';
import { UiChip, UiChipList, UiButton, UiAlert, UiEmptyState, UiSkeleton, UiCard } from '../components/ui/index.js';
import { IconChevronLeft, IconSearch } from '../components/icons/index.js';
import { useDetail } from '../composables/useDetail.js';
import { useDelayedFlag } from '../composables/useDelayedFlag.js';
import { doiUrl } from '../utils/links.js';
import { normalizeVariants, groupByYear } from '../utils/authors.js';
import { canGoBack } from '../utils/backNav.js';

const props = defineProps({
  t: { type: Object, required: true },
  id: { type: Number, required: true },
});

const emit = defineEmits(['title']);
const hasBack = ref(false);
const { data: author, loading, error, load, abort } = useDetail(
  () => `/api/authors/${props.id}`,
  () => props.t,
  () => {
    hasBack.value = canGoBack();
  },
);
const slow = useDelayedFlag(loading, 300);
const skeleton = computed(() => loading.value && slow.value);

const variants = computed(() => normalizeVariants(author.value?.variants));
const groups = computed(() => groupByYear(author.value?.papers));
const cyr = computed(() => (author.value?.cyr_display && author.value.cyr_display !== author.value.display_name ? author.value.cyr_display : ''));
const journals = computed(() => author.value?.journals || []);
const coauthors = computed(() => author.value?.top_coauthors || []);
const fill = (tpl, vars) => Object.entries(vars).reduce((s, [k, v]) => s.replace(`{${k}}`, v), tpl);

watch(() => author.value?.display_name, (v) => emit('title', v || ''), { immediate: true });

function goBack() {
  history.back();
}

watch(() => props.id, load, { immediate: true });
onBeforeUnmount(abort);
</script>

<template>
  <div class="au" :class="{ 'has-side': author || skeleton }" :aria-busy="loading ? 'true' : 'false'">
    <header class="au__head">
      <UiButton v-if="hasBack" variant="ghost" size="sm" class="au__back" @click="goBack">
        <template #iconLeft><IconChevronLeft :size="20" /></template>
        {{ t.detBack }}
      </UiButton>

      <!-- one stable heading (the focus target of every navigation); visible once the author is there -->
      <h1 id="page-title" class="au__name" :class="{ 'visually-hidden': !author }" tabindex="-1">
        {{ author ? author.display_name : t.titleAuthor }}
      </h1>
      <template v-if="author">
        <p v-if="cyr" class="au__cyr">{{ cyr }}</p>
        <ul class="au__stats">
          <li><UiChip>{{ fill(t.autStatPapers, { n: author.paper_count }) }}</UiChip></li>
          <li><UiChip>{{ fill(t.autStatJournals, { n: journals.length }) }}</UiChip></li>
        </ul>
        <p v-if="journals.length" class="au__journals">{{ journals.join(' · ') }}</p>
      </template>
    </header>

    <UiEmptyState v-if="error && error.status === 404" as="h2" :title="t.autNotFoundTitle" :description="t.autNotFoundDesc">
      <template #icon><IconSearch :size="24" /></template>
      <template #action><UiButton variant="secondary" href="#/authors">{{ t.autToAuthors }}</UiButton></template>
    </UiEmptyState>

    <UiAlert v-else-if="error" class="au__state" tone="danger" :title="t.detErrorTitle">
      {{ error.text }}
      <template #retry><UiButton size="sm" @click="load">{{ t.resRetry }}</UiButton></template>
    </UiAlert>

    <template v-else-if="author">
      <aside class="au__side">
        <UiCard as="section" aria-labelledby="au-forms">
          <h2 id="au-forms" class="au__h">{{ t.autVariants }}</h2>
          <p class="au__note">{{ t.autVariantsNote }}</p>
          <p v-if="variants.length <= 1" class="au__one">{{ fill(t.autVariantsOne, { name: variants[0]?.name || author.display_name }) }}</p>
          <ul v-else class="au__forms">
            <li v-for="(v, i) in variants" :key="i" class="au__form">
              <span class="au__form-name">{{ v.name }}</span>
              <span v-if="v.papers !== null" class="au__form-n">{{ fill(t.autStatPapers, { n: v.papers }) }}</span>
            </li>
          </ul>
        </UiCard>

        <UiCard v-if="coauthors.length" as="section" aria-labelledby="au-co">
          <h2 id="au-co" class="au__h">{{ t.autCoauthors }}</h2>
          <UiChipList :items="coauthors" :label="t.autCoauthors">
            <template #default="{ item }">
              <UiChip :href="`#/author/${item.author_id}`">
                {{ item.display_name }}
                <span class="au__co-n">({{ item.papers }})</span>
              </UiChip>
            </template>
          </UiChipList>
        </UiCard>
      </aside>

      <section class="au__papers" aria-labelledby="au-papers">
        <h2 id="au-papers" class="au__h">{{ t.autPapersHead }}</h2>
        <p v-if="!groups.length" class="au__note">{{ t.autNoPapers }}</p>
        <ol v-else class="au__years">
          <li v-for="g in groups" :key="g.year ?? 'none'" class="au__year">
            <h3 class="au__year-h">{{ g.year ?? t.autUnknownYear }}</h3>
            <ol class="au__list">
              <li v-for="p in g.papers" :key="p.article_id" class="au__paper">
                <a class="au__paper-title" :href="`#/article/${p.article_id}`">{{ p.title || t.artNoTitle }}</a>
                <p v-if="p.journal || doiUrl(p.doi)" class="au__meta">
                  <span v-if="p.journal">{{ p.journal }}</span>
                  <a v-if="doiUrl(p.doi)" :href="doiUrl(p.doi)" target="_blank" rel="noopener noreferrer">
                    {{ t.artDoi }}: {{ p.doi }}<span class="visually-hidden"> {{ t.resNewTab }}</span>
                  </a>
                </p>
                <p v-if="p.coauthors && p.coauthors.length" class="au__meta">
                  <span>{{ t.autWith }}</span>
                  <span v-for="(c, i) in p.coauthors" :key="i">
                    <a v-if="c.author_id" :href="`#/author/${c.author_id}`">{{ c.display_name }}</a>
                    <template v-else>{{ c.display_name }}</template><template v-if="i < p.coauthors.length - 1">,</template>
                  </span>
                </p>
              </li>
            </ol>
          </li>
        </ol>
      </section>
    </template>

    <template v-else-if="skeleton">
      <span class="visually-hidden" role="status">{{ t.resLoading }}</span>
      <aside class="au__side" aria-hidden="true">
        <UiCard as="div"><UiSkeleton height="1.5rem" width="45%" /><UiSkeleton :lines="3" /></UiCard>
      </aside>
      <section class="au__papers" aria-hidden="true">
        <UiSkeleton height="1.5rem" width="30%" />
        <UiSkeleton :lines="8" />
      </section>
    </template>
  </div>
</template>

<style scoped>
.au {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
  align-items: start;
  padding-bottom: var(--space-9);
}
.au__head {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-2);
  min-width: 0;
}
.au__back {
  margin-left: calc(-1 * var(--space-4));
}
.au__name {
  margin: 0;
  font-size: var(--text-2xl);
  line-height: var(--leading-2xl);
  overflow-wrap: anywhere;
}
@media (min-width: 48rem) {
  .au__name {
    font-size: var(--text-3xl);
    line-height: var(--leading-3xl);
  }
}
.au__name:focus {
  outline: none;
}
.au__cyr {
  margin: 0;
  font-family: var(--font-serif);
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
  overflow-wrap: anywhere;
}
.au__stats {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  margin: var(--space-1) 0 0;
  padding: 0;
  list-style: none;
}
.au__journals {
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.au__state {
  max-width: var(--reading-max);
}
.au__side {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  min-width: 0;
}
.au__side :deep(.ui-card__body) {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.au__h {
  margin: 0 0 var(--space-2);
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
}
.au__side .au__h {
  margin: 0;
}
.au__note {
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.au__one {
  margin: 0;
  overflow-wrap: anywhere;
}
.au__forms {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}
.au__form {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: var(--space-1) var(--space-3);
  padding: var(--space-2) 0;
  border-top: 1px solid var(--color-border);
}
.au__form:first-child {
  border-top: 0;
}
.au__form-name {
  overflow-wrap: anywhere;
}
.au__form-n {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  font-variant-numeric: tabular-nums;
}
.au__co-n {
  margin-left: var(--space-1);
  color: var(--color-fg-muted);
  font-variant-numeric: tabular-nums;
}
.au__papers {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  min-width: 0;
}
.au__papers .au__h {
  margin: 0;
}
.au__years,
.au__list {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}
.au__years {
  gap: var(--space-6);
}
.au__year-h {
  margin: 0 0 var(--space-3);
  font-family: var(--font-sans);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
  font-variant-numeric: tabular-nums;
}
.au__list {
  gap: var(--space-4);
  margin-left: var(--space-2);
  padding-left: var(--space-5);
  border-left: 1px solid var(--color-border-strong);
}
.au__paper {
  position: relative;
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  min-width: 0;
}
.au__paper::before {
  content: '';
  position: absolute;
  top: calc(var(--leading-lg) / 2 - var(--space-1));
  left: calc(-1 * var(--space-5) - var(--space-1));
  width: var(--space-2);
  height: var(--space-2);
  background: var(--color-border-strong);
  border-radius: var(--radius-full);
}
.au__paper-title {
  color: var(--color-fg);
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
  font-weight: 600;
  text-decoration-color: var(--color-border-strong);
  overflow-wrap: anywhere;
}
.au__paper-title:hover {
  color: var(--color-link);
}
.au__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--space-1) var(--space-2);
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  overflow-wrap: anywhere;
}
.au__meta a {
  /* 24px target, layout unchanged */
  display: inline-flex;
  align-items: center;
  min-height: var(--space-6);
  margin-block: calc(var(--space-1) / -2);
}
@media (min-width: 64rem) {
  .au.has-side {
    grid-template-columns: minmax(0, 1fr) 22rem;
    column-gap: var(--space-9);
  }
  .au__head {
    grid-column: 1 / -1;
  }
  .au__side {
    grid-column: 2;
    grid-row: 2;
    position: sticky;
    top: calc(var(--header-h, 4rem) + var(--space-4));
  }
  .au__papers {
    grid-column: 1;
    grid-row: 2;
  }
}
</style>
