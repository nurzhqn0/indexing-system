import { describe, it, expect } from 'vitest';
import { buildDocTitle } from './docTitle.js';

describe('buildDocTitle', () => {
  it('uses the page title without a detail name', () => {
    expect(buildDocTitle('Articles', 'KZ Scholar')).toBe('Articles · KZ Scholar');
    expect(buildDocTitle('Articles', 'KZ Scholar', '   ')).toBe('Articles · KZ Scholar');
    expect(buildDocTitle('Articles', 'KZ Scholar', null)).toBe('Articles · KZ Scholar');
  });
  it('prefers the detail name and keeps the app suffix', () => {
    expect(buildDocTitle('Article', 'KZ Scholar', 'Aitkozha, Zhangeldi')).toBe('Aitkozha, Zhangeldi · KZ Scholar');
  });
  it('collapses whitespace and shortens very long titles', () => {
    expect(buildDocTitle('A', 'App', 'one \n  two')).toBe('one two · App');
    const long = buildDocTitle('A', 'App', 'x'.repeat(200));
    expect(long.endsWith('… · App')).toBe(true);
    expect(long.length).toBeLessThan(90);
  });
});
