/**
 * components/LoginForm.tsx
 * ------------------------
 * One form that does both "Log in" and "Create account".
 * A link at the bottom switches between the two modes.
 *
 * On success it sends the user to their dashboard.
 */

"use client";

import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { login, signUp } from "@/lib/api";

type Mode = "login" | "signup";

export default function LoginForm() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("login");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isSignup = mode === "signup";

  // flips between "log in" and "create account", clearing old errors
  function switchMode() {
    setMode(isSignup ? "login" : "signup");
    setError(null);
    setConfirmPassword("");
  }

  // runs when the form is submitted
  async function handleSubmit(event: FormEvent) {
    event.preventDefault(); // stop the browser from reloading the page

    // quick checks before bothering the backend (the backend checks again)
    if (isSignup && password.length < 8) {
      setError("Password must be at least 8 characters.");
      return;
    }
    if (isSignup && password !== confirmPassword) {
      setError("The two passwords don't match.");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      if (isSignup) {
        await signUp(username.trim(), password);
      } else {
        await login(username.trim(), password);
      }
      router.push("/dashboard");
    } catch (err) {
      // e.g. "Incorrect username or password." or "That username is already taken."
      setError(err instanceof Error ? err.message : "Something went wrong.");
      setSubmitting(false);
    }
  }

  return (
    <form className="form" onSubmit={handleSubmit}>
      <h2>{isSignup ? "Create an account" : "Log in"}</h2>

      <label>
        Username
        <input
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
          required
          maxLength={30}
        />
      </label>

      <label>
        Password
        <input
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete={isSignup ? "new-password" : "current-password"}
          required
        />
      </label>

      {/* only show "confirm password" when signing up */}
      {isSignup && (
        <label>
          Confirm password
          <input
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            autoComplete="new-password"
            required
          />
        </label>
      )}

      {isSignup && <p className="muted">3-30 characters (letters, numbers, _). Password: 8+ characters.</p>}
      {error && <p className="error-text">{error}</p>}

      <button className="button" type="submit" disabled={submitting}>
        {submitting ? "Please wait..." : isSignup ? "Create account" : "Log in"}
      </button>

      <p className="muted">
        {isSignup ? "Already have an account?" : "New here?"}{" "}
        <button type="button" className="link-button" onClick={switchMode}>
          {isSignup ? "Log in" : "Create an account"}
        </button>
      </p>
    </form>
  );
}
