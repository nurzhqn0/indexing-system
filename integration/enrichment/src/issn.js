// ISSN normalisation and check digit (report FR-02, FR-09).

export function normalizeIssn(value) {
  const compact = String(value ?? "").replace(/[\s-]/g, "").toUpperCase();
  if (!/^\d{7}[\dX]$/.test(compact)) return null;
  return `${compact.slice(0, 4)}-${compact.slice(4)}`;
}

export function checkDigit(first7) {
  const sum = [...first7].reduce((acc, ch, i) => acc + Number(ch) * (8 - i), 0);
  const rest = (11 - (sum % 11)) % 11;
  return rest === 10 ? "X" : String(rest);
}

// Returns the normalised ISSN when format and check digit are valid, otherwise null.
export function validIssn(value) {
  const norm = normalizeIssn(value);
  if (!norm) return null;
  const digits = norm.replace("-", "");
  return checkDigit(digits.slice(0, 7)) === digits[7] ? norm : null;
}
