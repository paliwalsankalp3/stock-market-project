import numpy as np
import pandas as pd

SYMBOLS = {
    "TATASTEEL": "TATASTEEL.NS",
    "SBIN": "SBIN.NS",
    "INFY": "INFY.NS",
    "ITC": "ITC.NS",
    "HINDALCO": "HINDALCO.NS",
}

def demo_data(symbol: str, start="2026-04-01", end="2026-09-02", seed=7):
    """Generate clearly-labelled synthetic OHLCV data for an offline demonstration."""
    rng = np.random.default_rng(seed + sum(map(ord, symbol)))
    dates = pd.bdate_range(start=start, end=end)
    if len(dates) == 0:
        raise ValueError("The selected date range contains no business days.")
    start_prices = {"TATASTEEL": 155, "SBIN": 820, "INFY": 1550, "ITC": 420, "HINDALCO": 680}
    drift = rng.normal(0.00035, 0.00015)
    returns = rng.normal(drift, 0.014, len(dates))
    close = start_prices.get(symbol, 500) * np.exp(np.cumsum(returns))
    open_ = close * (1 + rng.normal(0, 0.003, len(dates)))
    high = np.maximum(open_, close) * (1 + rng.uniform(0.001, 0.012, len(dates)))
    low = np.minimum(open_, close) * (1 - rng.uniform(0.001, 0.012, len(dates)))
    volume = rng.integers(200_000, 3_000_000, len(dates))
    return pd.DataFrame({"Open": open_, "High": high, "Low": low, "Close": close, "Volume": volume}, index=dates)

def yahoo_data(symbol: str, start, end):
    try:
        import yfinance as yf
        ticker = SYMBOLS.get(symbol, symbol)
        df = yf.download(ticker, start=start, end=end, auto_adjust=True, progress=False)
        if df is None or df.empty:
            raise ValueError(f"No Yahoo Finance data returned for {ticker}.")
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        needed = ["Open", "High", "Low", "Close", "Volume"]
        df = df[needed].dropna().sort_index()
        df.index = pd.to_datetime(df.index)
        return df
    except Exception as exc:
        raise RuntimeError(f"Could not retrieve Yahoo Finance data: {exc}") from exc
