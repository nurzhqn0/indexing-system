import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import {
  noComments, rawHtmlBinding, styleCss, template, findHex, findPx, findColorLiterals, findLiteralText, findLiteralAttrs,
} from './scan.js';

const dir = __dirname;
const files = readdirSync(dir).filter((f) => f.endsWith('.vue'));
const tokens = readFileSync(resolve(dir, '../../styles/tokens.css'), 'utf8');
const defined = new Set([...tokens.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
const read = (f) => readFileSync(resolve(dir, f), 'utf8');

describe('ui component files', () => {
  it('has all components exported from index.js', () => {
    const index = read('index.js');
    for (const f of files.filter((x) => !x.startsWith('_'))) expect(index, f).toContain(`./${f}`);
    for (const n of ['Button', 'Field', 'Input', 'Textarea', 'Select', 'SearchField', 'Segmented', 'Checkbox', 'Badge',
      'Chip', 'ChipList', 'Card', 'Skeleton', 'EmptyState', 'Alert', 'Pagination', 'Tabs', 'Tooltip', 'Modal',
      'LiveRegion', 'ThemeToggle', 'Highlight']) {
      expect(files, n).toContain(`Ui${n}.vue`);
    }
  });

  describe.each(files)('%s', (f) => {
    const src = read(f);
    const css = styleCss(src);
    it('has no raw hex colours outside comments', () => expect(findHex(src)).toEqual([]));
    it('has no named colours or rgb()/hsl()/oklch() literals', () => expect(findColorLiterals(css)).toEqual([]));
    it('has no raw HTML bindings', () => expect(src).not.toMatch(rawHtmlBinding));
    it('uses only defined tokens (or locally declared custom properties)', () => {
      const local = new Set([...css.matchAll(/(--[a-z0-9-]+)\s*:/g)].map((m) => m[1]));
      for (const v of [...css.matchAll(/var\(\s*(--[a-z0-9-]+)/g)].map((m) => m[1])) {
        expect(defined.has(v) || local.has(v) || v.startsWith('--ui-'), `${f}: ${v}`).toBe(true);
      }
    });
    it('has scoped styles when it has styles', () => {
      const blocks = [...src.matchAll(/<style([^>]*)>/g)];
      for (const b of blocks) expect(b[1]).toContain('scoped');
    });
    it('has no px values other than 1px', () => expect(findPx(css)).toEqual([]));
  });
});

// Visible text must come from props/slots (the dev gallery is exempt).
describe('no hard-coded visible text in templates', () => {
  for (const f of files.filter((x) => !x.startsWith('_'))) {
    it(f, () => {
      const tpl = template(read(f));
      expect(findLiteralText(tpl)).toEqual([]);
      expect(findLiteralAttrs(tpl)).toEqual([]);
    });
  }
});

// Mutation tests: each scanner must catch a deliberately broken snippet and pass a clean one.
describe('scanners catch violations', () => {
  it('rejects raw HTML bindings and allows text interpolation', () => {
    for (const binding of ['v-' + 'html', 'v-bind:innerHTML', ':innerHTML', '.innerHTML']) {
      expect(`<div ${binding}="answer"/>`).toMatch(rawHtmlBinding);
    }
    expect('<div>{{ answer }}</div>').not.toMatch(rawHtmlBinding);
  });
  it('hex', () => {
    expect(findHex('<style>a{color:#fff}</style>')).toEqual(['#fff']);
    expect(findHex('a{color:#12345678}')).toEqual(['#12345678']);
    expect(findHex('/* #fff */ a{color:var(--x)}')).toEqual([]);
  });
  it('px (including negative values)', () => {
    expect(findPx('a{margin:-8px;width:12px;border:1px solid}')).toEqual(['-8px', '12px']);
    expect(findPx('a{width:calc(var(--x) - 2px)}')).toEqual(['2px']);
    expect(findPx('a{border:1px solid;width:calc(2 * 1px)}')).toEqual([]);
  });
  it('named colours and colour functions', () => {
    expect(findColorLiterals('a{color:white}')).toEqual(['white']);
    expect(findColorLiterals('a{background:BLACK}')).toEqual(['BLACK']);
    expect(findColorLiterals('a{border:1px solid red}')).toEqual(['red']);
    expect(findColorLiterals('a{color:rgb(0 0 0 / 0.5)}')).toEqual(['rgb(']);
    expect(findColorLiterals('a{color:oklch(0.5 0.1 200)}')).toEqual(['oklch(']);
    expect(findColorLiterals('a{color:hsl(10 10% 10%)}')).toEqual(['hsl(']);
    expect(findColorLiterals('a{color:var(--red-500);background:transparent;border-color:currentColor}')).toEqual([]);
  });
  it('literal text and attributes', () => {
    expect(findLiteralText('<div><b>Close</b></div>')).toEqual(['Close']);
    expect(findLiteralText('<div>{{ label }}</div>')).toEqual([]);
    expect(findLiteralAttrs('<button aria-label="Close">')).toEqual(['Close']);
    expect(findLiteralAttrs('<button title="Закрыть">')).toEqual(['Закрыть']);
    expect(findLiteralAttrs('<input placeholder=\'Search\'>')).toEqual(['Search']);
    expect(findLiteralAttrs('<button :aria-label="label" aria-hidden="true" role="dialog">')).toEqual([]);
  });
  it('style blocks: every block is scanned', () => {
    const two = '<style scoped>a{color:var(--x)}</style><style>b{color:#abc}</style>';
    expect(findHex(styleCss(two))).toEqual(['#abc']);
    expect(noComments('<!-- x --><i/>/* y */')).toBe('<i/>');
  });
});
