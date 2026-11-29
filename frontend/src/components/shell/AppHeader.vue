<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue';
import { buildHash, routeSection } from '../../utils/hashRoute.js';
import { UiSearchField, UiSegmented, UiThemeToggle, UiModal } from '../ui/index.js';
import {
  IconFileText, IconBookOpen, IconUsers, IconSparkles, IconMenu, IconCheck, IconAlertTriangle, IconLoader,
} from '../icons/index.js';

const props = defineProps({
  t: { type: Object, required: true },
  route: { type: Object, required: true },
  lang: { type: String, required: true },
  apiConnected: { type: Boolean, default: null },
});
const emit = defineEmits(['update:lang', 'search']);

// Below this width the nav, language, theme and status live in the drawer (header = brand + menu).
const WIDE = '(min-width: 72rem)';

// null = health check pending: neutral "Checking" (never a false "Offline" flash)
const apiIcon = computed(() => (props.apiConnected === null ? IconLoader : props.apiConnected ? IconCheck : IconAlertTriangle));
const apiText = computed(() => (props.apiConnected === null ? props.t.apiChecking : props.apiConnected ? props.t.apiOnline : props.t.apiOffline));
const apiShort = computed(() => (props.apiConnected === null ? props.t.apiCheckingShort : props.apiConnected ? props.t.apiOnlineShort : props.t.apiOfflineShort));

const section = computed(() => routeSection(props.route.name));
// The header search appears only on pages without a search box of their own.
const showSearch = computed(() => ['article', 'author', 'stats'].includes(props.route.name));
const items = computed(() => [
  { key: 'articles', href: buildHash('articles'), label: props.t.tabArticles, icon: IconFileText },
  { key: 'journals', href: buildHash('journals'), label: props.t.navJournals, icon: IconBookOpen },
  { key: 'authors', href: buildHash('authors'), label: props.t.tabAuthors, icon: IconUsers },
  { key: 'ask', href: buildHash('ask'), label: props.t.tabAsk, icon: IconSparkles },
]);
const langOptions = [
  { value: 'kk', label: 'KK' },
  { value: 'ru', label: 'RU' },
  { value: 'en', label: 'EN' },
];

const query = ref('');
const drawer = ref(false);
function submit(q) {
  drawer.value = false;
  emit('search', { scope: 'articles', q: (q || '').trim() });
}
watch(() => props.route, () => { query.value = ''; });

// Keep --header-h on <html> equal to the real header height so scroll-padding-top is exact.
const header = ref(null);
let observer = null;
let mql = null;
const onWide = (e) => { if (e.matches) drawer.value = false; };
onMounted(() => {
  const root = document.documentElement;
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(() => root.style.setProperty('--header-h', `${header.value.offsetHeight}px`));
    observer.observe(header.value);
  }
  mql = window.matchMedia(WIDE);
  mql.addEventListener('change', onWide);
});
onBeforeUnmount(() => {
  observer?.disconnect();
  document.documentElement.style.removeProperty('--header-h');
  mql?.removeEventListener('change', onWide);
});
</script>

