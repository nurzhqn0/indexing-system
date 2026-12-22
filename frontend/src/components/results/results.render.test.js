import { describe, it, expect, vi } from 'vitest';
import { createSSRApp, h } from 'vue';
import { renderToString } from 'vue/server-renderer';

vi.mock('../../utils/api.js', () => ({ apiGet: vi.fn(async () => ({ results: [], total: 0 })) }));

import JournalResults from './JournalResults.vue';
import ArticleFacets from './ArticleFacets.vue';
import ArticlesPage from '../../pages/ArticlesPage.vue';
import JournalStatsPage from '../../pages/JournalStatsPage.vue';
import JournalStatusPage from '../../pages/JournalStatusPage.vue';
import { searchClient, checkJournalStatus, journals } from '../../utils/searchEngine.js';
import { translations } from '../../i18n/translations.js';

const t = translations.en;
const html = (component, props) => renderToString(createSSRApp({ render: () => h(component, { t, ...props }) }));

describe('journal results: score', () => {
  it.each([true, false])('is absent without a query (table: %s)', async (table) => {
    expect(await html(JournalResults, { table, items: searchClient('').items })).not.toContain(t.thScore);
  });
  it.each([true, false])('is shown with a query (table: %s)', async (table) => {
    expect(await html(JournalResults, { table, items: searchClient('journal').items })).toContain(t.thScore);
  });
});

describe('a journal the list marks as removed', () => {
  const removed = journals.filter((j) => /алынып тасталды/i.test(j.title));
  it.each([true, false])('is shown as removed, not as in the list (table: %s)', async (table) => {
    for (const lang of ['en', 'ru', 'kk']) {
      const tr = translations[lang];
      const out = await html(JournalResults, { t: tr, table, items: removed });
      expect(tr.jStatusRemoved).toBeTruthy();
      expect(out.split(tr.jStatusRemoved).length - 1).toBe(2);
      expect(out).not.toContain(tr.jStatusActive);
    }
  });
});

describe('journal statistics', () => {
  it('a level bar is as wide as its share of all journals', async () => {
    const n = journals.filter((j) => String(j.level) === '2').length;
    expect(await html(JournalStatsPage, {})).toContain(`width:${(n / journals.length) * 100}%`);
  });
});

describe('article language facet and filter chip', () => {
  it('the facet names the languages', async () => {
    const out = await html(ArticleFacets, { facets: { lang: [{ value: 'ru', count: 3 }] }, selected: new Set() });
    expect(out).toContain(t.langRu);
  });
  it('the active filter chip names the language', async () => {
    const out = await html(ArticlesPage, { query: { mode: 'advanced', q: 'TITLE(x) AND LANGUAGE(kk)' } });
    expect(out).toContain(`${t.artFacetLang}: ${t.langKk}`);
  });
});

describe('status page: an ISSN the client table does not know', () => {
  it.each(['en', 'ru', 'kk'])('asks for the title and does not claim the journal is unlisted (%s)', async (lang) => {
    const tr = translations[lang];
    const out = await html(JournalStatusPage, { t: tr, result: checkJournalStatus('ISSN 2616-7700') });
    expect(tr.statusIssnTitle).toBeTruthy();
    expect(out).toContain(tr.statusIssnTitle);
    expect(out).not.toContain(tr.statusNotFoundTitle);
  });
});
