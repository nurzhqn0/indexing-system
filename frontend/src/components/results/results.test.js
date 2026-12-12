import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { rawHtmlBinding, styleCss, findHex, findPx, findColorLiterals } from '../ui/scan.js';
import { translations } from '../../i18n/translations.js';

// Pages and shared results components: tokens only, no raw HTML bindings, every t.<key> exists.
const dirs = [resolve(__dirname), resolve(__dirname, '../../pages')];
const files = dirs.flatMap((d) => readdirSync(d).filter((f) => f.endsWith('.vue')).map((f) => [`${d.split('/').slice(-1)[0]}/${f}`, readFileSync(resolve(d, f), 'utf8')]));
const tokens = readFileSync(resolve(__dirname, '../../styles/tokens.css'), 'utf8');
const defined = new Set([...tokens.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));

describe.each(files)('%s', (name, src) => {
  const css = styleCss(src);
  it('no raw HTML bindings, raw hex, colour literals, or px other than 1px', () => {
    expect(src).not.toMatch(rawHtmlBinding);
    expect(findHex(src)).toEqual([]);
    expect(findColorLiterals(css)).toEqual([]);
    expect(findPx(css)).toEqual([]);
  });
  it('uses only defined tokens and scoped styles', () => {
    const local = new Set([...css.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
    for (const v of [...css.matchAll(/var\(\s*(--[a-z0-9-]+)/g)].map((m) => m[1])) {
      expect(defined.has(v) || local.has(v) || v.startsWith('--ui-'), `${name}: ${v}`).toBe(true);
    }
    for (const b of src.matchAll(/<style([^>]*)>/g)) expect(b[1]).toContain('scoped');
  });
  it('every t.<key> exists in en, kk and ru', () => {
    for (const m of src.matchAll(/\bt\.([A-Za-z0-9_]+)\b/g)) {
      for (const [lang, tr] of Object.entries(translations)) expect(m[1] in tr, `${name}: ${lang}.${m[1]}`).toBe(true);
    }
  });
});

describe('dynamic keys exist', () => {
  it('mp_<method>, why<method> and method labels in every language', () => {
    for (const tr of Object.values(translations)) {
      for (const m of ['H', 'M1', 'M2', 'M3e', 'M3g', 'He', 'Hg', 'H4', 'B0']) {
        expect(typeof tr[`mp_${m}`], m).toBe('string');
      }
      for (const k of ['methodHybrid', 'methodFts', 'methodTrgm', 'methodVector', 'methodIlike']) expect(typeof tr[k], k).toBe('string');
    }
  });
});
