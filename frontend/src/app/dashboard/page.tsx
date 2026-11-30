/**
 * app/dashboard/page.tsx  ->  "/dashboard"
 * ----------------------------------------
 * Lists every report that belongs to the logged-in user.
 * (The backend + RLS make sure you only ever get YOUR reports.)
 */

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import RequireAuth from "@/components/RequireAuth";
import { listReports } from "@/lib/api";
import { formatDate } from "@/lib/format";
import type { Report } from "@/types/report";

// the actual list - split out so it only runs once RequireAuth says we're logged in
function ReportList() {
  const [reports, setReports] = useState<Report[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  // load the reports once when the page opens
  useEffect(() => {
    listReports()
      .then(setReports)
      .catch((err) => setError(err.message));
  }, []);

  if (error) return <p className="error-text">{error}</p>;
  if (reports === null) return <p className="muted">Loading your reports...</p>;

  if (reports.length === 0) {
    return (
      <div className="card">
        <p>You don&apos;t have any reports yet.</p>
        <Link href="/reports/new" className="button">
          Create your first report
        </Link>
      </div>
    );
  }

  return (
    <table className="card report-table">
      <thead>
        <tr>
          <th>Title</th>
          <th>Ticker</th>
          <th>Date range</th>
          <th>Last updated</th>
        </tr>
      </thead>
      <tbody>
        {reports.map((report) => (
          <tr key={report.id}>
            <td>
              <Link href={`/reports/${report.id}`}>{report.title}</Link>
            </td>
            <td>{report.ticker}</td>
            <td>
              {report.start_date ? formatDate(report.start_date) : "All-time"} – {report.end_date ? formatDate(report.end_date) : "Today"}
            </td>
            <td>{formatDate(report.updated_at)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export default function DashboardPage() {
  return (
    <RequireAuth>
      <div className="page-header">
        <h1>My reports</h1>
        <Link href="/reports/new" className="button">
          + New report
        </Link>
      </div>
      <ReportList />
    </RequireAuth>
  );
}
