import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { rawHtmlBinding, styleCss, findHex, findPx, findColorLiterals } from '../ui/scan.js';

const dir = __dirname;
const files = readdirSync(dir).filter((f) => f.endsWith('.vue'));
const tokens = readFileSync(resolve(dir, '../../styles/tokens.css'), 'utf8');
const defined = new Set([...tokens.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
const sources = [
  ...files.map((f) => [`shell/${f}`, readFileSync(resolve(dir, f), 'utf8')]),
  ['pages/HomePage.vue', readFileSync(resolve(dir, '../../pages/HomePage.vue'), 'utf8')],
  ['App.vue', readFileSync(resolve(dir, '../../App.vue'), 'utf8')],
];

describe('app shell sources', () => {
  it('has the expected components and no Topbar', () => {
    for (const n of ['AppShell', 'AppHeader', 'AppFooter', 'SkipLink', 'JournalsSubnav']) expect(files).toContain(`${n}.vue`);
    expect(() => readFileSync(resolve(dir, '../Topbar.vue'))).toThrow();
  });

  describe.each(sources)('%s', (name, src) => {
    const css = styleCss(src);
    it('no raw HTML bindings, raw hex, colour literals, or px other than 1px', () => {
      expect(src).not.toMatch(rawHtmlBinding);
      expect(findHex(src)).toEqual([]);
      expect(findColorLiterals(css)).toEqual([]);
      expect(findPx(css)).toEqual([]);
    });
    it('uses only defined tokens', () => {
      const local = new Set([...css.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
      for (const v of [...css.matchAll(/var\(\s*(--[a-z0-9-]+)/g)].map((m) => m[1])) {
        expect(defined.has(v) || local.has(v) || v.startsWith('--ui-'), `${name}: ${v}`).toBe(true);
      }
    });
  });
});
