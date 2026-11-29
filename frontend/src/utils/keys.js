// Enter handling for search fields. IME composition (Kazakh/Russian/CJK keyboards) uses Enter to
// commit text: ignore it while composing (`isComposing`, or keyCode 229 which Safari reports).
export function isSubmitEnter(event, { multiline = false } = {}) {
  if (event.key !== 'Enter') return false;
  if (event.isComposing || event.keyCode === 229) return false;
  if (multiline && event.shiftKey) return false;
  return true;
}
