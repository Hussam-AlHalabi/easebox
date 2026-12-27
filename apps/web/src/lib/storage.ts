/**
 * Small wrappers around localStorage.
 *
 * Storage can be unavailable (private browsing, blocked cookies) and may throw,
 * so every call is guarded. Only light conveniences are stored, never anything
 * the app needs in order to work.
 */
export function readStored(key: string): string | null {
  try {
    return window.localStorage.getItem(key);
  } catch {
    return null;
  }
}

export function writeStored(key: string, value: string): void {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    // Not being able to remember a preference is fine.
  }
}
