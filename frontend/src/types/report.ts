/**
 * types/report.ts
 * ---------------
 * TypeScript types that match what our FastAPI backend sends back
 * (see backend/app/schemas.py). If you change a schema in Python,
 * update the matching type here too so the two stay in sync.
 */

// A report = the settings the user chose
export interface Report {
  id: string;
  user_id: string;
  title: string;
  ticker: string;
  benchmark: string;
  start_date: string | null;
  end_date: string | null;
  risk_free_rate: number;
  notes: string | null;
  created_at: string;
  updated_at: string;
  last_refreshed_at: string | null;
}

// The results of running the pipeline once
export interface Analysis {
  id: string;
  report_id: string;
  ticker: string;
  benchmark: string;
  data_start: string | null;
  data_end: string | null;
  trading_days: number | null;
  start_price: number | null;
  end_price: number | null;
  all_time_return: number | null;
  cagr: number | null;
  volatility: number | null;
  max_drawdown: number | null;
  var_95: number | null;
  sharpe_ratio: number | null;
  beta: number | null;
  created_at: string;
}

export interface ReportWithAnalysis {
  report: Report;
  analysis: Analysis | null;
}

// What the form sends when creating or editing
export interface ReportInput {
  title: string;
  ticker: string;
  benchmark: string;
  start_date: string | null;
  end_date: string | null;
  risk_free_rate: number;
  notes: string | null;
}

// What the backend sends back after logging in or signing up
export interface AuthResponse {
  token: string;
  user: { id: string; username: string };
}
