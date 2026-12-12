<script setup>
import { computed } from 'vue';
import { UiCard, UiBadge, UiChip, UiChipList, UiHighlight } from '../ui/index.js';
import { IconExternalLink, IconChevronDown } from '../icons/index.js';
import { doiUrl } from '../../utils/links.js';
import { buildHash } from '../../utils/hashRoute.js';
import { whyEntries } from '../../utils/rankWhy.js';

const props = defineProps({
  t: { type: Object, required: true },
  article: { type: Object, required: true },
  terms: { type: Array, default: () => [] }, // query terms to mark in the title
  mode: { type: String, default: 'simple' }, // simple | advanced
  method: { type: String, default: 'H' }, // keyword links keep the current method
});

const doi = computed(() => doiUrl(props.article.doi));
// The API can return the same keyword once per language; show each once, at most 5.
const keywords = computed(() => [...new Set(props.article.keywords || [])].slice(0, 5));
const LANG_KEYS = { en: 'langEn', ru: 'langRu', kk: 'langKk' };
const lang = computed(() => {
  const code = props.article.title_lang;
  if (!code) return '';
  return props.t[LANG_KEYS[code]] || String(code).toUpperCase();
});
const why = computed(() => (props.mode === 'simple' ? whyEntries(props.article.ranks) : []));
const hasWhy = computed(() => props.mode === 'simple' && (why.value.length > 0 || props.article.score != null));

// keyword -> a new search for it, quoted (advanced mode: KEY("...") so the grammar accepts it)
function keywordHref(kw) {
  const phrase = kw.replace(/"/g, '');
  if (props.mode === 'advanced') return buildHash('articles', {}, { mode: 'advanced', q: `KEY("${phrase}")` });
  return buildHash('articles', {}, { mode: 'simple', q: `"${phrase}"`, method: props.method === 'H' ? '' : props.method });
}
</script>

<template>
  <UiCard as="article" class="ac">
    <h2 class="ac__title">
      <a :href="`#/article/${article.article_id}`"><UiHighlight :text="article.title || t.artNoTitle" :terms="terms" /></a>
    </h2>

    <p v-if="article.authors && article.authors.length" class="ac__authors">
      <span class="visually-hidden">{{ t.artAuthors }}: </span>
      <template v-for="(a, i) in article.authors" :key="i">
        <a v-if="a.author_id" :href="`#/author/${a.author_id}`">{{ a.display_name }}</a>
        <span v-else>{{ a.display_name }}</span>
        <span v-if="i < article.authors.length - 1">, </span>
      </template>
    </p>

    <p class="ac__meta">
      <span v-if="article.journal" class="ac__journal">{{ article.journal }}</span>
      <span v-if="article.year" class="ac__year">{{ article.year }}</span>
      <UiBadge v-if="lang">{{ lang }}</UiBadge>
      <a v-if="doi" class="ac__doi" :href="doi" target="_blank" rel="noopener noreferrer">
        {{ t.artDoi }}: {{ article.doi }}
        <IconExternalLink :size="16" />
        <span class="visually-hidden">{{ t.resNewTab }}</span>
      </a>
    </p>

    <UiChipList v-if="keywords.length" :items="keywords" :label="t.artKeywords">
      <template #default="{ item }">
        <UiChip :href="keywordHref(item)" :aria-label="t.artSearchKeyword.replace('{kw}', item)">{{ item }}</UiChip>
      </template>
    </UiChipList>

    <details v-if="hasWhy" class="ac__why">
      <summary class="ac__why-summary">
        <IconChevronDown :size="16" class="ac__why-icon" />
        <span>{{ t.whyTitle }}</span>
      </summary>
      <ul class="ac__why-list">
        <li v-for="w in why" :key="w.method">
          <span class="ac__why-method">{{ w.method }} · {{ t.whyRank.replace('{n}', w.rank) }}</span>
          <span>{{ t[w.key] }}</span>
        </li>
        <li v-if="article.score != null">
          <span class="ac__why-method">{{ t.whyScore }}</span>
          <span class="ac__score">{{ Number(article.score).toFixed(3) }}</span>
        </li>
      </ul>
    </details>
  </UiCard>
</template>

<style scoped>
.ac {
  gap: var(--space-2);
}
.ac__title {
  margin: 0;
  font-size: var(--text-xl);
  line-height: var(--leading-xl);
  overflow-wrap: anywhere;
}
.ac__title a {
  display: block;
  color: var(--color-fg);
  text-decoration-color: var(--color-border-strong);
}
.ac__title a:hover {
  color: var(--color-link);
}
.ac__authors,
.ac__meta {
  margin: 0;
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ac__authors a {
  display: inline-block;
  max-width: 100%;
  line-height: var(--space-6);
  overflow-wrap: anywhere;
}
.ac__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-1) var(--space-3);
  color: var(--color-fg-muted);
}
.ac__year {
  font-variant-numeric: tabular-nums;
}
.ac__doi {
  display: inline-flex;
  min-height: var(--space-6);
  align-items: center;
  gap: var(--space-1);
  overflow-wrap: anywhere;
}
.ac__doi svg {
  flex: none;
}
.ac__why {
  margin-top: var(--space-1);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.ac__why-summary {
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  min-height: var(--control-h-sm);
  color: var(--color-link);
  font-weight: 600;
  cursor: pointer;
  list-style: none;
}
.ac__why-summary::-webkit-details-marker {
  display: none;
}
.ac__why-icon {
  transition: rotate var(--dur-fast) var(--ease-standard);
}
.ac__why[open] .ac__why-icon {
  rotate: 180deg;
}
.ac__why-list {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  margin: var(--space-2) 0 0;
  padding: var(--space-3);
  list-style: none;
  background: var(--color-surface-2);
  border-radius: var(--control-radius);
}
.ac__why-list li {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1) var(--space-3);
}
.ac__why-method {
  min-width: 6rem;
  font-weight: 600;
}
.ac__score {
  font-variant-numeric: tabular-nums;
}
</style>
