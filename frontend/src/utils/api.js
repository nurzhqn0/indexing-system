// Thin fetch wrapper: JSON in/out, timeouts, uniform ApiError (contract: docs/stages/F_api.md).

export class ApiError extends Error {
  constructor(status, message, position = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.position = position;
  }
}

function buildQuery(params) {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params || {})) {
    if (v === null || v === undefined || v === '') continue;
    sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : '';
}

async function errorFromResponse(res, abortErr) {
  let body = null;
  try {
    body = await res.json();
  } catch {
    return abortErr() || new ApiError(res.status, `HTTP ${res.status}`);
  }
  if (body && typeof body.detail === 'string') return new ApiError(res.status, body.detail);
  if (body && Array.isArray(body.detail)) {
    const msgs = body.detail.map((d) => d && d.msg).filter(Boolean);
    return new ApiError(res.status, msgs.length ? msgs.join('; ') : `HTTP ${res.status}`);
  }
  if (body && typeof body.error === 'string') {
    return new ApiError(res.status, body.error, body.position ?? null);
  }
  return new ApiError(res.status, `HTTP ${res.status}`);
}

// Combine signals; AbortSignal.any is missing in older browsers.
function anySignal(signals) {
  if (typeof AbortSignal.any === 'function') return AbortSignal.any(signals);
  const ctl = new AbortController();
  for (const s of signals) {
    if (s.aborted) {
      ctl.abort(s.reason);
      break;
    }
    s.addEventListener('abort', () => ctl.abort(s.reason), { once: true });
  }
  return ctl.signal;
}

async function request(url, init, timeoutMs, signal) {
  const timeoutSignal = AbortSignal.timeout(timeoutMs);
  const combined = signal ? anySignal([timeoutSignal, signal]) : timeoutSignal;
  // Caller abort wins over timeout; null when neither fired.
  const abortErr = (e) => {
    if (signal && signal.aborted) return new ApiError(0, 'aborted');
    if (timeoutSignal.aborted || (e && e.name === 'TimeoutError')) return new ApiError(0, 'timeout');
    return null;
  };
  let res;
  try {
    res = await fetch(url, { ...init, signal: combined });
  } catch (e) {
    throw abortErr(e) || new ApiError(0, 'network');
  }
  if (!res.ok) throw await errorFromResponse(res, abortErr);
  try {
    return await res.json();
  } catch {
    throw abortErr() || new ApiError(res.status, `HTTP ${res.status}`);
  }
}

export function apiGet(path, params = {}, { timeoutMs = 10000, signal } = {}) {
  return request(path + buildQuery(params), { method: 'GET' }, timeoutMs, signal);
}

export function apiPost(path, body, { timeoutMs = 45000, signal } = {}) {
  return request(
    path,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) },
    timeoutMs,
    signal
  );
}
