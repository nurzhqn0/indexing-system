// Source scanners used by ui.test.js (kept separate so the scanners themselves can be tested).
export const noComments = (s) => s.replace(/\/\*[\s\S]*?\*\//g, '').replace(/<!--[\s\S]*?-->/g, '');
export const styleCss = (src) => [...src.matchAll(/<style[^>]*>([\s\S]*?)<\/style>/g)].map((m) => noComments(m[1])).join('\n');
export const template = (src) => noComments(src.slice(src.indexOf('<template>'), src.lastIndexOf('</template>')));

export const rawHtmlBinding = /\bv-(?:html|bind:innerHTML)\b|[:.]innerHTML\b/i;

export const findHex = (src) => noComments(src).match(/#[0-9a-fA-F]{3,8}\b/g) || [];

// any px other than 1px / 0px (negative values included)
export const findPx = (css) =>
  (css.match(/(?<![\w.])-?\d+(?:\.\d+)?px\b/g) || []).filter((v) => !['1px', '-1px', '0px'].includes(v));

const NAMED = 'white|black|red|blue|green|gray|grey|yellow|orange|purple|pink|silver|navy|teal|maroon|lime|aqua|fuchsia|olive|brown|gold|cyan|magenta|crimson|tomato|coral|indigo|violet|beige|ivory|lightgray|lightgrey|darkgray|darkgrey';
// colour literals: named colours in declaration values and rgb()/hsl()/oklch()-style functions
export function findColorLiterals(css) {
  const out = [];
  const stripped = css.replace(/var\([^)]*\)/g, 'VAR');
  for (const m of stripped.matchAll(/([a-z-]+)\s*:\s*([^;{}]+)/g)) {
    if (m[1].startsWith('--')) continue;
    for (const w of m[2].matchAll(new RegExp(`(?<![\\w-])(${NAMED})(?![\\w-])`, 'gi'))) out.push(w[1]);
  }
  out.push(...(stripped.match(/\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\(/gi) || []));
  return out;
}

// literal words in template text nodes
export function findLiteralText(tpl) {
  const text = tpl
    .replace(/&[a-z]+;/g, ' ')
    .replace(/\{\{[\s\S]*?\}\}/g, ' ')
    .replace(/<[a-zA-Z\/](?:"[^"]*"|'[^']*'|[^>"'])*>/g, '\n');
  return text.split('\n').map((s) => s.trim()).filter((s) => /\p{L}{2,}/u.test(s));
}

// static (non-bound) attributes that carry visible/accessible text
const TEXT_ATTRS = 'aria-label|aria-description|aria-roledescription|aria-placeholder|aria-valuetext|title|alt|placeholder|label';
export function findLiteralAttrs(tpl) {
  const re = new RegExp(`(?<![:@\\w-])(?:${TEXT_ATTRS})\\s*=\\s*("([^"]*)"|'([^']*)')`, 'g');
  return [...tpl.matchAll(re)].map((m) => m[2] ?? m[3]).filter((v) => /\p{L}{2,}/u.test(v));
}
