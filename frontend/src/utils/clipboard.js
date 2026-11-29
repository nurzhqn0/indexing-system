// Copy text to the clipboard. Resolves true on success and false when nothing worked; never throws.
// `nav` and `doc` are injectable for tests. The Clipboard API is tried first (it needs a secure context
// and a permission); the fallback is a hidden textarea and document.execCommand('copy').
function fallbackCopy(text, doc) {
  if (!doc || !doc.body || typeof doc.createElement !== 'function' || typeof doc.execCommand !== 'function') return false;
  const ta = doc.createElement('textarea');
  ta.value = text;
  ta.setAttribute('readonly', '');
  ta.setAttribute('aria-hidden', 'true');
  ta.style.position = 'fixed';
  ta.style.top = '0';
  ta.style.opacity = '0';
  const active = doc.activeElement;
  doc.body.appendChild(ta);
  try {
    ta.select();
    return doc.execCommand('copy') === true;
  } catch {
    return false;
  } finally {
    doc.body.removeChild(ta);
    if (active && typeof active.focus === 'function') active.focus();
  }
}

export async function copyText(text, { nav = globalThis.navigator, doc = globalThis.document } = {}) {
  if (nav && nav.clipboard && typeof nav.clipboard.writeText === 'function') {
    try {
      await nav.clipboard.writeText(text);
      return true;
    } catch {
      // fall through to the legacy path
    }
  }
  return fallbackCopy(text, doc);
}
