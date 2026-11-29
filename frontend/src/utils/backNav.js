// Is there an earlier entry of this app to go back to? The Navigation API (same-origin entries only) is
// preferred; elsewhere history.length > 1 is the best available hint.
export function canGoBack(win = globalThis.window) {
  if (!win) return false;
  if (win.navigation && typeof win.navigation.canGoBack === 'boolean') return win.navigation.canGoBack;
  return !!win.history && win.history.length > 1;
}
