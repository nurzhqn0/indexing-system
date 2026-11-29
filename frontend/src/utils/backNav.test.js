import { describe, it, expect } from 'vitest';
import { canGoBack } from './backNav.js';

describe('canGoBack', () => {
  it('trusts the Navigation API when present', () => {
    expect(canGoBack({ navigation: { canGoBack: true }, history: { length: 1 } })).toBe(true);
    expect(canGoBack({ navigation: { canGoBack: false }, history: { length: 9 } })).toBe(false);
  });
  it('falls back to history.length', () => {
    expect(canGoBack({ history: { length: 3 } })).toBe(true);
    expect(canGoBack({ history: { length: 1 } })).toBe(false);
  });
  it('is false without a window', () => {
    expect(canGoBack(null)).toBe(false);
    expect(canGoBack({})).toBe(false);
  });
});
