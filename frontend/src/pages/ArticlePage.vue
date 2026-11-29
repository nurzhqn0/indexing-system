<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue';
import {
  UiSegmented, UiChip, UiChipList, UiBadge, UiButton, UiAlert, UiEmptyState, UiSkeleton, UiLiveRegion, UiCard,
} from '../components/ui/index.js';
import {
  IconChevronLeft, IconCopy, IconCheck, IconExternalLink, IconSearch, IconBookOpen, IconAlertTriangle,
} from '../components/icons/index.js';
import { useDetail } from '../composables/useDetail.js';
import { useDelayedFlag } from '../composables/useDelayedFlag.js';
import { safeUrl, doiUrl } from '../utils/links.js';
import { buildHash } from '../utils/hashRoute.js';
import { decodeEntities, paragraphs } from '../utils/articleText.js';
import { formatCitation } from '../utils/citation.js';
import { copyText } from '../utils/clipboard.js';
import { canGoBack } from '../utils/backNav.js';

const props = defineProps({
  t: { type: Object, required: true },
  id: { type: Number, required: true },
  uiLang: { type: String, default: 'en' },
});

const emit = defineEmits(['title']);
const LANG_KEYS = { en: 'langEn', ru: 'langRu', kk: 'langKk' };
const COPIED_MS = 2000;

const picked = ref(null);
const hasBack = ref(false);
const { data: article, loading, error, load, abort } = useDetail(
  () => `/api/articles/${props.id}`,
  () => props.t,
  () => {
    picked.value = null;
    hasBack.value = canGoBack();
    copied.value = '';
    copyMsg.value = '';
  },
);
const slow = useDelayedFlag(loading, 300);
const skeleton = computed(() => loading.value && slow.value);

// Languages that have a title or an abstract. Default: UI language, then primary_lang, then the first one.
// Changing the language never refetches: all languages arrive in the one response.
const langs = computed(() => {
  const a = article.value;
  return a ? [...new Set([...Object.keys(a.titles || {}), ...Object.keys(a.abstracts || {})])] : [];
});
const lang = computed(() => {
  if (picked.value && langs.value.includes(picked.value)) return picked.value;
  if (langs.value.includes(props.uiLang)) return props.uiLang;
  if (langs.value.includes(article.value?.primary_lang)) return article.value.primary_lang;
  return langs.value[0];
});
const langName = (code) => props.t[LANG_KEYS[code]] || String(code).toUpperCase();
const langModel = computed({ get: () => lang.value, set: (v) => (picked.value = v) });
const langOptions = computed(() => langs.value.map((code) => ({ value: code, label: langName(code) })));

// A title in the chosen language, else the primary language's, else any: never an empty heading when some title exists.
const titleLang = computed(() => {
  const ts = article.value?.titles || {};
  const has = (c) => c && decodeEntities(ts[c]);
  return [lang.value, article.value?.primary_lang, ...Object.keys(ts)].find(has) || lang.value;
});
const title = computed(() => decodeEntities(article.value?.titles?.[titleLang.value]));
const abstractParas = computed(() => paragraphs(article.value?.abstracts?.[lang.value]));
const hasAnyAbstract = computed(() => Object.values(article.value?.abstracts || {}).some((x) => decodeEntities(x)))
const keywords = computed(() => [...new Set(article.value?.keywords?.[lang.value] || [])]);
const doi = computed(() => doiUrl(article.value?.doi));
const ojs = computed(() => safeUrl(article.value?.url));
const source = computed(() => (article.value?.source_key ? String(article.value.source_key).toUpperCase() : ''));
const removed = computed(() => !!article.value?.status && article.value.status !== 'active');

// the browser tab shows the article title (in the language being read)
watch(title, (v) => emit('title', v || ''), { immediate: true });

// keyword -> a new simple search for the quoted phrase
const keywordHref = (kw) => buildHash('articles', {}, { mode: 'simple', q: `"${kw.replace(/"/g, '')}"` });

function goBack() {
  history.back();
}

// ---- copy buttons ---------------------------------------------------------------------------------------
const copied = ref(''); // 'citation' | 'doi' | '' (button shows "Copied" for a moment)
const copyMsg = ref('');
const copyFailed = ref(false);
const announceKey = ref(0);
let timer = null;
async function copy(kind) {
  const text = kind === 'doi' ? article.value.doi : formatCitation(article.value, lang.value);
  const ok = await copyText(text);
  clearTimeout(timer);
  copyFailed.value = !ok;
  copied.value = ok ? kind : '';
  copyMsg.value = ok ? (kind === 'doi' ? props.t.artDoiCopied : props.t.artCitationCopied) : props.t.artCopyFailed;
  announceKey.value++;
  timer = setTimeout(() => (copied.value = ''), COPIED_MS);
}

