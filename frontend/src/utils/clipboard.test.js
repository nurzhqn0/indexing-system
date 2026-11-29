import { describe, it, expect, vi } from 'vitest';
import { copyText } from './clipboard.js';

function fakeDoc({ exec = true, throws = false } = {}) {
  const ta = { style: {}, setAttribute() {}, select: vi.fn(), value: '' };
  const body = { appendChild: vi.fn(), removeChild: vi.fn() };
  const doc = {
    body,
    activeElement: { focus: vi.fn() },
    createElement: vi.fn(() => ta),
    execCommand: vi.fn(() => {
      if (throws) throw new Error('blocked');
      return exec;
    }),
  };
  return { doc, ta, body };
}

describe('copyText', () => {
  it('uses the Clipboard API when it works', async () => {
    const writeText = vi.fn().mockResolvedValue();
    const { doc } = fakeDoc();
    expect(await copyText('hi', { nav: { clipboard: { writeText } }, doc })).toBe(true);
    expect(writeText).toHaveBeenCalledWith('hi');
    expect(doc.execCommand).not.toHaveBeenCalled();
  });

  it('falls back to execCommand when the API is missing', async () => {
    const { doc, ta, body } = fakeDoc();
    expect(await copyText('hello', { nav: {}, doc })).toBe(true);
    expect(ta.value).toBe('hello');
    expect(ta.select).toHaveBeenCalled();
    expect(doc.execCommand).toHaveBeenCalledWith('copy');
    expect(body.removeChild).toHaveBeenCalledWith(ta); // the helper element is always removed
    expect(doc.activeElement.focus).toHaveBeenCalled(); // focus goes back to the button
  });

  it('falls back when the API rejects (permission denied)', async () => {
    const writeText = vi.fn().mockRejectedValue(new Error('denied'));
    const { doc } = fakeDoc();
    expect(await copyText('x', { nav: { clipboard: { writeText } }, doc })).toBe(true);
    expect(doc.execCommand).toHaveBeenCalledWith('copy');
  });

  it('reports failure when the API is missing and execCommand fails or throws', async () => {
    expect(await copyText('x', { nav: undefined, doc: fakeDoc({ exec: false }).doc })).toBe(false);
    const thrown = fakeDoc({ throws: true });
    expect(await copyText('x', { nav: {}, doc: thrown.doc })).toBe(false);
    expect(thrown.body.removeChild).toHaveBeenCalled();
  });

  it('reports failure when both are unavailable', async () => {
    expect(await copyText('x', { nav: undefined, doc: undefined })).toBe(false);
    expect(await copyText('x', { nav: {}, doc: {} })).toBe(false);
  });
});
