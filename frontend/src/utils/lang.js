// UI language: 'kk' | 'ru' | 'en', persisted under kzss.lang and mirrored to <html lang>.
export const LANG_KEY = 'kzss.lang';
export const LANGS = ['kk', 'ru', 'en'];
export const DEFAULT_LANG = 'en';

export function normalizeLang(value) {
  return LANGS.includes(value) ? value : DEFAULT_LANG;
}

function storage() {
  try {
    return globalThis.localStorage || null;
  } catch {
    return null;
  }
}

export function getLang() {
  try {
    return normalizeLang(storage()?.getItem(LANG_KEY));
  } catch {
    return DEFAULT_LANG;
  }
}

export function setLang(lang) {
  const value = normalizeLang(lang);
  try {
    storage()?.setItem(LANG_KEY, value);
  } catch {
    // storage unavailable: still applied for this session
  }
  const root = globalThis.document?.documentElement;
  if (root) root.setAttribute('lang', value);
  return value;
}

const NAME_KEYS = { en: 'langEn', ru: 'langRu', kk: 'langKk' };
// Name of a content language in the UI language; an unknown code is shown in capitals.
export const langName = (t, code) => t[NAME_KEYS[String(code).toLowerCase()]] || String(code).toUpperCase();
