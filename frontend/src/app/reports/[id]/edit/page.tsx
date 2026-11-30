/**
 * app/reports/[id]/edit/page.tsx  ->  "/reports/<some-id>/edit"
 * -------------------------------------------------------------
 * The "edit a report" page. It loads the current report, fills the shared
 * ReportForm with its values, and saves changes with a PATCH request.
 * If the ticker/dates/benchmark change, the backend re-runs the analysis.
 */

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import ReportForm from "@/components/ReportForm";
import RequireAuth from "@/components/RequireAuth";
import { getReport, updateReport } from "@/lib/api";
import type { Report, ReportInput } from "@/types/report";

function EditForm({ id }: { id: string }) {
  const router = useRouter();
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);

  // load the existing report so the form starts with its current values
  useEffect(() => {
    getReport(id)
      .then((data) => setReport(data.report))
      .catch((err) => setError(err.message));
  }, [id]);

  // called by ReportForm on submit - saves, then goes back to the report page
  async function handleSave(values: ReportInput) {
    await updateReport(id, values);
    router.push(`/reports/${id}`);
  }

  if (error) return <p className="error-text">{error}</p>;
  if (!report) return <p className="muted">Loading report...</p>;

  return <ReportForm initialValues={report} submitLabel="Save changes" onSubmit={handleSave} />;
}

export default function EditReportPage() {
  const { id } = useParams<{ id: string }>();

  return (
    <RequireAuth>
      <Link href={`/reports/${id}`} className="muted">
        ← Back to report
      </Link>
      <h1>Edit report</h1>
      <EditForm id={id} />
    </RequireAuth>
  );
}
