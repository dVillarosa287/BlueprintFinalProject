"""
routers/reports.py
------------------
The API endpoints (URLs) for reports.

Each function here is tiny on purpose. It just:
  1. gets the logged-in user + the database client (through Depends)
  2. calls the matching function in services/report_service.py
  3. returns the result

All the real work lives in the service file. Errors like "report not
found" or "bad ticker" are turned into proper HTTP responses in main.py.

Endpoint list:
  GET    /api/reports          -> list my reports
  POST   /api/reports          -> create a report (+ run its analysis)
  GET    /api/reports/{id}     -> one report + its latest analysis
  PATCH  /api/reports/{id}     -> edit a report (re-runs the analysis if needed)
"""

from fastapi import APIRouter, Depends, status
from supabase import Client

from ..auth import CurrentUser, get_current_user
from ..database import get_db
from ..schemas import Report, ReportCreate, ReportUpdate, ReportWithAnalysis
from ..services import report_service

router = APIRouter(prefix="/api/reports", tags=["reports"])

# NOTE: these are normal "def" functions, not "async def". yfinance and the
# supabase client are blocking (they wait on the network), and FastAPI runs
# normal def routes in a separate thread so the server doesn't freeze up.


@router.get("", response_model=list[Report])
def list_my_reports(user: CurrentUser = Depends(get_current_user), db: Client = Depends(get_db)):
    """Returns every report the logged-in user owns."""
    return report_service.list_reports(db, user.id)


@router.post("", response_model=ReportWithAnalysis, status_code=status.HTTP_201_CREATED)
def create_report(
    body: ReportCreate,
    user: CurrentUser = Depends(get_current_user),
    db: Client = Depends(get_db),
):
    """Creates a new report and immediately runs the analysis on it."""
    return report_service.create_report(db, user.id, body)


@router.get("/{report_id}", response_model=ReportWithAnalysis)
def get_report(report_id: str, user: CurrentUser = Depends(get_current_user), db: Client = Depends(get_db)):
    """Gets one report and its most recent analysis."""
    report = report_service.get_report(db, user.id, report_id)
    analysis = report_service.get_latest_analysis(db, user.id, report_id)
    return {"report": report, "analysis": analysis}


@router.patch("/{report_id}", response_model=ReportWithAnalysis)
def update_report(
    report_id: str,
    body: ReportUpdate,
    user: CurrentUser = Depends(get_current_user),
    db: Client = Depends(get_db),
):
    """Edits a report. Re-runs the analysis if the ticker/dates/benchmark changed."""
    return report_service.update_report(db, user.id, report_id, body)
