import { describe, it, expect, vi } from 'vitest';
import { getFocusable, trapTab } from './focusTrap.js';
import { isSubmitEnter } from './keys.js';

function node(attrs = {}) {
  return { ...attrs, getAttribute: (k) => (k in attrs ? attrs[k] : null), focus: vi.fn() };
}
function makeRoot(children) {
  const root = node();
  root.querySelectorAll = () => children;
  root.contains = (n) => children.includes(n);
  root.ownerDocument = { activeElement: null };
  return root;
}
const ev = (shiftKey = false, key = 'Tab') => ({ key, shiftKey, preventDefault: vi.fn() });

describe('getFocusable', () => {
  it('skips disabled, hidden, aria-hidden, hidden inputs and tabindex=-1', () => {
    const ok = node();
    const root = makeRoot([
      ok,
      node({ disabled: true }),
      node({ hidden: true }),
      node({ 'aria-hidden': 'true' }),
      node({ type: 'hidden' }),
      node({ tabindex: '-1' }),
      node({ tabindex: '0' }),
    ]);
    expect(getFocusable(root)).toHaveLength(2);
    expect(getFocusable(root)[0]).toBe(ok);
  });
});

describe('getFocusable (rendering rules)', () => {
  const withClosest = (attrs, hits = []) => ({ ...node(attrs), closest: (sel) => (hits.includes(sel) ? {} : null) });
  it('skips elements inside [inert]/[hidden], closed details and display:none', () => {
    const ok = node();
    const root = makeRoot([
      ok,
      withClosest({}, ['[inert], [hidden]']),
      withClosest({}, ['details:not([open])']),
      { ...node(), getClientRects: () => [] },
      { ...node(), getClientRects: () => [{}] },
    ]);
    expect(getFocusable(root)).toHaveLength(2);
  });
  it('keeps the summary of a closed details', () => {
    const details = {};
    const summary = { ...withClosest({}, ['details:not([open])']), tagName: 'SUMMARY', parentElement: details };
    summary.closest = (sel) => (sel === 'details:not([open])' ? details : null);
    expect(getFocusable(makeRoot([summary]))).toHaveLength(1);
  });
  it('treats a radio group as one tab stop', () => {
    const r1 = node({ type: 'radio', name: 'g', checked: false });
    const r2 = node({ type: 'radio', name: 'g', checked: true });
    const r3 = node({ type: 'radio', name: 'g', checked: false });
    const other = node({ type: 'radio', name: 'h', checked: false });
    expect(getFocusable(makeRoot([r1, r2, r3, other]))).toEqual([r2, other]);
  });
});

describe('trapTab', () => {
  const a = node(), b = node(), c = node();
  it('wraps Tab from last to first', () => {
    const root = makeRoot([a, b, c]);
    const e = ev();
    expect(trapTab(e, root, c)).toBe(true);
    expect(e.preventDefault).toHaveBeenCalled();
    expect(a.focus).toHaveBeenCalled();
  });
  it('wraps Shift+Tab from first to last', () => {
    const root = makeRoot([a, b, c]);
    const e = ev(true);
    expect(trapTab(e, root, a)).toBe(true);
    expect(c.focus).toHaveBeenCalled();
  });
  it('leaves Tab in the middle to the browser', () => {
    const root = makeRoot([a, b, c]);
    expect(trapTab(ev(), root, b)).toBe(false);
    expect(trapTab(ev(true), root, b)).toBe(false);
  });
  it('pulls focus back in when it is outside or on the root', () => {
    const root = makeRoot([a, b, c]);
    const outside = node();
    const e1 = ev();
    expect(trapTab(e1, root, outside)).toBe(true);
    const e2 = ev(true);
    expect(trapTab(e2, root, root)).toBe(true);
  });
  it('keeps focus on the root when nothing is focusable', () => {
    const root = makeRoot([]);
    const e = ev();
    expect(trapTab(e, root, null)).toBe(true);
    expect(root.focus).toHaveBeenCalled();
  });
  it('ignores other keys', () => {
    expect(trapTab(ev(false, 'Enter'), makeRoot([a]), a)).toBe(false);
  });
});

describe('isSubmitEnter', () => {
  const k = (o) => ({ key: 'Enter', ...o });
  it('submits on plain Enter', () => expect(isSubmitEnter(k({}))).toBe(true));
  it('ignores other keys', () => expect(isSubmitEnter({ key: 'a' })).toBe(false));
  it('ignores Enter while composing (IME)', () => {
    expect(isSubmitEnter(k({ isComposing: true }))).toBe(false);
    expect(isSubmitEnter(k({ keyCode: 229 }))).toBe(false);
  });
  it('Shift+Enter is a newline only in multiline mode', () => {
    expect(isSubmitEnter(k({ shiftKey: true }), { multiline: true })).toBe(false);
    expect(isSubmitEnter(k({ shiftKey: true }))).toBe(true);
    expect(isSubmitEnter(k({}), { multiline: true })).toBe(true);
  });
});
