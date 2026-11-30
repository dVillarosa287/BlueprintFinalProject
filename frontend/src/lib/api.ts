/**
 * lib/api.ts
 * ----------
 * All the functions that talk to our FastAPI backend live here.
 * Pages just call things like `login(...)` or `getReport(id)` and don't
 * have to worry about URLs, headers, or tokens.
 */

import { clearSession, getSavedSession, saveSession } from "./session";
import type { AuthResponse, Report, ReportInput, ReportWithAnalysis } from "@/types/report";

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/**
 * The one function that actually calls fetch().
 * If we're logged in, it adds our token in the Authorization header so the
 * backend knows who we are. If the server sends back an error, we throw it
 * with the server's message.
 */
async function apiRequest<T>(path: string, options: RequestInit = {}): Promise<T> {
  const session = getSavedSession();

  let response: Response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        ...(session ? { Authorization: `Bearer ${session.token}` } : {}),
        ...(options.headers ?? {}),
      },
    });
  } catch {
    throw new Error("Can't reach the backend. Is it running? (./run.sh)");
  }

  // 204 = "No Content" (logout sends this), so there's no JSON to read
  if (response.status === 204) {
    return null as T;
  }

  const body = await response.json().catch(() => null);

  // 401 on a normal request means our token expired -> log out locally
  if (response.status === 401 && session && !path.startsWith("/api/auth/login")) {
    clearSession();
  }

  if (!response.ok) {
    throw new Error(readErrorMessage(body, response.status));
  }
  return body as T;
}

/**
 * FastAPI sends errors in two shapes:
 *   { detail: "some message" }                      <- our own errors
 *   { detail: [{ msg: "...", loc: [...] }, ...] }   <- validation errors (422)
 * This turns either one into a readable sentence for the user.
 */
function readErrorMessage(body: unknown, status: number): string {
  const detail = (body as { detail?: unknown } | null)?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => String(item.msg).replace(/^Value error, /, "")).join(" ");
  }
  return `Request failed (status ${status}).`;
}

// ---------------------------------------------------------------------
// Accounts (match backend/app/routers/auth_routes.py)
// ---------------------------------------------------------------------

/** Makes a new account. On success we're logged in right away. */
export async function signUp(username: string, password: string) {
  const result = await apiRequest<AuthResponse>("/api/auth/signup", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  saveSession({ token: result.token, username: result.user.username });
}

/** Logs in with an existing username + password. */
export async function login(username: string, password: string) {
  const result = await apiRequest<AuthResponse>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
  saveSession({ token: result.token, username: result.user.username });
}

/** Logs out: tells the backend to delete the token, then forgets it here. */
export async function logout() {
  try {
    await apiRequest<null>("/api/auth/logout", { method: "POST" });
  } finally {
    clearSession(); // forget it locally even if the backend call failed
  }
}

// ---------------------------------------------------------------------
// Reports (match backend/app/routers/reports.py)
// ---------------------------------------------------------------------

/** Gets all of my reports for the dashboard. */
export function listReports() {
  return apiRequest<Report[]>("/api/reports");
}

/** Gets one report + its latest analysis. */
export function getReport(id: string) {
  return apiRequest<ReportWithAnalysis>(`/api/reports/${id}`);
}

/** Creates a report. The backend runs the first analysis right away. */
export function createReport(input: ReportInput) {
  return apiRequest<ReportWithAnalysis>("/api/reports", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

/** Saves edits to a report. The backend re-runs the analysis if the ticker/dates changed. */
export function updateReport(id: string, input: Partial<ReportInput>) {
  return apiRequest<ReportWithAnalysis>(`/api/reports/${id}`, {
    method: "PATCH",
    body: JSON.stringify(input),
  });
}
