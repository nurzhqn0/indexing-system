// Map an ApiError to a localized string (t = active translations object).
export function errorText(t, err) {
  const status = err && err.status;
  if (status === 0) {
    if (err.message === 'timeout') return t.errTimeout;
    if (err.message === 'aborted') return '';
    return t.errNetwork;
  }
  if (status === 404) return t.errNotFound;
  if (status === 400 || status === 422) return err.message || t.errServer;
  return t.errServer;
}
