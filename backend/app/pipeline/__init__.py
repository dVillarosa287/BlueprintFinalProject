"""
The pipeline package = everything to do with getting stock data and doing math on it.
We expose the two things other files need so they can just do:
    from app.pipeline import run_analysis, StockDataError
"""

from .analyzer import analyze_prices, run_analysis
from .fetch_data import StockDataError

__all__ = ["run_analysis", "analyze_prices", "StockDataError"]
