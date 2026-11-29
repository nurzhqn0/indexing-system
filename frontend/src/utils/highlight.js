// Safe query-term highlighting: returns plain segments, never HTML.
// Text and terms are NFC-normalised first, so the returned segments are slices of the NORMALISED
// text (identical to the input for already-NFC strings, which is the normal case).
// A term whose first character is a letter/digit only matches at the start of a word
// ("ai" marks "AI models" but not "Against"); suffixes may still follow ("қазақ" marks "Қазақстан").
// Known limit: matching uses the `i` flag with Unicode *simple* case folding, so locale-specific
// and multi-character folds do not match ("İstanbul" vs "istanbul", "STRASSE" vs "straße").
// Kazakh, Russian and English letters fold correctly.
const MIN_TERM = 2;
const WORD_START = '(?<![\\p{L}\\p{N}\\p{M}])';

function escapeRegExp(s) {
  return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function termPattern(term) {
  return (/^[\p{L}\p{N}]/u.test(term) ? WORD_START : '') + escapeRegExp(term);
}

export function splitHighlight(text, terms) {
  const str = String(text ?? '').normalize('NFC');
  if (!str) return [];
  const clean = [
    ...new Set((terms || []).map((t) => String(t ?? '').normalize('NFC').trim()).filter((t) => [...t].length >= MIN_TERM)),
  ];
  if (!clean.length) return [{ text: str, hit: false }];
  // longest first so "machine learning" wins over "machine"; matches never overlap (regex consumes)
  clean.sort((a, b) => b.length - a.length);
  const re = new RegExp(clean.map(termPattern).join('|'), 'giu');
  const out = [];
  let last = 0;
  for (const m of str.matchAll(re)) {
    if (m.index > last) out.push({ text: str.slice(last, m.index), hit: false });
    const prev = out[out.length - 1];
    if (prev && prev.hit && prev.end === m.index) prev.text += m[0];
    else out.push({ text: m[0], hit: true });
    last = m.index + m[0].length;
    out[out.length - 1].end = last;
  }
  if (last < str.length) out.push({ text: str.slice(last), hit: false });
  return out.map(({ text: t, hit }) => ({ text: t, hit }));
}
