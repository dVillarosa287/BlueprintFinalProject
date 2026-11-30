"""
schemas.py
----------
Pydantic models = the "shape" of the data going in and out of our API.

FastAPI uses these to:
  - automatically reject bad input (e.g. a ticker with spaces in it)
  - generate the interactive docs at http://localhost:8000/docs
"""

import re
from datetime import date, datetime
from pydantic import BaseModel, Field, field_validator, model_validator

# letters, numbers, dots, dashes, ^ and = (Yahoo uses ^GSPC for indexes, BTC-USD for crypto, etc.)
TICKER_PATTERN = re.compile(r"^[A-Z0-9.\-^=]{1,15}$")


def _validate_ticker(value: str | None) -> str | None:
    """Shared check used by both the create and update models.
    Uppercases the ticker and makes sure it only has allowed characters."""
    if value is None:
        return value
    value = value.strip().upper()
    if not TICKER_PATTERN.match(value):
        raise ValueError("Ticker can only contain letters, numbers, '.', '-', '^' or '=' (max 15 chars).")
    return value


def _validate_dates(start: date | None, end: date | None) -> None:
    """Makes sure the start date comes before the end date and nothing is in the future."""
    today = date.today()
    if start and start > today:
        raise ValueError("Start date can't be in the future.")
    if start and end and start >= end:
        raise ValueError("Start date must be before the end date.")


# ---------------------------------------------------------------------
# ACCOUNT models (sign up / log in)
# The real username/password rules are checked in accounts/user_store.py
# ---------------------------------------------------------------------

class Credentials(BaseModel):
    """What the login and sign-up forms send."""
    username: str = Field(min_length=1, max_length=30)
    password: str = Field(min_length=1, max_length=200)


class UserInfo(BaseModel):
    """Public info about a user (never includes the password hash)."""
    id: str
    username: str


class AuthResponse(BaseModel):
    """What we send back after a successful login or sign-up."""
    token: str
    user: UserInfo


# ---------------------------------------------------------------------
# REPORT INPUT models (what the frontend sends us)
# ---------------------------------------------------------------------

class ReportCreate(BaseModel):
    """Data needed to create a brand new report."""
    title: str = Field(min_length=1, max_length=120)
    ticker: str
    benchmark: str = "SPY"
    start_date: date | None = None   # leave empty for all-time
    end_date: date | None = None     # leave empty for "up to today"
    risk_free_rate: float = Field(default=0.04, ge=0, lt=1)
    notes: str | None = Field(default=None, max_length=5000)

    # these run automatically when the model is created
    _check_ticker = field_validator("ticker", "benchmark")(_validate_ticker)

    @model_validator(mode="after")
    def check_dates(self):
        _validate_dates(self.start_date, self.end_date)
        return self


class ReportUpdate(BaseModel):
    """For editing. Every field is optional - only the ones sent get changed."""
    title: str | None = Field(default=None, min_length=1, max_length=120)
    ticker: str | None = None
    benchmark: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    risk_free_rate: float | None = Field(default=None, ge=0, lt=1)
    notes: str | None = Field(default=None, max_length=5000)

    _check_ticker = field_validator("ticker", "benchmark")(_validate_ticker)

    @model_validator(mode="after")
    def check_dates(self):
        _validate_dates(self.start_date, self.end_date)
        return self


# ---------------------------------------------------------------------
# OUTPUT models (what we send back)
# ---------------------------------------------------------------------

class Report(BaseModel):
    """A report row from the database."""
    id: str
    user_id: str
    title: str
    ticker: str
    benchmark: str
    start_date: date | None
    end_date: date | None
    risk_free_rate: float
    notes: str | None
    created_at: datetime
    updated_at: datetime
    last_refreshed_at: datetime | None


class Analysis(BaseModel):
    """One set of calculated results for a report."""
    id: str
    report_id: str
    ticker: str
    benchmark: str
    data_start: date | None
    data_end: date | None
    trading_days: int | None
    start_price: float | None
    end_price: float | None
    all_time_return: float | None
    cagr: float | None
    volatility: float | None
    max_drawdown: float | None
    var_95: float | None
    sharpe_ratio: float | None
    beta: float | None
    created_at: datetime


class ReportWithAnalysis(BaseModel):
    """What the report page gets: the report + its newest analysis."""
    report: Report
    analysis: Analysis | None
