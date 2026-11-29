// Display helpers for harvested article text. The OJS metadata contains HTML entities as literal text
// (for example "&nbsp;" and "&lt;"); they are decoded here, never rendered as HTML.
const ENTITIES = { nbsp: ' ', lt: '<', gt: '>', amp: '&', quot: '"', apos: "'", '#39': "'" };

export function decodeEntities(s) {
  if (typeof s !== 'string') return '';
  return s.replace(/&(nbsp|lt|gt|amp|quot|apos|#39);/g, (_, name) => ENTITIES[name]).replace(/[ \t]{2,}/g, ' ').trim();
}

// Abstract text -> paragraphs (split on line breaks; one paragraph when there are none).
export function paragraphs(s) {
  return decodeEntities(s).split(/\n+/).map((p) => p.trim()).filter(Boolean);
}
