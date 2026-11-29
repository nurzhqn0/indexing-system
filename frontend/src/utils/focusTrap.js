// Focus-trap helpers. They only use optional DOM methods (`closest`, `getClientRects`, ...),
// so they can be tested with fake nodes.
export const FOCUSABLE =
  'a[href], button, input, select, textarea, summary, [tabindex], [contenteditable="true"]';

function isRendered(el) {
  if (el.disabled || el.hidden) return false;
  if (el.getAttribute('aria-hidden') === 'true' || el.getAttribute('type') === 'hidden') return false;
  const ti = el.getAttribute('tabindex');
  if (ti !== null && Number(ti) < 0) return false;
  if (el.closest?.('[inert], [hidden]')) return false;
  // closed <details>: only its own <summary> is reachable
  const closed = el.closest?.('details:not([open])');
  if (closed && !(el.tagName === 'SUMMARY' && el.parentElement === closed)) return false;
  // display:none anywhere above (real browsers only; fakes have no getClientRects)
  if (typeof el.getClientRects === 'function' && el.getClientRects().length === 0) return false;
  return true;
}

export function getFocusable(root) {
  const list = [...root.querySelectorAll(FOCUSABLE)].filter(isRendered);
  // radio groups are one tab stop: drop unchecked radios when a radio of the same name is checked
  const checked = new Set(list.filter((el) => el.type === 'radio' && el.checked && el.name).map((el) => el.name));
  return list.filter((el) => !(el.type === 'radio' && !el.checked && el.name && checked.has(el.name)));
}

// Keeps Tab / Shift+Tab inside `root`. Returns true when it handled (prevented) the event.
export function trapTab(event, root, active = root.ownerDocument?.activeElement) {
  if (event.key !== 'Tab') return false;
  const items = getFocusable(root);
  if (!items.length) {
    event.preventDefault();
    root.focus?.();
    return true;
  }
  const first = items[0];
  const last = items[items.length - 1];
  const inside = active && root.contains(active) && active !== root;
  if (event.shiftKey && (!inside || active === first)) {
    event.preventDefault();
    last.focus();
    return true;
  }
  if (!event.shiftKey && (!inside || active === last)) {
    event.preventDefault();
    first.focus();
    return true;
  }
  return false;
}