watch(() => props.id, load, { immediate: true });
onBeforeUnmount(() => {
  abort();
  clearTimeout(timer);
});
</script>

<template>
  <div class="ar" :class="{ 'has-side': article || skeleton }" :aria-busy="loading ? 'true' : 'false'">
    <div class="ar__main">
      <UiButton v-if="hasBack" variant="ghost" size="sm" class="ar__back" @click="goBack">
        <template #iconLeft><IconChevronLeft :size="20" /></template>
        {{ t.detBackResults }}
      </UiButton>

      <!-- one stable heading (the focus target of every navigation); visible once the article is there -->
      <h1 id="page-title" class="ar__title" :class="{ 'visually-hidden': !article }" tabindex="-1" :lang="article ? titleLang : undefined">
        {{ article ? title || t.artNoTitle : t.titleArticle }}
      </h1>

      <template v-if="article">
        <div v-if="langs.length > 1" class="ar__lang">
          <UiSegmented v-model="langModel" :label="t.artLangLabel" :options="langOptions" />
        </div>

        <UiChipList v-if="article.authors && article.authors.length" :items="article.authors" :label="t.artAuthors">
          <template #default="{ item }">
            <UiChip :href="item.author_id ? `#/author/${item.author_id}` : ''">{{ item.display_name }}</UiChip>
          </template>
        </UiChipList>

        <section class="ar__section" aria-labelledby="ar-abstract">
          <h2 id="ar-abstract" class="ar__h">{{ t.artAbstract }}</h2>
          <div v-if="abstractParas.length" class="ar__abstract" :lang="lang">
            <p v-for="(p, i) in abstractParas" :key="i">{{ p }}</p>
          </div>
          <p v-else class="ar__note">{{ hasAnyAbstract ? t.artNoAbstract : t.artNoAbstractAny }}</p>
        </section>

        <section v-if="keywords.length" class="ar__section" aria-labelledby="ar-keywords">
          <h2 id="ar-keywords" class="ar__h">{{ t.artKeywords }}</h2>
          <UiChipList :items="keywords" :label="t.artKeywords">
            <template #default="{ item }">
              <UiChip :href="keywordHref(item)" :aria-label="t.artSearchKeyword.replace('{kw}', item)">{{ item }}</UiChip>
            </template>
          </UiChipList>
        </section>
      </template>

      <div v-else-if="skeleton && !error" class="ar__skel">
        <span class="visually-hidden" role="status">{{ t.resLoading }}</span>
        <UiSkeleton height="2rem" width="90%" />
        <UiSkeleton height="2rem" width="55%" />
        <UiSkeleton height="1.75rem" width="40%" />
        <UiSkeleton :lines="9" />
      </div>
    </div>

    <UiEmptyState v-if="error && error.status === 404" as="h2" :title="t.artNotFoundTitle" :description="t.artNotFoundDesc">
      <template #icon><IconSearch :size="24" /></template>
      <template #action><UiButton variant="secondary" href="#/articles">{{ t.artToSearch }}</UiButton></template>
    </UiEmptyState>

    <UiAlert v-else-if="error" class="ar__alert" tone="danger" :title="t.detErrorTitle">
      {{ error.text }}
      <template #retry><UiButton size="sm" @click="load">{{ t.resRetry }}</UiButton></template>
    </UiAlert>

    <aside v-if="article" class="ar__side" aria-labelledby="ar-details">
      <UiCard as="div">
        <h2 id="ar-details" class="ar__h">{{ t.artDetails }}</h2>
        <dl class="ar__kv">
          <div v-if="article.journal" class="ar__row">
            <dt>{{ t.artJournal }}</dt>
            <dd>
              <span class="ar__journal">{{ article.journal.title }}</span>
              <span v-if="article.journal.publisher" class="ar__muted">{{ article.journal.publisher }}</span>
              <UiBadge v-if="article.journal.level" tone="info" class="ar__level">
                <template #icon><IconBookOpen :size="16" /></template>
                {{ t.jLevelN.replace('{n}', article.journal.level) }}
              </UiBadge>
            </dd>
          </div>
          <div v-if="article.year" class="ar__row"><dt>{{ t.artYear }}</dt><dd>{{ article.year }}</dd></div>
          <div v-if="article.volume" class="ar__row"><dt>{{ t.artVolume }}</dt><dd>{{ article.volume }}</dd></div>
          <div v-if="article.issue" class="ar__row"><dt>{{ t.artIssue }}</dt><dd>{{ article.issue }}</dd></div>
          <div v-if="langs.length" class="ar__row"><dt>{{ t.artLanguages }}</dt><dd>{{ langs.map(langName).join(', ') }}</dd></div>
          <div v-if="source || ojs" class="ar__row">
            <dt>{{ t.artSource }}</dt>
            <dd>
              <span v-if="source">{{ source }}</span>
              <a v-if="ojs" class="ar__ext" :href="ojs" target="_blank" rel="noopener noreferrer">
                <span>{{ t.artOjs }}</span>
                <IconExternalLink :size="16" />
                <span class="visually-hidden">{{ t.resNewTab }}</span>
              </a>
            </dd>
          </div>
          <div v-if="removed" class="ar__row">
            <dt>{{ t.artStatus }}</dt>
            <dd>
              <UiBadge tone="warning">{{ article.status === 'removed' ? t.artStatusRemoved : article.status }}</UiBadge>
            </dd>
          </div>
          <div v-if="doi" class="ar__row">
            <dt>{{ t.artDoi }}</dt>
            <dd>
              <a class="ar__ext" :href="doi" target="_blank" rel="noopener noreferrer">
                <span>{{ article.doi }}</span>
                <IconExternalLink :size="16" />
                <span class="visually-hidden">{{ t.resNewTab }}</span>
              </a>
            </dd>
          </div>
        </dl>

        <div class="ar__actions" role="group" :aria-label="t.artCite">
          <UiButton size="sm" @click="copy('citation')">
            <template #iconLeft><component :is="copied === 'citation' ? IconCheck : IconCopy" :size="20" /></template>
            {{ copied === 'citation' ? t.artCopied : t.artCopyCitation }}
          </UiButton>
          <UiButton v-if="article.doi" size="sm" @click="copy('doi')">
            <template #iconLeft><component :is="copied === 'doi' ? IconCheck : IconCopy" :size="20" /></template>
            {{ copied === 'doi' ? t.artCopied : t.artCopyDoi }}
          </UiButton>
        </div>
        <p v-if="copyMsg" class="ar__copy" :class="{ 'is-error': copyFailed }">
          <IconAlertTriangle v-if="copyFailed" :size="16" />
          <span>{{ copyMsg }}</span>
        </p>
      </UiCard>
    </aside>

    <div v-else-if="skeleton && !error" class="ar__side">
      <UiCard as="div" aria-hidden="true">
        <UiSkeleton height="1.5rem" width="40%" />
        <UiSkeleton :lines="6" />
      </UiCard>
    </div>

    <UiLiveRegion :message="copyMsg" :announce-key="announceKey" :delay="0" />
  </div>
