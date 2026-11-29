import { ref } from 'vue';
import { apiGet } from '../utils/api.js';
import { errorText } from '../utils/errors.js';

// One GET per call of load(): the previous request is aborted and its answer ignored (stale responses never
// overwrite newer ones). error = { status, text } so a page can tell 404 from the rest.
export function useDetail(getPath, t, onReset = () => {}) {
  const data = ref(null);
  const loading = ref(false);
  const error = ref(null);
  let ctl = null;

  async function load() {
    if (ctl) ctl.abort();
    ctl = new AbortController();
    const mine = ctl;
    data.value = null;
    error.value = null;
    onReset();
    loading.value = true;
    try {
      const res = await apiGet(getPath(), {}, { timeoutMs: 30000, signal: mine.signal });
      if (mine === ctl) data.value = res;
    } catch (e) {
      if (mine === ctl && e.message !== 'aborted') error.value = { status: e.status ?? 0, text: errorText(t(), e) };
    } finally {
      if (mine === ctl) loading.value = false;
    }
  }
  const abort = () => ctl && ctl.abort();
  return { data, loading, error, load, abort };
}
