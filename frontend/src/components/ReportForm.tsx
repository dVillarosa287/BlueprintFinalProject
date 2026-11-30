/**
 * components/ReportForm.tsx
 * -------------------------
 * The form for creating AND editing a report. We reuse the same form for
 * both pages (reports/new and reports/[id]/edit) so we don't write it twice.
 *
 * Props:
 *   initialValues -> pre-fills the form (used when editing)
 *   submitLabel   -> text on the button ("Create report" / "Save changes")
 *   onSubmit      -> what to do with the data when the form is submitted
 */

"use client";

import { useState, type FormEvent } from "react";
import type { ReportInput } from "@/types/report";

interface ReportFormProps {
  initialValues?: Partial<ReportInput>;
  submitLabel: string;
  onSubmit: (values: ReportInput) => Promise<void>;
}

// what an empty form looks like
const DEFAULT_VALUES: ReportInput = {
  title: "",
  ticker: "",
  benchmark: "SPY",
  start_date: null,
  end_date: null,
  risk_free_rate: 0.04,
  notes: null,
};

export default function ReportForm({ initialValues, submitLabel, onSubmit }: ReportFormProps) {
  const start = { ...DEFAULT_VALUES, ...initialValues };

  // each input has its own piece of state. Dates/notes use "" in the inputs
  // because HTML inputs can't hold null.
  const [title, setTitle] = useState(start.title);
  const [ticker, setTicker] = useState(start.ticker);
  const [benchmark, setBenchmark] = useState(start.benchmark);
  const [startDate, setStartDate] = useState(start.start_date ?? "");
  const [endDate, setEndDate] = useState(start.end_date ?? "");
  // shown as a percent (4) in the form, but sent as a decimal (0.04)
  const [riskFreePercent, setRiskFreePercent] = useState(String(+(start.risk_free_rate * 100).toFixed(2)));
  const [notes, setNotes] = useState(start.notes ?? "");

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // runs when the user clicks the submit button
  async function handleSubmit(event: FormEvent) {
    event.preventDefault(); // stop the browser from reloading the page

    // quick checks in the browser so the user gets instant feedback
    if (startDate && endDate && startDate >= endDate) {
      setError("Start date must be before the end date.");
      return;
    }
    const riskFree = Number(riskFreePercent);
    if (Number.isNaN(riskFree) || riskFree < 0 || riskFree >= 100) {
      setError("Risk-free rate must be a percent between 0 and 100.");
      return;
    }

    setSubmitting(true);
    setError(null);
    try {
      await onSubmit({
        title: title.trim(),
        ticker: ticker.trim().toUpperCase(),
        benchmark: benchmark.trim().toUpperCase() || "SPY",
        start_date: startDate || null, // empty = all-time
        end_date: endDate || null, // empty = up to today
        risk_free_rate: riskFree / 100,
        notes: notes.trim() || null,
      });
    } catch (err) {
      // shows the backend's message (like "No price data found for 'XYZ'")
      setError(err instanceof Error ? err.message : "Something went wrong.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form className="card form" onSubmit={handleSubmit}>
      <label>
        Report title
        <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Apple long-term review" required maxLength={120} />
      </label>

      <div className="form-row">
        <label>
          Ticker
          <input value={ticker} onChange={(e) => setTicker(e.target.value)} placeholder="AAPL" required maxLength={15} />
        </label>
        <label>
          Benchmark (for beta)
          <input value={benchmark} onChange={(e) => setBenchmark(e.target.value)} placeholder="SPY" maxLength={15} />
        </label>
      </div>

      <div className="form-row">
        <label>
          Start date (blank = all-time)
          <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
        </label>
        <label>
          End date (blank = today)
          <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
        </label>
      </div>

      <label>
        Risk-free rate (% per year, used for the Sharpe ratio)
        <input type="number" step="0.01" min="0" max="99" value={riskFreePercent} onChange={(e) => setRiskFreePercent(e.target.value)} />
      </label>

      <label>
        Notes
        <textarea value={notes} onChange={(e) => setNotes(e.target.value)} rows={4} maxLength={5000} />
      </label>

      {error && <p className="error-text">{error}</p>}

      <button className="button" type="submit" disabled={submitting}>
        {submitting ? "Running analysis..." : submitLabel}
      </button>
    </form>
  );
}
