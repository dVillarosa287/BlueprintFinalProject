"""
main.py
-------
STAGE 3: The starting point of our FastAPI backend.

This file:
  1. creates the FastAPI app
  2. sets up CORS so our Next.js site (a different port) is allowed to call it
  3. plugs in the routers (the actual endpoints)
  4. turns our custom Python errors into clean JSON error responses

Run it with:
    cd backend
    uvicorn app.main:app --reload
Then open http://localhost:8000/docs to try every endpoint in the browser.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .accounts.user_store import AccountError
from .config import settings
from .pipeline import StockDataError
from .routers import auth_routes, reports
from .services.report_service import ReportNotFoundError

app = FastAPI(
    title="BluePrint Stock Analysis API",
    description="Username/password accounts + performance and risk analyses on Yahoo Finance data, saved to Supabase.",
    version="1.0.0",
)

# CORS = browsers block websites from calling APIs on other domains/ports unless
# the API says it's OK. This tells the browser our frontend is allowed.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(reports.router)


# ---------------------------------------------------------------------
# Error handlers
# Instead of try/except in every route, we catch our custom errors here
# once and send back a proper status code + message.
# ---------------------------------------------------------------------

@app.exception_handler(AccountError)
def handle_account_error(request: Request, error: AccountError):
    """Sign-up/login problems (username taken, wrong password...) -> 400 or 401."""
    return JSONResponse(status_code=error.status_code, content={"detail": str(error)})


@app.exception_handler(ReportNotFoundError)
def handle_report_not_found(request: Request, error: ReportNotFoundError):
    """Report doesn't exist (or isn't yours) -> 404 Not Found."""
    return JSONResponse(status_code=404, content={"detail": "Report not found."})


@app.exception_handler(StockDataError)
def handle_stock_data_error(request: Request, error: StockDataError):
    """Yahoo had no data (bad ticker, bad dates) -> 400 Bad Request."""
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.exception_handler(ValueError)
def handle_value_error(request: Request, error: ValueError):
    """Other bad input that slipped past the schemas -> 400 Bad Request."""
    return JSONResponse(status_code=400, content={"detail": str(error)})


@app.get("/health", tags=["health"])
def health_check():
    """Simple endpoint to check the server is running. No login needed."""
    return {"status": "ok"}
