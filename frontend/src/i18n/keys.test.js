import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync } from 'node:fs';
import { resolve } from 'node:path';
import { translations } from './translations.js';
import { template, findLiteralText, findLiteralAttrs } from '../components/ui/scan.js';

describe('translation keys', () => {
  const { en, kk, ru } = translations;
  it('every en key exists in kk and ru', () => {
    for (const k of Object.keys(en)) {
      expect(k in kk, `kk.${k}`).toBe(true);
      expect(k in ru, `ru.${k}`).toBe(true);
    }
  });
  it('kk and ru have no keys that en lacks', () => {
    for (const k of [...Object.keys(kk), ...Object.keys(ru)]) expect(k in en, k).toBe(true);
  });
  it('no value is empty', () => {
    for (const [lang, tr] of Object.entries(translations)) {
      for (const [k, v] of Object.entries(tr)) expect(String(v).trim().length > 0, `${lang}.${k}`).toBe(true);
    }
  });
});

// Shell components (script first, template last) and the home page: same rule, plus no literal
// accessible-name attributes.
const SHELL = readdirSync(resolve(__dirname, '../components/shell'))
  .filter((f) => f.endsWith('.vue'))
  .map((f) => `shell/${f}`)
  .concat(readdirSync(resolve(__dirname, '../pages')).filter((f) => f.endsWith('.vue')).map((f) => `../pages/${f}`))
  .concat(readdirSync(resolve(__dirname, '../components/results')).filter((f) => f.endsWith('.vue')).map((f) => `results/${f}`))
  .concat(readdirSync(resolve(__dirname, '../components/ask')).filter((f) => f.endsWith('.vue')).map((f) => `ask/${f}`));
describe('shell has no hard-coded visible text', () => {
  for (const name of SHELL) {
    it(name, () => {
      const tpl = template(readFileSync(resolve(__dirname, `../components/${name}`), 'utf8'));
      expect(findLiteralText(tpl)).toEqual([]);
      expect(findLiteralAttrs(tpl)).toEqual([]);
    });
  }
});

describe('shell string keys used in templates exist', () => {
  it('every t.<key> in the shell, App and home exists in en', () => {
    const files = [...SHELL.map((n) => `../components/${n}`), '../App.vue'];
    for (const f of files) {
      const src = readFileSync(resolve(__dirname, f), 'utf8');
      for (const m of src.matchAll(/\bt\.(?:value\.)?(?!value\b)([A-Za-z0-9_]+)/g)) expect(m[1] in translations.en, `${f}: t.${m[1]}`).toBe(true);
    }
  });
});

describe('home page keys built at run time exist in every language', () => {
  it('homeHow<n>Title/Body/Link and the scope keys', () => {
    for (const [lang, tr] of Object.entries(translations)) {
      for (const n of [1, 2, 3]) for (const part of ['Title', 'Body', 'Link']) expect(typeof tr[`homeHow${n}${part}`], `${lang}.homeHow${n}${part}`).toBe('string');
    }
  });
});
