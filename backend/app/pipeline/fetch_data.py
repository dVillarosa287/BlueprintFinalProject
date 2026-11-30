"""
fetch_data.py
-------------
STAGE 2 (part 1): Getting stock prices from Yahoo Finance.

This file is ONLY in charge of downloading and cleaning price data.
It doesn't calculate any metrics - that's metrics.py's job.
Keeping them separate means we can test the math without the internet.
"""

from datetime import date, timedelta

import pandas as pd
import yfinance as yf


class StockDataError(Exception):
    """Custom error we raise when Yahoo Finance gives us nothing useful
    (bad ticker, no data in the date range, etc.). The API layer catches
    this and turns it into a nice 400 error for the user."""
    pass


def clean_ticker(ticker: str) -> str:
    """Takes whatever the user typed (like ' aapl ') and turns it into
    the format Yahoo expects ('AAPL'). Raises an error if it's empty."""
    cleaned = ticker.strip().upper()
    if not cleaned:
        raise StockDataError("Ticker symbol can't be empty.")
    return cleaned


def download_prices(ticker: str, start_date: date | None = None, end_date: date | None = None) -> pd.Series:
    """
    Downloads daily closing prices for ONE ticker.

    - If start_date is None we ask Yahoo for the "max" period, which is
      the stock's entire history (this is how we get "all-time" performance).
    - Prices are auto-adjusted, meaning stock splits and dividends are
      already baked in, so returns are calculated correctly.

    Returns a pandas Series where the index is the date and the values are prices.
    """
    ticker = clean_ticker(ticker)
    stock = yf.Ticker(ticker)

    # Yahoo's "end" date is exclusive, so we add a day to include end_date itself
    yahoo_end = end_date + timedelta(days=1) if end_date else None

    try:
        if start_date is None:
            history = stock.history(period="max", end=yahoo_end, auto_adjust=True)
        else:
            history = stock.history(start=start_date, end=yahoo_end, auto_adjust=True)
    except Exception as error:  # yfinance can throw lots of different errors
        raise StockDataError(f"Could not download data for {ticker}: {error}") from error

    if history is None or history.empty or "Close" not in history:
        raise StockDataError(f"No price data found for '{ticker}'. Check the ticker symbol and dates.")

    return _clean_price_series(history["Close"], ticker)


def _clean_price_series(prices: pd.Series, name: str) -> pd.Series:
    """
    Helper function (the underscore means "only used inside this file").
    Cleans up the raw price column:
      1. removes timezone info from dates so two tickers line up nicely
      2. drops missing values and any zero/negative prices (bad data)
      3. sorts by date just to be safe
    """
    prices = prices.copy()
    prices.index = pd.to_datetime(prices.index).tz_localize(None).normalize()
    prices = prices.dropna()
    prices = prices[prices > 0]
    prices = prices.sort_index()
    prices.name = name

    if len(prices) < 2:
        raise StockDataError(f"Not enough price data for '{name}' to run an analysis (need at least 2 days).")

    return prices


def download_stock_and_benchmark(ticker: str, benchmark: str, start_date: date | None, end_date: date | None):
    """
    Downloads the stock AND the benchmark (like SPY) for the same dates.

    We need both because beta compares how the stock moves vs. the market.
    The benchmark is downloaded starting from the stock's first date, so we
    don't pull 30 extra years of SPY data we'll never use.

    Returns a tuple: (stock_prices, benchmark_prices)
    benchmark_prices can be None if the benchmark download fails - in that
    case we still return the stock analysis, just without beta.
    """
    stock_prices = download_prices(ticker, start_date, end_date)

    first_stock_date = stock_prices.index[0].date()
    try:
        benchmark_prices = download_prices(benchmark, first_stock_date, end_date)
    except StockDataError:
        benchmark_prices = None

    return stock_prices, benchmark_prices
