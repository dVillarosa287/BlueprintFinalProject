/**
 * lib/session.ts
 * --------------
 * Remembers who is logged in, in the browser.
 *
 * After logging in, the backend gives us a token. We save it in
 * localStorage (which survives page refreshes) and send it with every
 * request in lib/api.ts.
 *
 * Whenever the session changes we fire an "auth-change" event, so the
 * useSession() hook can tell every component (like the Navbar) to update.
 */

export interface SavedSession {
  token: string;
  username: string;
}

const STORAGE_KEY = "blueprint-session";
export const AUTH_CHANGE_EVENT = "auth-change";

/** Gets the saved session, or null if nobody is logged in. */
export function getSavedSession(): SavedSession | null {
  // localStorage only exists in the browser, not while Next.js builds the page
  if (typeof window === "undefined") return null;
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? (JSON.parse(raw) as SavedSession) : null;
  } catch {
    return null; // e.g. private browsing blocks storage, or the value got corrupted
  }
}

/** Saves the session after a successful login or sign-up. */
export function saveSession(session: SavedSession) {
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  } catch {
    // if storage is blocked the user just won't stay logged in after a refresh
  }
  window.dispatchEvent(new Event(AUTH_CHANGE_EVENT));
}

/** Forgets the session (logout, or when the backend says the token expired). */
export function clearSession() {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // nothing to do
  }
  window.dispatchEvent(new Event(AUTH_CHANGE_EVENT));
}
