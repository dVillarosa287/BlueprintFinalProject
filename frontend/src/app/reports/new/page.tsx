/**
 * app/reports/new/page.tsx  ->  "/reports/new"
 * --------------------------------------------
 * The "create a report" page. It shows the shared ReportForm, sends the
 * data to the backend (which runs the analysis), then opens the new report.
 */

"use client";

import { useRouter } from "next/navigation";
import ReportForm from "@/components/ReportForm";
import RequireAuth from "@/components/RequireAuth";
import { createReport } from "@/lib/api";
import type { ReportInput } from "@/types/report";

export default function NewReportPage() {
  const router = useRouter();

  // called by ReportForm when the user submits. If this throws,
  // ReportForm catches it and shows the error message.
  async function handleCreate(values: ReportInput) {
    const result = await createReport(values);
    router.push(`/reports/${result.report.id}`);
  }

  return (
    <RequireAuth>
      <h1>New report</h1>
      <ReportForm submitLabel="Create report" onSubmit={handleCreate} />
    </RequireAuth>
  );
}