<template>
  <header ref="header" class="app-header" :class="{ 'has-search': showSearch }">
    <div class="app-header__inner">
      <a class="app-header__brand" href="#/">
        <svg class="app-header__logo" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="10.5" cy="10.5" r="6.5" />
          <path d="m21 21-5.2-5.2" />
          <path d="M8 9h5M8 12h3" />
        </svg>
        <span class="app-header__name">{{ t.appName }}</span>
      </a>

      <nav class="app-header__nav" :aria-label="t.navLabel">
        <a
          v-for="i in items"
          :key="i.key"
          class="app-header__link"
          :href="i.href"
          :aria-current="section === i.key ? 'page' : undefined"
        >
          <component :is="i.icon" :size="20" />
          <span>{{ i.label }}</span>
        </a>
      </nav>

      <div v-if="showSearch" class="app-header__search">
        <label class="app-header__search-label" for="hdr-q">{{ t.hdrSearchArticles }}</label>
        <UiSearchField
          id="hdr-q"
          v-model="query"
          :placeholder="t.hdrSearchArticles"
          :clear-label="t.clearBtn"
          :submit-label="t.searchBtn"
          @submit="submit"
        />
      </div>

      <div class="app-header__tools">
        <UiSegmented :model-value="lang" :options="langOptions" :label="t.langLabel" @update:model-value="emit('update:lang', $event)" />
        <UiThemeToggle compact :label="t.themeLabel" :light-label="t.themeLight" :dark-label="t.themeDark" :system-label="t.themeSystem" />
        <span class="app-header__api" :title="apiText">
          <component :is="apiIcon" :size="16" />
          <span aria-hidden="true">{{ apiShort }}</span>
          <span class="visually-hidden">{{ apiText }}</span>
        </span>
      </div>

      <button
        type="button"
        class="app-header__menu"
        :aria-label="t.menuBtn"
        aria-haspopup="dialog"
        :aria-expanded="drawer ? 'true' : 'false'"
        @click="drawer = true"
      >
        <IconMenu :size="24" />
      </button>
    </div>
  </header>

  <UiModal v-model:open="drawer" :title="t.menuTitle" :close-label="t.close" placement="bottom">
    <nav class="drawer__nav" :aria-label="t.navLabel">
      <a
        v-for="i in items"
        :key="i.key"
        class="drawer__link"
        :href="i.href"
        :aria-current="section === i.key ? 'page' : undefined"
        @click="drawer = false"
      >
        <component :is="i.icon" :size="20" />
        <span>{{ i.label }}</span>
      </a>
    </nav>
    <div v-if="showSearch" class="drawer__search">
      <label class="drawer__search-label" for="drawer-q">{{ t.hdrSearchArticles }}</label>
      <UiSearchField
        id="drawer-q"
        v-model="query"
        :placeholder="t.hdrSearchArticles"
        :clear-label="t.clearBtn"
        :submit-label="t.searchBtn"
        @submit="submit"
      />
    </div>
    <div class="drawer__tools">
      <UiSegmented :model-value="lang" :options="langOptions" :label="t.langLabel" @update:model-value="emit('update:lang', $event)" />
      <UiThemeToggle :label="t.themeLabel" :light-label="t.themeLight" :dark-label="t.themeDark" :system-label="t.themeSystem" />
    </div>
    <p class="drawer__api">
      <component :is="apiIcon" :size="16" />
      <span>{{ apiText }}</span>
    </p>
  </UiModal>
</template>

<style scoped>
.app-header {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  background: var(--color-primary);
  color: var(--color-on-primary);
  /* controls placed directly on the primary band use the on-primary focus ring */
  --focus-ring: var(--focus-ring-width) solid var(--color-focus-on-primary);
  --ui-focus: var(--color-focus-on-primary);
}
.app-header__inner {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  max-width: var(--container-max);
  min-height: 4rem;
  margin: 0 auto;
  padding: var(--space-2) var(--space-4);
}
.app-header a {
  color: inherit;
  text-decoration: none;
}
.app-header__brand {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: var(--touch-min);
  border-radius: var(--radius-sm);
  font-family: var(--font-serif);
  font-size: var(--text-lg);
  font-weight: 600;
  white-space: nowrap;
}
.app-header__logo {
  width: var(--space-6);
  height: var(--space-6);
  flex: none;
}
/* narrow: header row = brand + menu button; everything else is in the drawer */
.app-header__nav,
.app-header__search,
.app-header__tools {
  display: none;
}
.app-header__link {
  display: inline-flex;
  align-items: center;
  gap: var(--space-2);
  min-height: var(--control-h);
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: 600;
  white-space: nowrap;
  transition: background-color var(--dur-fast) var(--ease-standard);
}
.app-header__link:hover {
  background: var(--color-primary-hover);
}
.app-header__link[aria-current='page'] {
  background: var(--color-primary-active);
  box-shadow: inset 0 calc(var(--space-1) * -1) 0 var(--color-on-primary);
}
.app-header a:focus-visible,
.app-header__menu:focus-visible {
  outline: var(--focus-ring);
  outline-offset: var(--focus-ring-offset);
}
.app-header__search {
  --focus-ring: var(--focus-ring-width) solid var(--color-focus-on-primary);
}
.app-header__search-label {
  flex: none;
  font-size: var(--text-sm);
  font-weight: 600;
  white-space: nowrap;
}
.app-header__search :deep(.ui-search) {
  flex: 1;
  min-width: 0;
}
.app-header__search :deep(.ui-search__clear:focus-visible) {
  outline: var(--focus-ring-width) solid var(--color-focus);
}
.app-header__tools {
  align-items: center;
  gap: var(--space-3);
  margin-left: auto;
}
.app-header__api {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  font-size: var(--text-xs);
  line-height: var(--leading-xs);
  white-space: nowrap;
}
.app-header__menu {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: var(--touch-min);
  height: var(--touch-min);
  margin-left: auto;
  padding: 0;
  background: transparent;
  color: inherit;
  border: 1px solid var(--color-on-primary);
  border-radius: var(--radius-md);
  cursor: pointer;
}
.app-header__menu:hover {
  background: var(--color-primary-hover);
}

