// Only http(s) URLs may become links; anything else (javascript:, data:, ...) is dropped.
export function safeUrl(u) {
  if (typeof u !== 'string') return null;
  try {
    const p = new URL(u.trim()).protocol;
    return p === 'https:' || p === 'http:' ? u.trim() : null;
  } catch {
    return null;
  }
}

export function doiUrl(doi) {
  return doi ? safeUrl(`https://doi.org/${encodeURI(String(doi).trim())}`) : null;
}
