import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { ref, nextTick } from 'vue';
import { useDelayedFlag } from './useDelayedFlag.js';

beforeEach(() => vi.useFakeTimers());
afterEach(() => vi.useRealTimers());

describe('useDelayedFlag', () => {
  it('stays false for a fast response and turns true after the delay', async () => {
    const src = ref(false);
    const flag = useDelayedFlag(src, 300);
    src.value = true;
    await nextTick();
    vi.advanceTimersByTime(299);
    expect(flag.value).toBe(false);
    vi.advanceTimersByTime(2);
    expect(flag.value).toBe(true);
  });
  it('a response before the delay never shows the flag', async () => {
    const src = ref(true);
    const flag = useDelayedFlag(src, 300);
    vi.advanceTimersByTime(200);
    src.value = false;
    await nextTick();
    vi.advanceTimersByTime(1000);
    expect(flag.value).toBe(false);
  });
  it('turns off at once and restarts the delay for the next load', async () => {
    const src = ref(true);
    const flag = useDelayedFlag(src, 300);
    vi.advanceTimersByTime(400);
    expect(flag.value).toBe(true);
    src.value = false;
    await nextTick();
    expect(flag.value).toBe(false);
    src.value = true;
    await nextTick();
    vi.advanceTimersByTime(100);
    expect(flag.value).toBe(false);
    vi.advanceTimersByTime(250);
    expect(flag.value).toBe(true);
  });
});
