/**
 * components/Navbar.tsx
 * ---------------------
 * The bar at the top of every page. Shows the app name, links, and the
 * logged-in username with a "Log out" button.
 * It's added to every page through app/layout.tsx.
 */

"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useSession } from "@/hooks/useSession";
import { logout } from "@/lib/api";

export default function Navbar() {
  const { session } = useSession();
  const router = useRouter();

  // logs the user out and sends them back to the login page
  async function handleLogout() {
    try {
      await logout();
    } finally {
      router.push("/");
    }
  }

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link href="/" className="brand">
          BluePrint Stocks
        </Link>

        {session && (
          <nav className="nav-links">
            <Link href="/dashboard">My reports</Link>
            <Link href="/reports/new">New report</Link>
            <span className="muted">Signed in as {session.username}</span>
            <button className="button button-secondary" onClick={handleLogout}>
              Log out
            </button>
          </nav>
        )}
      </div>
    </header>
  );
}
