"""
run_pipeline.py
---------------
Quick way to test the Stage 2 data pipeline from the terminal,
without starting the API or logging in.

Usage (from the backend folder):
    python run_pipeline.py AAPL
    python run_pipeline.py TSLA --benchmark QQQ --start 2020-01-01
"""

import argparse
from datetime import date

from app.pipeline import run_analysis

# how each metric should be printed (percent vs plain number)
PERCENT_FIELDS = {"all_time_return", "cagr", "volatility", "max_drawdown", "var_95"}


def main():
    """Reads the command line arguments, runs the analysis, and prints a table."""
    parser = argparse.ArgumentParser(description="Run the stock analysis pipeline for one ticker.")
    parser.add_argument("ticker", help="Stock symbol, e.g. AAPL")
    parser.add_argument("--benchmark", default="SPY", help="Benchmark for beta (default SPY)")
    parser.add_argument("--start", type=date.fromisoformat, default=None, help="Start date YYYY-MM-DD (default: all-time)")
    parser.add_argument("--end", type=date.fromisoformat, default=None, help="End date YYYY-MM-DD (default: today)")
    parser.add_argument("--rf", type=float, default=0.04, help="Risk-free rate, e.g. 0.04 for 4%%")
    args = parser.parse_args()

    result = run_analysis(args.ticker, args.benchmark, args.start, args.end, args.rf)

    for key, value in result.items():
        if key in PERCENT_FIELDS and value is not None:
            value = f"{value * 100:.2f}%"
        print(f"{key:>16}: {value}")


if __name__ == "__main__":
    main()
