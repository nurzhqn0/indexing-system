import { describe, it, expect } from 'vitest';
import { parseHash, buildHash, routeTitleKey, routeSection } from './hashRoute.js';
import { translations } from '../i18n/translations.js';

const HOME = { name: 'home', params: {}, query: {} };

describe('parseHash', () => {
  it('home: empty hash, "#" and "#/"', () => {
    for (const h of ['', '#', '#/', undefined, null]) expect(parseHash(h), String(h)).toEqual(HOME);
  });

  it('home scope: valid values are kept, articles (default) and unknown values are dropped', () => {
    expect(parseHash('#/?scope=authors')).toEqual({ name: 'home', params: {}, query: { scope: 'authors' } });
    expect(parseHash('#/?scope=ask')).toEqual({ name: 'home', params: {}, query: { scope: 'ask' } });
    expect(parseHash('#/?scope=journals&q=x')).toEqual({ name: 'home', params: {}, query: { scope: 'journals' } });
    for (const h of ['#/?scope=articles', '#/?scope=nope', '#/?scope=', '#/?scope=AUTHORS']) expect(parseHash(h), h).toEqual(HOME);
  });

  it('journals, status and stats', () => {
    expect(parseHash('#/journals')).toEqual({ name: 'journals', params: {}, query: {} });
    expect(parseHash('#/journals/')).toEqual({ name: 'journals', params: {}, query: {} });
    expect(parseHash('#/journals?q=astana&method=fts&level=2&itcs=1&subject=%D0%BC%D0%B0%D1%82%D0%B5%D0%BC%D0%B0%D1%82%D0%B8%D0%BA')).toEqual({
      name: 'journals',
      params: {},
      query: { q: 'astana', method: 'fts', level: '2', itcs: '1', subject: 'математик' },
    });
    expect(parseHash('#/journals/status?q=2707-9031')).toEqual({ name: 'status', params: {}, query: { q: '2707-9031' } });
    expect(parseHash('#/journals/status')).toEqual({ name: 'status', params: {}, query: {} });
    expect(parseHash('#/journals/stats')).toEqual({ name: 'stats', params: {}, query: {} });
  });

  it('journals drops unknown values', () => {
    expect(parseHash('#/journals?method=x&level=9&itcs=0&subject=nope&page=2&size=5').query).toEqual({});
  });

  it('old aliases parse to the new names', () => {
    expect(parseHash('#/search')).toEqual({ name: 'journals', params: {}, query: {} });
    expect(parseHash('#/status')).toEqual({ name: 'status', params: {}, query: {} });
    expect(parseHash('#/registry')).toEqual({ name: 'stats', params: {}, query: {} });
  });

  it('articles with all query keys', () => {
    expect(parseHash('#/articles?q=neural%20network&mode=advanced&method=H4&sort=date&page=3')).toEqual({
      name: 'articles',
      params: {},
      query: { q: 'neural network', mode: 'advanced', method: 'H4', sort: 'date', page: 3 },
    });
  });

  it('articles drops invalid query values', () => {
    expect(parseHash('#/articles?mode=x&method=Z&sort=y&page=0')).toEqual({ name: 'articles', params: {}, query: {} });
    expect(parseHash('#/articles?page=abc').query).toEqual({});
  });

  it('splits once on the first "?" so a hand-typed "?" in a value survives', () => {
    expect(parseHash('#/articles?q=what?is&mode=advanced').query).toEqual({ q: 'what?is', mode: 'advanced' });
    expect(parseHash('#/ask?q=a?b?c').query).toEqual({ q: 'a?b?c' });
  });

  it('article and author ids', () => {
    expect(parseHash('#/article/42')).toEqual({ name: 'article', params: { id: 42 }, query: {} });
    expect(parseHash('#/author/1')).toEqual({ name: 'author', params: { id: 1 }, query: {} });
  });

  it('ask and authors with q', () => {
    expect(parseHash('#/ask?q=who')).toEqual({ name: 'ask', params: {}, query: { q: 'who' } });
    expect(parseHash('#/authors?q=Ivanov')).toEqual({ name: 'authors', params: {}, query: { q: 'Ivanov' } });
    expect(parseHash('#/ask')).toEqual({ name: 'ask', params: {}, query: {} });
  });

  it('invalid ids fall back to home', () => {
    for (const h of ['#/article/abc', '#/article/0', '#/article/-1', '#/article/1.5', '#/article/', '#/article', '#/author/x', '#/article/1/2']) {
      expect(parseHash(h), h).toEqual(HOME);
    }
  });

  it('unknown hash falls back to home', () => {
    for (const h of ['#/nope', '#/search/extra', '#/journals/x', '#/journals/status/x', '#/constructor']) {
      expect(parseHash(h), String(h)).toEqual(HOME);
    }
  });
});

describe('buildHash', () => {
  it('builds plain and id routes', () => {
    expect(buildHash('home')).toBe('#/');
    expect(buildHash('status')).toBe('#/journals/status');
    expect(buildHash('stats')).toBe('#/journals/stats');
    expect(buildHash('journals', {}, { q: 'a b', level: '1' })).toBe('#/journals?q=a+b&level=1');
    expect(buildHash('article', { id: 7 })).toBe('#/article/7');
    expect(buildHash('articles', {}, { q: 'a b', page: 2, mode: '' })).toBe('#/articles?q=a+b&page=2');
  });

  it('round trips every route', () => {
    const cases = [
      ['home', {}, {}],
      ['home', {}, { scope: 'authors' }],
      ['home', {}, { scope: 'ask' }],
      ['journals', {}, {}],
      ['journals', {}, { q: 'Астана', method: 'trgm', level: '3', itcs: '1', subject: 'заң' }],
      ['status', {}, {}],
      ['status', {}, { q: 'ISSN 1234' }],
      ['stats', {}, {}],
      ['articles', {}, {}],
      ['articles', {}, { q: 'TITLE("a&b") AND PUBYEAR > 2022', mode: 'advanced', sort: 'date', page: 2 }],
      ['articles', {}, { q: 'кернеу', method: 'M3g' }],
      ['article', { id: 12 }, {}],
      ['ask', {}, { q: 'what is it?' }],
      ['authors', {}, { q: 'Иванов' }],
      ['author', { id: 5 }, {}],
    ];
    for (const [name, params, query] of cases) {
      expect(parseHash(buildHash(name, params, query))).toEqual({ name, params, query });
    }
  });
});

describe('routeTitleKey / routeSection', () => {
  it('every route has a title key that exists in all languages', () => {
    for (const n of ['home', 'journals', 'status', 'stats', 'articles', 'article', 'ask', 'authors', 'author']) {
      const key = routeTitleKey(n);
      for (const lang of ['kk', 'ru', 'en']) expect(translations[lang][key], `${lang}.${key}`).toBeTruthy();
    }
    expect(routeTitleKey('nope')).toBe(routeTitleKey('home'));
  });

  it('sections group detail and sub pages', () => {
    expect(routeSection('article')).toBe('articles');
    expect(routeSection('author')).toBe('authors');
    for (const n of ['journals', 'status', 'stats']) expect(routeSection(n)).toBe('journals');
    expect(routeSection('ask')).toBe('ask');
    expect(routeSection('home')).toBe('');
  });
});

describe('journal level filter', () => {
  it('keeps Level 4, which the registry has', () => {
    expect(parseHash('#/journals?level=4').query).toEqual({ level: '4' });
  });
});