/* wide: one row with nav and tools; menu button gone (keep in sync with WIDE above) */
@media (min-width: 72rem) {
  .app-header__nav,
  .app-header__tools {
    display: flex;
  }
  .app-header__nav {
    gap: var(--space-1);
  }
  .app-header__search {
    display: flex;
    flex: 1 1 10rem;
    align-items: center;
    gap: var(--space-2);
    min-width: 0;
    max-width: 32rem;
  }
  .app-header__menu {
    display: none;
  }
  /* compact controls so brand, nav, search and tools always fit one row (kk is the longest) */
  .app-header__link :deep(svg) {
    display: none;
  }
  .app-header__link {
    padding: 0 var(--space-2);
  }
  .app-header__tools :deep(.ui-seg__item) {
    min-width: var(--control-h-sm);
    padding: 0 var(--space-2);
  }
  .app-header__search :deep(.ui-search .ui-search__submit) {
    gap: 0;
    padding: 0;
  }
  .app-header__search :deep(.ui-search__submit-text) {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
  /* with the search box shown, the brand is the logo alone until 80rem (the search input must stay >= 200px
   wide in kk; the name stays for screen readers) */
@media (min-width: 72rem) and (max-width: 79.99rem) {
  .app-header.has-search .app-header__name {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
}
/* the label is read by screen readers always; it is shown only where there is room */
  .app-header__search-label {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip-path: inset(50%);
  }
}
@media (min-width: 85rem) {
  .app-header__search-label {
    position: static;
    width: auto;
    height: auto;
    margin: 0;
    overflow: visible;
    clip-path: none;
  }
}
/* nav icons return on very wide screens, but never where the search box needs the room */
@media (min-width: 100rem) {
  .app-header:not(.has-search) .app-header__link :deep(svg) {
    display: inline-block;
  }
  .app-header:not(.has-search) .app-header__link {
    padding: 0 var(--space-3);
  }
}

/* drawer content */
.drawer__nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.drawer__link {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-height: var(--touch-min);
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-fg);
  font-weight: 600;
  text-decoration: none;
}
.drawer__link:hover {
  background: var(--color-surface-2);
}
.drawer__link[aria-current='page'] {
  background: var(--color-surface-2);
  box-shadow: inset var(--space-1) 0 0 var(--color-primary);
}
.drawer__search {
  margin-top: var(--space-4);
}
.drawer__search-label {
  display: block;
  margin-bottom: var(--space-1);
  font-size: var(--text-sm);
  font-weight: 600;
}
.drawer__api {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  margin: var(--space-4) 0 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
.drawer__tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-top: var(--space-4);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}
</style>
