// "Why this result": per-method ranks from the API -> i18n key of one plain sentence per method.
export const RANK_METHODS = ['M1', 'M2', 'M3e', 'M3g'];

export function whyEntries(ranks) {
  const r = ranks && typeof ranks === 'object' ? ranks : {};
  const known = RANK_METHODS.filter((m) => Number.isInteger(r[m]) && r[m] > 0).map((m) => ({ method: m, rank: r[m], key: `why${m}` }));
  const other = Object.keys(r).filter((m) => !RANK_METHODS.includes(m) && Number.isInteger(r[m]) && r[m] > 0)
    .map((m) => ({ method: m, rank: r[m], key: 'whyOther' }));
  return [...known, ...other];
}
