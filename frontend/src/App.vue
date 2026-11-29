<template>
  <UiGallery v-if="isGallery" />
  <template v-else>
    <AppShell
      :t="t"
      :route="route"
      :lang="currentLang"
      :api-connected="apiConnected"
      :health="health"
      @update:lang="currentLang = $event"
      @search="onHeaderSearch"
    >
      <div class="content">
        <HomePage
          v-if="route.name === 'home'"
          :t="t"
          :query="route.query"
          :ui-lang="currentLang"
          :health="health"
          :api-connected="apiConnected"
          @navigate="navigate"
        />
        <!-- pages without an <h1> of their own: a visually hidden one is the focus target -->
        <h1 v-else-if="!OWN_TITLE.includes(route.name)" id="page-title" class="visually-hidden" tabindex="-1">{{ pageTitle }}</h1>

        <!-- Registry (journals / status / stats) -->
        <template v-if="inJournals">
          <JournalsPage
            v-if="route.name === 'journals'"
            :t="t"
            :params="searchParams"
            :items="displayedItems"
            :total="totalResults"
            :loading="loading"
            :search-time-ms="searchTimeMs"
            :page="currentPage"
            :page-size="pageSize"
            :total-pages="totalPages"
            :queries="lastQueries"
            :ui-lang="currentLang"
            @search="submitSearch"
            @export-csv="handleExportCsv"
            @select-journal="openJournalCard"
            @update:page="handlePageChange"
            @update:page-size="handlePageSizeChange"
          />
          <JournalStatusPage
            v-else-if="route.name === 'status'"
            :t="t"
            :loading="statusLoading"
            :result="statusResult"
            :query="route.query.q || ''"
            :queries="lastQueries"
            @check="submitStatus"
            @open-card="openJournalCard"
          />
          <JournalStatsPage v-else :t="t" :queries="lastQueries" />
        </template>

        <!-- Articles (F1); Ask (F2); Authors (F3) -->
        <ArticlesPage v-else-if="route.name === 'articles'" :t="t" :query="route.query" :ui-lang="currentLang" @navigate="navigate" />
        <ArticlePage v-else-if="route.name === 'article'" :t="t" :id="route.params.id" :ui-lang="currentLang" @title="detailName = $event" />
        <AskPage v-else-if="route.name === 'ask'" :t="t" :query="route.query" @navigate="navigate" />
        <AuthorsPage v-else-if="route.name === 'authors'" :t="t" :query="route.query" :ui-lang="currentLang" @navigate="navigate" />
        <AuthorPage v-else-if="route.name === 'author'" :t="t" :id="route.params.id" @title="detailName = $event" />
      </div>
    </AppShell>

    <UiLiveRegion :message="announcement" :announce-key="announceKey" />

    <JournalModal
      :journal="selectedJournal"
      :t="t"
      @close="selectedJournal = null"
      @check-status="checkStatusFromCard"
    />
  </template>
</template>

<script setup>
import { ref, computed, watch, onMounted, nextTick, defineAsyncComponent } from 'vue';
import AppShell from './components/shell/AppShell.vue';
import HomePage from './pages/HomePage.vue';
import { UiLiveRegion } from './components/ui/index.js';
import JournalsPage from './pages/JournalsPage.vue';
import JournalStatusPage from './pages/JournalStatusPage.vue';
import JournalStatsPage from './pages/JournalStatsPage.vue';
import JournalModal from './components/results/JournalModal.vue';
import ArticlesPage from './pages/ArticlesPage.vue';
import ArticlePage from './pages/ArticlePage.vue';
import AskPage from './pages/AskPage.vue';
import AuthorsPage from './pages/AuthorsPage.vue';
import AuthorPage from './pages/AuthorPage.vue';

import { translations } from './i18n/translations.js';
import { useHashRoute, routeTitleKey } from './utils/hashRoute.js';
import { getLang, setLang } from './utils/lang.js';
import { buildDocTitle } from './utils/docTitle.js';
import { useRegistry, paramsFromQuery } from './composables/useRegistry.js';

// pages that render their own visible <h1 id="page-title">
const OWN_TITLE = ['home', 'articles', 'ask', 'article', 'authors', 'author', 'journals', 'status', 'stats'];
const currentLang = ref(getLang());
const { route, hash, navigate } = useHashRoute();
// Dev-only component gallery (#/_ui). The import.meta.env.DEV guard is replaced by `false` in the
// production build, so the gallery and its route logic are tree-shaken away.
const UiGallery = import.meta.env.DEV ? defineAsyncComponent(() => import('./components/ui/_Gallery.vue')) : null;
const isGallery = computed(() => import.meta.env.DEV && hash.value === '#/_ui');

const t = computed(() => translations[currentLang.value] || translations.en);

const {
  apiConnected, health, loading, searchTimeMs, totalResults, currentPage, pageSize, selectedJournal,
  statusLoading, statusResult, totalPages, displayedItems,
  start, prepare, handleExportCsv, handlePageChange, handlePageSizeChange, openJournalCard,
  submitSearch, submitStatus, checkStatusFromCard, applyRoute,
} = useRegistry({ navigate });

prepare(route.value); // deep link to journals/status: loading from the first paint, no "0 results" flash
const inJournals = computed(() => ['journals', 'status', 'stats'].includes(route.value.name));
// last query of each registry sub page: the sub-navigation links carry it
const lastQueries = ref({});
watch(route, (r) => {
  if (['journals', 'status'].includes(r.name)) lastQueries.value = { ...lastQueries.value, [r.name]: r.query };
}, { immediate: true });
const searchParams = computed(() => paramsFromQuery(route.value.query));

function onHeaderSearch({ scope, q }) {
  navigate(scope, {}, q ? { q } : {});
}

// Language: persisted, mirrored to <html lang>
watch(currentLang, (l) => setLang(l), { immediate: true });

// Page title, focus and announcement. Focus and announcement happen on route changes only (not on
// the first load, not when just the query changes, e.g. paging).
const pageTitle = computed(() => t.value[routeTitleKey(route.value.name)]);
const announcement = ref('');
const announceKey = ref(0);
// Article and author pages report their name once loaded (reset on every route change).
const detailName = ref('');
watch(() => `${route.value.name}:${route.value.params.id ?? ''}`, () => { detailName.value = ''; });
watch(
  [pageTitle, () => t.value.appName, detailName],
  ([title, app, detail]) => {
    document.title = buildDocTitle(title, app, detail);
  },
  { immediate: true },
);
watch(
  () => `${route.value.name}:${route.value.params.id ?? ''}`,
  async () => {
    announcement.value = t.value.pageAnnounce.replace('{title}', pageTitle.value);
    announceKey.value++;
    await nextTick();
    document.getElementById('page-title')?.focus({ preventScroll: false });
  },
);

// The journals and status routes run their request whenever they are published.
watch(route, (r) => applyRoute(r));

// Deep links (#/journals?q=..) must use the API when it is online, so health is checked first.
// Start after the first paint so mount work does not eat into the 1500 ms health timeout.
const afterPaint = () => new Promise((r) => requestAnimationFrame(() => setTimeout(r, 0)));
onMounted(async () => {
  await afterPaint();
  start(() => route.value); // initial registry list / status check for the URL
});
</script>
