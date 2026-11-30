"""
test_metrics.py
---------------
Tests for the finance math in app/pipeline/metrics.py and analyzer.py.

We use FAKE prices that we make ourselves, so:
  - the tests don't need internet or Yahoo Finance
  - we know exactly what the right answer should be

Run with:   cd backend  &&  python -m pytest
"""

import math

import numpy as np
import pandas as pd
import pytest

from app.pipeline import metrics
from app.pipeline.analyzer import analyze_prices


def make_prices(values, start="2020-01-01"):
    """Helper that turns a plain list of numbers into a price Series with
    business-day dates, which is what yfinance would give us."""
    dates = pd.bdate_range(start=start, periods=len(values))
    return pd.Series(values, index=dates, dtype=float)


def test_daily_returns_basic():
    """100 -> 110 is +10%, 110 -> 99 is -10%."""
    returns = metrics.daily_returns(make_prices([100, 110, 99]))
    assert returns.tolist() == pytest.approx([0.10, -0.10])


def test_all_time_return_tripled():
    """Going from 50 to 150 is a +200% return (2.0)."""
    assert metrics.all_time_return(make_prices([50, 80, 150])) == pytest.approx(2.0)


def test_cagr_doubling_over_one_year():
    """If the price doubles in exactly one year, CAGR should be about 100%."""
    prices = pd.Series([100.0, 200.0], index=pd.to_datetime(["2021-01-01", "2022-01-01"]))
    assert metrics.cagr(prices) == pytest.approx(1.0, rel=0.01)


def test_cagr_too_short_returns_none():
    """Annualizing 2 days of data would be silly, so we return None."""
    assert metrics.cagr(make_prices([100, 101])) is None


def test_max_drawdown():
    """Peak 200 -> low 50 is a 75% drop, even though it recovers afterwards."""
    prices = make_prices([100, 200, 150, 50, 300])
    assert metrics.max_drawdown(prices) == pytest.approx(-0.75)


def test_volatility_is_zero_for_flat_growth():
    """If the stock goes up the exact same % every day, there's no volatility."""
    prices = make_prices([100 * 1.01 ** i for i in range(50)])
    assert metrics.annualized_volatility(metrics.daily_returns(prices)) == pytest.approx(0, abs=1e-12)


def test_value_at_risk_is_positive_loss():
    """VaR should be reported as a positive number for a loss."""
    rng = np.random.default_rng(seed=1)
    returns = pd.Series(rng.normal(0, 0.02, 5000))
    var = metrics.value_at_risk(returns, 0.95)
    # for a normal distribution, the 5% tail is about 1.645 standard deviations
    assert var == pytest.approx(1.645 * 0.02, rel=0.1)


def test_sharpe_none_when_no_volatility():
    """Can't divide by zero volatility, so Sharpe should be None."""
    returns = pd.Series([0.001] * 30)
    assert metrics.sharpe_ratio(returns, 0.0) is None


def test_beta_of_double_leveraged_stock():
    """A stock that moves exactly 2x the market every day should have beta = 2."""
    rng = np.random.default_rng(seed=2)
    market = pd.Series(rng.normal(0, 0.01, 300), index=pd.bdate_range("2020-01-01", periods=300))
    stock = market * 2
    assert metrics.beta(stock, market) == pytest.approx(2.0)


def test_beta_needs_enough_overlap():
    """With fewer than 20 shared days we don't trust beta, so it's None."""
    short = pd.Series([0.01, -0.01, 0.02], index=pd.bdate_range("2020-01-01", periods=3))
    assert metrics.beta(short, short) is None


def test_analyze_prices_has_no_nan():
    """The full result must be safe to save as JSON - no NaN allowed."""
    prices = make_prices([100, 101])  # only 1 return -> volatility would be NaN
    result = analyze_prices(prices, None, "TEST", "SPY")

    for key, value in result.items():
        if isinstance(value, float):
            assert not math.isnan(value), f"{key} is NaN"
    assert result["volatility"] is None
    assert result["beta"] is None
