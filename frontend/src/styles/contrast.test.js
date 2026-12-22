import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';

const full = readFileSync(new URL('./tokens.css', import.meta.url), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
const reducedBlock = full.match(/@media \(prefers-reduced-motion: reduce\)\s*\{[\s\S]*$/)[0];
const css = full.replace(reducedBlock, ''); // theme/scale parsing must not see the reduced-motion :root

// --- tiny parser: collect `--name: value;` declarations of every block with the given selector ---
function declsFor(selector) {
  const out = {};
  const re = new RegExp(`(?:^|[\\s}])${selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`, 'g');
  let m;
  while ((m = re.exec(css))) {
    for (const d of m[1].matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) out[d[1]] = d[2].trim();
  }
  return out;
}

const light = declsFor(':root');
const darkAttr = declsFor(":root[data-theme='dark']");
const darkMedia = declsFor(":root:not([data-theme='light'])");

function resolve(vars, name, depth = 0) {
  let v = vars[name];
  if (v === undefined) throw new Error(`undefined token ${name}`);
  if (depth > 10) throw new Error(`var() loop at ${name}`);
  const ref = v.match(/^var\((--[\w-]+)\)$/);
  return ref ? resolve(vars, ref[1], depth + 1) : v;
}

function hexToRgb(hex) {
  const h = hex.replace('#', '');
  if (!/^[0-9a-f]{6}$/i.test(h)) throw new Error(`not a 6-digit hex: ${hex}`);
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
}
function luminance([r, g, b]) {
  const f = (c) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
}
function ratio(a, b) {
  const [l1, l2] = [luminance(hexToRgb(a)), luminance(hexToRgb(b))].sort((x, y) => y - x);
  return (l1 + 0.05) / (l2 + 0.05);
}

const themes = {
  light,
  dark: { ...light, ...darkAttr },
};

const TEXT = [
  ['fg', 'bg'], ['fg', 'surface'], ['fg', 'surface-2'],
  ['fg-muted', 'bg'], ['fg-muted', 'surface'], ['fg-muted', 'surface-2'],
  ['on-primary', 'primary'], ['on-accent', 'accent'], ['on-danger', 'danger'],
  ['link', 'bg'], ['link', 'surface'],
  ['placeholder', 'bg'], ['placeholder', 'surface'],
  ['on-primary', 'primary-hover'], ['on-primary', 'primary-active'],
  ['on-header', 'header'], ['on-header', 'header-hover'], ['on-header', 'header-active'],
  ['on-accent', 'accent-hover'], ['on-accent', 'accent-active'],
  ['success-fg', 'success-bg'], ['warning-fg', 'warning-bg'], ['danger-fg', 'danger-bg'],
  // U1 components: danger hover fill, secondary button on hover fill, error text on surface
  ['on-danger', 'danger-fg'], ['primary', 'surface-2'], ['danger-fg', 'surface'], ['bg', 'fg'],
];
const UI = [
  ['focus', 'bg'], ['focus', 'surface'], ['focus-on-primary', 'primary'], ['focus-on-header', 'header'],
  ['border-strong', 'bg'], ['border-strong', 'surface'], ['border-strong', 'surface-2'],
  ['disabled-fg', 'disabled-bg'], ['primary', 'bg'], ['primary', 'surface'],
  ['success', 'surface'], ['warning', 'surface'], ['danger', 'surface'],
];

describe('tokens.css parsing', () => {
  it('finds both themes', () => {
    expect(Object.keys(light).length).toBeGreaterThan(80);
    expect(darkAttr['--color-bg']).toBeDefined();
  });

  it('dark via media query is identical to dark via [data-theme]', () => {
    expect(darkMedia).toEqual(darkAttr);
  });

  it('dark overrides exactly the semantic colour tokens it should', () => {
    for (const k of Object.keys(darkAttr)) expect(light[k], k).toBeDefined();
  });

  it('warning is a different colour from accent in both themes', () => {
    for (const vars of Object.values(themes)) {
      expect(resolve(vars, '--color-warning').toLowerCase()).not.toBe(resolve(vars, '--color-accent').toLowerCase());
    }
  });

  it('spec base colours are used in light', () => {
    const r = (n) => resolve(light, `--color-${n}`).toLowerCase();
    expect(r('primary')).toBe('#1e3a5f');
    expect(r('link')).toBe('#2563eb');
    expect(r('accent')).toBe('#a16207');
    expect(r('bg')).toBe('#f8fafc');
    expect(r('fg')).toBe('#0f172a');
    expect(r('surface')).toBe('#ffffff');
    expect(r('fg-muted')).toBe('#475569');
    expect(r('border')).toBe('#cbd5e1');
    expect(r('danger')).toBe('#dc2626');
  });
});

describe.each(Object.entries(themes))('WCAG contrast, %s theme', (_name, vars) => {
  const c = (n) => resolve(vars, `--color-${n}`);
  it.each(TEXT)('text %s on %s >= 4.5:1', (fg, bg) => {
    expect(ratio(c(fg), c(bg))).toBeGreaterThanOrEqual(4.5);
  });
  it.each(UI)('ui %s vs %s >= 3:1', (fg, bg) => {
    expect(ratio(c(fg), c(bg))).toBeGreaterThanOrEqual(3);
  });
});

describe('tokens.css scales', () => {
  it('spacing is on a 4px grid', () => {
    for (let i = 1; i <= 12; i++) {
      const px = parseInt(light[`--space-${i}`], 10);
      expect(px % 4, `--space-${i}`).toBe(0);
    }
  });
  it('motion durations and reduced-motion override exist', () => {
    expect(light['--dur-fast']).toBe('150ms');
    expect(light['--dur-base']).toBe('200ms');
    expect(light['--dur-slow']).toBe('250ms');
    expect(reducedBlock).toMatch(/:root\s*\{[^}]*--dur-fast:\s*0\.01ms[^}]*--dur-base:\s*0\.01ms[^}]*--dur-slow:\s*0\.01ms/);
  });
  it('control height is 40px and z-index scale is set', () => {
    expect(light['--control-h']).toBe('40px');
    expect(['base', 'raised', 'dropdown', 'sticky', 'modal', 'toast'].map((k) => light[`--z-${k}`])).toEqual(
      ['0', '10', '20', '40', '100', '1000'],
    );
  });
});
