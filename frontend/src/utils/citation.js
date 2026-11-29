import { decodeEntities } from './articleText.js';

// Plain-text citation of an article: Authors (Year). Title. Journal, Volume(Issue). https://doi.org/DOI
// Authors are listed as published; with more than MAX_AUTHORS the first MAX_AUTHORS are kept and
// "et al." (ru: "и др.", kk: "т.б.") follows (Vancouver style). Missing parts are left out.
export const MAX_AUTHORS = 6;
const ET_AL = { en: 'et al.', ru: 'и др.', kk: 'т.б.' };

const endWith = (s) => (/[.?!]$/.test(s) ? s : `${s}.`);

export function formatCitation(article, lang = 'en') {
  const a = article || {};
  const names = (a.authors || []).map((x) => x && x.display_name).filter(Boolean);
  const authors = names.length > MAX_AUTHORS ? [...names.slice(0, MAX_AUTHORS), ET_AL[lang] || ET_AL.en].join(', ') : names.join(', ');
  const titles = a.titles || {};
  const title = decodeEntities(titles[lang] || titles[a.primary_lang] || Object.values(titles)[0] || '');

  const head = [authors, a.year ? `(${a.year})` : ''].filter(Boolean).join(' ');
  const issue = a.issue ? `(${a.issue})` : '';
  const vol = a.volume ? `${a.volume}${issue}` : '';
  const journal = [a.journal && a.journal.title, vol].filter(Boolean).join(', ');
  const doi = a.doi ? `https://doi.org/${String(a.doi).trim()}` : '';

  return [head && endWith(head), title && endWith(title), journal && endWith(journal), doi].filter(Boolean).join(' ');
}
