"""
analyzer.py
-----------
STAGE 2 (part 4): Putting the whole pipeline together.

This is the "main" function of the pipeline. It calls:
    fetch_data.py  -> to get prices
    metrics.py     -> to calculate each number
and packs everything into one dictionary that matches the columns of
the `analyses` table in Supabase.
"""

import math
from datetime import date

import pandas as pd

from . import metrics
from .fetch_data import download_stock_and_benchmark


def _clean_number(value):
    """Postgres and JSON can't store NaN or infinity, so we turn those into
    None (null). This can happen e.g. if volatility is calculated on 1 return."""
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value


def analyze_prices(
    stock_prices: pd.Series,
    benchmark_prices: pd.Series | None,
    ticker: str,
    benchmark: str,
    risk_free_rate: float = 0.04,
) -> dict:
    """
    Runs every metric on price data we ALREADY have.

    This is split out from run_analysis() on purpose: the tests can feed in
    fake prices here and check the math without downloading anything.
    """
    stock_returns = metrics.daily_returns(stock_prices)

    beta_value = None
    if benchmark_prices is not None:
        benchmark_returns = metrics.daily_returns(benchmark_prices)
        beta_value = metrics.beta(stock_returns, benchmark_returns)

    results = {
        # info about the data
        "ticker": ticker,
        "benchmark": benchmark,
        "data_start": stock_prices.index[0].date().isoformat(),
        "data_end": stock_prices.index[-1].date().isoformat(),
        "trading_days": int(len(stock_prices)),

        # performance
        "start_price": round(float(stock_prices.iloc[0]), 4),
        "end_price": round(float(stock_prices.iloc[-1]), 4),
        "all_time_return": metrics.all_time_return(stock_prices),
        "cagr": metrics.cagr(stock_prices),

        # risk
        "volatility": metrics.annualized_volatility(stock_returns),
        "max_drawdown": metrics.max_drawdown(stock_prices),
        "var_95": metrics.value_at_risk(stock_returns, confidence=0.95),
        "sharpe_ratio": metrics.sharpe_ratio(stock_returns, risk_free_rate),
        "beta": beta_value,
    }

    # clean every value so nothing breaks when we save it to Supabase
    return {key: _clean_number(value) for key, value in results.items()}


def run_analysis(
    ticker: str,
    benchmark: str = "SPY",
    start_date: date | None = None,
    end_date: date | None = None,
    risk_free_rate: float = 0.04,
) -> dict:
    """
    The full pipeline: download -> calculate -> return results.
    This is what the API calls whenever a report is created or edited.
    Raises StockDataError (from fetch_data.py) if the ticker is bad.
    """
    ticker = ticker.strip().upper()
    benchmark = benchmark.strip().upper()

    stock_prices, benchmark_prices = download_stock_and_benchmark(ticker, benchmark, start_date, end_date)
    return analyze_prices(stock_prices, benchmark_prices, ticker, benchmark, risk_free_rate)

