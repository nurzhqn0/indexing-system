import { describe, it, expect } from 'vitest';
import { readFileSync, existsSync, statSync, readdirSync } from 'node:fs';

const base = readFileSync(new URL('./base.css', import.meta.url), 'utf8');
const fontsDir = new URL('../../public/fonts/', import.meta.url);

const faces = [...base.matchAll(/@font-face\s*\{([^}]*)\}/g)].map((m) => {
  const b = m[1];
  return {
    family: b.match(/font-family:\s*'([^']+)'/)[1],
    file: b.match(/url\('\/fonts\/([^']+)'\)/)[1],
    swap: /font-display:\s*swap/.test(b),
    ranges: b.match(/unicode-range:\s*([^;]+);/)[1].split(',').map((r) => {
      const [a, z = a] = r.trim().replace(/U\+/g, '').split('-');
      return [parseInt(a, 16), parseInt(z, 16)];
    }),
  };
});
const covers = (face, ch) => face.ranges.some(([a, z]) => ch.codePointAt(0) >= a && ch.codePointAt(0) <= z);

describe('self-hosted fonts', () => {
  it('declares 4 subsets for each family, with font-display: swap', () => {
    for (const fam of ['Inter', 'Source Serif 4']) {
      const f = faces.filter((x) => x.family === fam);
      expect(f.map((x) => x.file.replace(/^.*?-|\.woff2$/g, '')).sort()).toEqual(
        ['cyrillic', 'cyrillic-ext', 'latin', 'latin-ext'],
      );
      expect(f.every((x) => x.swap)).toBe(true);
    }
  });

  it('every referenced font file exists in public/fonts', () => {
    for (const f of faces) expect(existsSync(new URL(f.file, fontsDir)), f.file).toBe(true);
  });

  it('licences are present and total size stays under 600 KB', () => {
    for (const l of ['OFL-Inter.txt', 'OFL-SourceSerif4.txt']) expect(existsSync(new URL(l, fontsDir)), l).toBe(true);
    const total = readdirSync(fontsDir).reduce((s, n) => s + statSync(new URL(n, fontsDir)).size, 0);
    expect(total).toBeLessThan(600 * 1024);
  });

  it('every Kazakh letter is covered by some subset of each family', () => {
    for (const ch of [...'әғқңөұүһіӘҒҚҢӨҰҮҺІ']) {
      for (const fam of ['Inter', 'Source Serif 4']) {
        expect(faces.some((f) => f.family === fam && covers(f, ch)), `${fam} ${ch}`).toBe(true);
      }
    }
  });

  it('cyrillic-ext carries the Kazakh-specific letters (cyrillic carries ұ ү-adjacent U+04B0/04B1 and і)', () => {
    for (const fam of ['Inter', 'Source Serif 4']) {
      const ext = faces.find((f) => f.family === fam && /cyrillic-ext/.test(f.file));
      const cyr = faces.find((f) => f.family === fam && /cyrillic\.woff2/.test(f.file));
      for (const ch of [...'әғқңөүһӘҒҚҢӨҮҺ']) expect(covers(ext, ch), `${fam} ext ${ch}`).toBe(true);
      for (const ch of [...'ұҰіІ']) expect(covers(cyr, ch), `${fam} cyr ${ch}`).toBe(true);
    }
  });
});

describe('base.css does not leak into the legacy UI', () => {
  it('element-level selectors are scoped to html.ds', () => {
    const rules = base.replace(/\/\*[\s\S]*?\*\//g, '').replace(/@font-face\s*\{[^}]*\}/g, '');
    const selectors = [...rules.matchAll(/(?:^|[}{])\s*([^{}@]+)\{/g)].map((m) => m[1].trim());
    for (const sel of selectors.flatMap((s) => s.split(',').map((x) => x.trim()))) {
      if (!sel || /^(from|to|\d+%)$/.test(sel)) continue;
      expect(sel.startsWith('.') || sel.startsWith('html.ds') || sel.startsWith(':where(html.ds)'), `unscoped selector: ${sel}`).toBe(true);
    }
  });
});
