/**
 * components/RequireAuth.tsx
 * --------------------------
 * Wrap any page in <RequireAuth> to make it "logged-in users only".
 * If nobody is signed in, it sends them to the home page to log in.
 *
 * (The backend ALSO checks the login on every request, so this is just
 * for a nicer experience - it's not the only security.)
 */

"use client";

import { useEffect, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import { useSession } from "@/hooks/useSession";

export default function RequireAuth({ children }: { children: ReactNode }) {
  const { session, loading } = useSession();
  const router = useRouter();

  // once we know the user isn't logged in, redirect them
  useEffect(() => {
    if (!loading && !session) {
      router.replace("/");
    }
  }, [loading, session, router]);

  if (loading || !session) {
    return <p className="muted">Checking your login...</p>;
  }

  return <>{children}</>;
}
