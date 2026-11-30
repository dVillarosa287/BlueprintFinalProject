"""
report_service.py
-----------------
STAGE 3: The "business logic" layer. This connects the pipeline to the database.

Why have this file instead of putting it all in the routes?
  - routers/reports.py only deals with HTTP stuff (URLs, status codes)
  - this file deals with "what actually happens" (run analysis, save rows)
  - this keeps each file short and focused on one job.

Every function takes `db` (the Supabase client) and `user_id` (who is
logged in). The client uses the secret key, which can see EVERY row, so
every single query below has .eq("user_id", user_id) on it. That's what
stops one user from seeing or editing another user's reports.
"""

import uuid
from datetime import datetime, timezone

from supabase import Client

from ..pipeline import run_analysis
from ..schemas import ReportCreate, ReportUpdate

# these are the report fields that change the analysis results.
# if a user edits only the title or notes, we DON'T need to re-download data.
ANALYSIS_FIELDS = {"ticker", "benchmark", "start_date", "end_date", "risk_free_rate"}


class ReportNotFoundError(Exception):
    """Raised when a report doesn't exist OR belongs to someone else.
    We treat those two cases exactly the same on purpose, so nobody can
    find out whether someone else's report id exists."""
    pass


def _now_iso() -> str:
    """Current time in UTC as a string Supabase understands."""
    return datetime.now(timezone.utc).isoformat()


# ---------------------------------------------------------------------
# READ functions
# ---------------------------------------------------------------------

def list_reports(db: Client, user_id: str) -> list[dict]:
    """Gets all of the user's reports, most recently edited first."""
    response = (
        db.table("reports")
        .select("*")
        .eq("user_id", user_id)
        .order("updated_at", desc=True)
        .execute()
    )
    return response.data or []


def _is_valid_uuid(value: str) -> bool:
    """Report ids are UUIDs. If someone types a junk id in the URL, Postgres
    would throw an error, so we check it first and just say "not found"."""
    try:
        uuid.UUID(value)
        return True
    except ValueError:
        return False


def get_report(db: Client, user_id: str, report_id: str) -> dict:
    """Gets a single report that belongs to this user, or raises ReportNotFoundError."""
    if not _is_valid_uuid(report_id):
        raise ReportNotFoundError(report_id)
    response = (
        db.table("reports")
        .select("*")
        .eq("id", report_id)
        .eq("user_id", user_id)
        .limit(1)
        .execute()
    )
    if not response.data:
        raise ReportNotFoundError(report_id)
    return response.data[0]


def get_latest_analysis(db: Client, user_id: str, report_id: str) -> dict | None:
    """Gets the newest analysis for a report (or None if it was never analyzed)."""
    response = (
        db.table("analyses")
        .select("*")
        .eq("report_id", report_id)
        .eq("user_id", user_id)
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


# ---------------------------------------------------------------------
# WRITE functions
# ---------------------------------------------------------------------

def _analyze_report_settings(report: dict) -> dict:
    """Takes a report's settings and runs the Python pipeline on them.
    Can raise StockDataError if Yahoo has no data for that ticker."""
    return run_analysis(
        ticker=report["ticker"],
        benchmark=report["benchmark"],
        start_date=_parse_date(report.get("start_date")),
        end_date=_parse_date(report.get("end_date")),
        risk_free_rate=float(report.get("risk_free_rate") or 0),
    )


def _parse_date(value):
    """Supabase gives dates back as strings like '2020-01-01'.
    The pipeline wants real date objects, so we convert them here."""
    if value is None or value == "":
        return None
    if isinstance(value, str):
        return datetime.fromisoformat(value).date()
    return value


def _save_analysis(db: Client, report_id: str, user_id: str, results: dict) -> dict:
    """Inserts a new analysis row and updates the report's last_refreshed_at time."""
    row = {**results, "report_id": report_id, "user_id": user_id}
    saved = db.table("analyses").insert(row).execute().data[0]

    (
        db.table("reports")
        .update({"last_refreshed_at": _now_iso()})
        .eq("id", report_id)
        .eq("user_id", user_id)
        .execute()
    )
    return saved


def create_report(db: Client, user_id: str, data: ReportCreate) -> dict:
    """
    Creates a report AND runs its first analysis.

    Order matters here: we run the analysis FIRST. If the ticker is fake,
    the pipeline raises an error and we never save a broken report.
    """
    report_values = data.model_dump(mode="json")  # mode="json" turns dates into strings
    results = _analyze_report_settings(report_values)

    report = db.table("reports").insert({**report_values, "user_id": user_id}).execute().data[0]
    analysis = _save_analysis(db, report["id"], user_id, results)

    return {"report": get_report(db, user_id, report["id"]), "analysis": analysis}


def update_report(db: Client, user_id: str, report_id: str, changes: ReportUpdate) -> dict:
    """
    Edits a report. Only the fields the user actually sent are changed
    (exclude_unset=True skips the ones they left out).

    If they changed something that affects the numbers (like the ticker or
    dates) we automatically re-run the analysis so it stays accurate.
    """
    current = get_report(db, user_id, report_id)
    updates = changes.model_dump(mode="json", exclude_unset=True)

    # title is required in the DB, so ignore an attempt to set it to null
    if updates.get("title") is None:
        updates.pop("title", None)
    # same for these columns, which have NOT NULL constraints
    for field in ("ticker", "benchmark", "risk_free_rate"):
        if field in updates and updates[field] is None:
            updates.pop(field)

    if not updates:
        return {"report": current, "analysis": get_latest_analysis(db, user_id, report_id)}

    merged = {**current, **updates}

    # the schema only checks the dates that were SENT, so we re-check the
    # combined result (e.g. new start_date vs. the end_date already saved)
    start, end = _parse_date(merged.get("start_date")), _parse_date(merged.get("end_date"))
    if start and end and start >= end:
        raise ValueError("Start date must be before the end date.")

    needs_new_analysis = any(field in updates and updates[field] != current.get(field) for field in ANALYSIS_FIELDS)

    # run the analysis BEFORE saving, same reason as create_report()
    results = _analyze_report_settings(merged) if needs_new_analysis else None

    db.table("reports").update(updates).eq("id", report_id).eq("user_id", user_id).execute()

    if results is not None:
        analysis = _save_analysis(db, report_id, user_id, results)
    else:
        analysis = get_latest_analysis(db, user_id, report_id)

    return {"report": get_report(db, user_id, report_id), "analysis": analysis}
