/**
 * app/reports/[id]/page.tsx  ->  "/reports/<some-id>"
 * ---------------------------------------------------
 * Shows one report: its settings, notes, and the analysis results.
 * The [id] folder name means Next.js passes whatever is in the URL as the id.
 */

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import MetricsTable from "@/components/MetricsTable";
import RequireAuth from "@/components/RequireAuth";
import { getReport } from "@/lib/api";
import { formatDate, formatPercent } from "@/lib/format";
import type { ReportWithAnalysis } from "@/types/report";

function ReportDetails({ id }: { id: string }) {
  const [data, setData] = useState<ReportWithAnalysis | null>(null);
  const [error, setError] = useState<string | null>(null);

  // load the report whenever the id in the URL changes
  useEffect(() => {
    getReport(id)
      .then(setData)
      .catch((err) => setError(err.message));
  }, [id]);

  if (error) return <p className="error-text">{error}</p>;
  if (!data) return <p className="muted">Loading report...</p>;

  const { report, analysis } = data;

  return (
    <>
      <div className="page-header">
        <div>
          <h1>{report.title}</h1>
          <p className="muted">
            {report.ticker} vs {report.benchmark} ·{" "}
            {report.start_date ? formatDate(report.start_date) : "All-time"} to{" "}
            {report.end_date ? formatDate(report.end_date) : "today"} · risk-free rate{" "}
            {formatPercent(report.risk_free_rate)}
          </p>
        </div>
        <Link href={`/reports/${report.id}/edit`} className="button">
          Edit report
        </Link>
      </div>

      {report.notes && (
        <div className="card">
          <h2>Notes</h2>
          <p className="notes">{report.notes}</p>
        </div>
      )}

      {analysis ? (
        <div className="card">
          <MetricsTable analysis={analysis} />
          <p className="muted">Analysis run on {formatDate(analysis.created_at)}.</p>
        </div>
      ) : (
        <p className="muted">No analysis has been run for this report yet.</p>
      )}
    </>
  );
}

export default function ReportPage() {
  // useParams reads the [id] part of the URL
  const { id } = useParams<{ id: string }>();

  return (
    <RequireAuth>
      <Link href="/dashboard" className="muted">
        ← Back to my reports
      </Link>
      <ReportDetails id={id} />
    </RequireAuth>
  );
}