</template>

<style scoped>
.ar {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
  align-items: start;
  padding-bottom: var(--space-9);
}
@media (min-width: 64rem) {
  .ar.has-side {
    grid-template-columns: minmax(0, var(--reading-max)) minmax(0, 22rem);
    column-gap: var(--space-9);
  }
  .ar__side {
    position: sticky;
    top: calc(var(--header-h, 4rem) + var(--space-4));
  }
}
.ar__main {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-4);
  min-width: 0;
  max-width: var(--reading-max);
}
.ar__main > * {
  max-width: 100%;
}
.ar__back {
  margin-left: calc(-1 * var(--space-4));
}
.ar__title {
  margin: 0;
  font-size: var(--text-2xl);
  line-height: var(--leading-2xl);
  overflow-wrap: anywhere;
}
@media (min-width: 48rem) {
  .ar__title {
    font-size: var(--text-3xl);
    line-height: var(--leading-3xl);
  }
}
.ar__title:focus {
  outline: none;
}
.ar__h {
  margin: 0 0 var(--space-2);
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
}
.ar__section {
  width: 100%;
}
.ar__alert {
  max-width: var(--reading-max);
}
.ar__abstract p {
  margin: 0 0 var(--space-4);
  font-size: var(--text-lg);
  line-height: var(--leading-lg);
  overflow-wrap: anywhere;
}
.ar__note {
  margin: 0;
  color: var(--color-fg-muted);
}
.ar__skel {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  width: 100%;
}
.ar__side :deep(.ui-card__body) {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}
.ar__side .ar__h {
  margin: 0;
}
.ar__kv {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  margin: 0;
}
.ar__row {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}
.ar__row dt {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
  font-weight: 600;
}
.ar__row dd {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-1);
  margin: 0;
  overflow-wrap: anywhere;
}
.ar__muted {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ar__level {
  margin-top: var(--space-1);
}
.ar__ext {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
}
.ar__ext svg {
  flex: none;
}
.ar__actions {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}
.ar__copy {
  display: flex;
  align-items: flex-start;
  gap: var(--space-1);
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ar__copy.is-error {
  color: var(--color-danger-fg);
}
.ar__copy svg {
  flex: none;
  margin-top: calc(var(--space-1) / 2);
}
</style>
