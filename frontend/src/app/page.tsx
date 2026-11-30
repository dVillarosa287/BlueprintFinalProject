/**
 * app/page.tsx  ->  the home page at "/"
 * --------------------------------------
 * If you're not logged in, it shows the log in / create account form.
 * If you are logged in, it sends you straight to your dashboard.
 */

"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import LoginForm from "@/components/LoginForm";
import { useSession } from "@/hooks/useSession";

export default function HomePage() {
  const { session, loading } = useSession();
  const router = useRouter();

  // already logged in? skip the login screen
  useEffect(() => {
    if (!loading && session) {
      router.replace("/dashboard");
    }
  }, [loading, session, router]);

  if (loading || session) {
    return <p className="muted">Loading...</p>;
  }

  return (
    <section className="card hero">
      <h1>Stock performance &amp; risk reports</h1>
      <p>
        Pick a ticker and we&apos;ll pull its price history from Yahoo Finance and calculate its all-time
        return, CAGR, volatility, max drawdown, Value at Risk, Sharpe ratio and beta. Your reports are
        saved to your account so you can come back and edit them.
      </p>
      <LoginForm />
    </section>
  );
}
