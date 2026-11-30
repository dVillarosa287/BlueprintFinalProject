/**
 * hooks/useSession.ts
 * -------------------
 * A custom React hook that tells any component whether someone is logged in.
 *
 * Usage:
 *     const { session, loading } = useSession();
 *     session?.username  -> "alice"
 *
 * It listens for the "auth-change" event from lib/session.ts, so when you
 * log in or out, every component using this hook updates automatically.
 */

"use client";

import { useEffect, useState } from "react";
import { AUTH_CHANGE_EVENT, getSavedSession, type SavedSession } from "@/lib/session";

export function useSession() {
  const [session, setSession] = useState<SavedSession | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // reads the saved session and updates our state
    function refresh() {
      setSession(getSavedSession());
      setLoading(false);
    }

    refresh(); // 1. check right away when the page loads

    // 2. update whenever we log in/out in this tab ("auth-change")
    //    or in another tab ("storage" is fired by the browser)
    window.addEventListener(AUTH_CHANGE_EVENT, refresh);
    window.addEventListener("storage", refresh);

    // 3. stop listening when the component goes away (prevents memory leaks)
    return () => {
      window.removeEventListener(AUTH_CHANGE_EVENT, refresh);
      window.removeEventListener("storage", refresh);
    };
  }, []);

  return { session, loading };
}
