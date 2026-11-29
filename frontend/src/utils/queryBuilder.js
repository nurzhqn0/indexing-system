// Query builder: templates that the advanced search field can insert at the caret.
export const QUERY_TEMPLATES = ['TITLE()', 'AUTH()', 'PUBYEAR >', 'LANGUAGE()', 'SRCTITLE()', 'AND', 'OR', 'AND NOT'];

const clamp = (n, lo, hi) => Math.min(Math.max(Number.isFinite(n) ? n : hi, lo), hi);

// Insert `template` into `value` replacing the selection [selStart, selEnd]. Returns the new value and the
// caret offset: inside the parentheses for `X()` templates, after a trailing space for operators.
// A space is added before the template when the text before it does not already end in a space or "(".
export function insertAtCaret(value, selStart, selEnd, template) {
  const v = String(value ?? '');
  const a = clamp(Math.min(selStart, selEnd), 0, v.length);
  const b = clamp(Math.max(selStart, selEnd), 0, v.length);
  const before = v.slice(0, a);
  let after = v.slice(b);
  const lead = before !== '' && !/[\s(]$/.test(before) ? ' ' : '';
  const isField = template.endsWith(')');
  let inserted = lead + template;
  let caret = before.length + inserted.length;
  if (isField) {
    caret -= 1; // between the parentheses
  } else {
    inserted += ' ';
    caret += 1;
    after = after.replace(/^\s/, ''); // the space we add replaces one the user already had
  }
  return { value: before + inserted + after, caret };
}
