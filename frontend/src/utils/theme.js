// Theme preference: 'light' | 'dark' | 'system'. Persisted in localStorage, applied as
// data-theme on <html>. 'system' removes the attribute so prefers-color-scheme decides.
export const THEME_KEY = 'kzss.theme';
const VALID = ['light', 'dark', 'system'];

export function normalizeTheme(value) {
  return VALID.includes(value) ? value : 'system';
}

function storage() {
  try {
    return globalThis.localStorage || null;
  } catch {
    return null;
  }
}

export function getTheme() {
  try {
    return normalizeTheme(storage()?.getItem(THEME_KEY));
  } catch {
    return 'system';
  }
}

export function applyTheme(theme = getTheme()) {
  const root = globalThis.document?.documentElement;
  if (!root) return;
  const value = normalizeTheme(theme);
  if (value === 'system') root.removeAttribute('data-theme');
  else root.setAttribute('data-theme', value);
}

export function setTheme(theme) {
  const value = normalizeTheme(theme);
  try {
    storage()?.setItem(THEME_KEY, value);
  } catch {
    // storage unavailable (private mode, quota): still apply for this session
  }
  applyTheme(value);
  return value;
}
