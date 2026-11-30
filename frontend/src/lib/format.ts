/**
 * lib/format.ts
 * -------------
 * Small helper functions for showing numbers nicely.
 * The backend sends raw numbers (0.153), and these turn them into
 * things people can read ("15.30%"). If a number is missing we show "—".
 */

const EMPTY = "—";

/** 0.1534 -> "15.34%"  (set showPlus to get "+15.34%") */
export function formatPercent(value: number | null | undefined, showPlus = false): string {
  if (value === null || value === undefined || Number.isNaN(value)) return EMPTY;
  const text = `${(value * 100).toFixed(2)}%`;
  return showPlus && value > 0 ? `+${text}` : text;
}

/** 1.23456 -> "1.23" */
export function formatNumber(value: number | null | undefined, digits = 2): string {
  if (value === null || value === undefined || Number.isNaN(value)) return EMPTY;
  return value.toFixed(digits);
}

/** 1234.5 -> "$1,234.50" */
export function formatMoney(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return EMPTY;
  return value.toLocaleString("en-US", { style: "currency", currency: "USD" });
}

/** "2024-03-05" or a full timestamp -> "Mar 5, 2024" */
export function formatDate(value: string | null | undefined): string {
  if (!value) return EMPTY;
  // plain dates (no time) get parsed as UTC, so we add a time to avoid
  // the date showing up one day early in US timezones
  const date = value.length === 10 ? new Date(`${value}T12:00:00`) : new Date(value);
  return date.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}

/** Picks a CSS class so good numbers show green and bad numbers show red. */
export function colorClass(value: number | null | undefined): string {
  if (value === null || value === undefined || value === 0) return "";
  return value > 0 ? "positive" : "negative";
}
