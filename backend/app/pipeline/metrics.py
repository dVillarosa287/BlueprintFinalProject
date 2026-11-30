"""
metrics.py
----------
STAGE 2 (part 2): All the finance math.

Every function here takes a pandas Series of prices or returns and gives
back ONE number. None of them touch the internet or the database, which
makes them really easy to test (see tests/test_metrics.py).

Quick vocab for the group:
  - "daily return" = how much the price changed from one day to the next, as a %
  - "annualized"   = scaled up so it represents a whole year
  - 252            = roughly the number of trading days in a year
"""

import numpy as np
import pandas as pd

TRADING_DAYS_PER_YEAR = 252


def daily_returns(prices: pd.Series) -> pd.Series:
    """Turns a list of prices into a list of daily % changes.
    Example: prices [100, 110, 99] -> returns [0.10, -0.10]
    The first day has no previous day, so we drop it."""
    return prices.pct_change().dropna()


def all_time_return(prices: pd.Series) -> float:
    """Total return from the first price to the last price.
    Formula: (last / first) - 1
    Example: bought at $50, now $150 -> 2.0 (which means +200%)"""
    return float(prices.iloc[-1] / prices.iloc[0] - 1)


def years_between(prices: pd.Series) -> float:
    """How many years the price data covers, using calendar days / 365.25
    (the .25 accounts for leap years)."""
    days = (prices.index[-1] - prices.index[0]).days
    return days / 365.25


def cagr(prices: pd.Series) -> float | None:
    """
    Compound Annual Growth Rate - the steady yearly return that would get
    you from the first price to the last price.
    Formula: (last / first) ^ (1 / years) - 1

    Returns None if the data covers less than ~1 week, since annualizing
    a couple of days gives silly numbers.
    """
    years = years_between(prices)
    if years < 7 / 365.25:
        return None
    growth = prices.iloc[-1] / prices.iloc[0]
    return float(growth ** (1 / years) - 1)


def annualized_volatility(returns: pd.Series) -> float:
    """
    Volatility = how much the stock bounces around. Higher = riskier.
    We take the standard deviation of daily returns and multiply by
    sqrt(252) to turn it into a yearly number (that's the standard way
    to scale volatility, since variance grows with time).
    """
    return float(returns.std(ddof=1) * np.sqrt(TRADING_DAYS_PER_YEAR))


def drawdown_series(prices: pd.Series) -> pd.Series:
    """
    For each day, how far the price is below its highest point so far.
    0 means we're at an all-time high, -0.3 means we're 30% below the peak.
    max_drawdown() below just takes the lowest value of this.
    """
    running_peak = prices.cummax()
    return prices / running_peak - 1


def max_drawdown(prices: pd.Series) -> float:
    """The worst drop from a peak to a bottom over the whole period.
    Always 0 or negative. Example: -0.55 means at some point the stock
    fell 55% from its high."""
    return float(drawdown_series(prices).min())


def value_at_risk(returns: pd.Series, confidence: float = 0.95) -> float:
    """
    Historical 1-day Value at Risk (VaR).

    In plain English: "On 95% of days, you won't lose more than X%."
    We find the 5th percentile of all daily returns (the bad days) and
    flip the sign so the answer is a positive "loss" number.
    Example: 0.03 means a 5%-chance-day loses about 3% or more.
    """
    worst_percentile = (1 - confidence) * 100
    return float(-np.percentile(returns, worst_percentile))


def sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.04) -> float | None:
    """
    Sharpe ratio = how much extra return you got for each unit of risk.
    Formula: (annual return - risk free rate) / annual volatility

    We convert the yearly risk-free rate into a daily one, subtract it
    from every daily return, then annualize. Above 1 is usually seen as good.
    Returns None if volatility is 0 (can't divide by zero).
    """
    daily_risk_free = risk_free_rate / TRADING_DAYS_PER_YEAR
    excess_returns = returns - daily_risk_free

    std = excess_returns.std(ddof=1)
    # we check "basically zero" instead of "== 0" because computers store
    # decimals with tiny rounding errors (0.1 + 0.2 = 0.30000000000000004!)
    if np.isnan(std) or std < 1e-12:
        return None

    return float(excess_returns.mean() / std * np.sqrt(TRADING_DAYS_PER_YEAR))


def beta(stock_returns: pd.Series, benchmark_returns: pd.Series) -> float | None:
    """
    Beta = how much the stock moves when the market moves.
      beta 1.0 -> moves the same as the market
      beta 2.0 -> moves twice as much (more risky)
      beta 0.5 -> moves half as much
    Formula: covariance(stock, market) / variance(market)

    The two series might have different trading days (e.g. holidays in
    different countries) so we line them up first and only use the dates
    they both have. Returns None if there isn't enough overlap.
    """
    combined = pd.concat([stock_returns, benchmark_returns], axis=1, join="inner").dropna()
    if len(combined) < 20:
        return None

    stock_col = combined.iloc[:, 0]
    bench_col = combined.iloc[:, 1]

    market_variance = bench_col.var(ddof=1)
    if np.isnan(market_variance) or market_variance < 1e-18:  # "basically zero", same idea as Sharpe
        return None

    covariance = stock_col.cov(bench_col)
    return float(covariance / market_variance)
