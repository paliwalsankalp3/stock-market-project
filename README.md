# Stock Market Analysis & Algorithmic Trading (BCA Project)

A runnable educational backtesting dashboard based on the uploaded Stock Market Analysis report.

## Features
- ₹10,000 default virtual capital
- Universe: TATASTEEL, SBIN, INFY, ITC, HINDALCO
- SMA, EMA, RSI, MACD and Bollinger Bands
- Rule-based entry/exit signals
- 2.5% stop-loss and 6% target
- Position sizing, trade log, equity curve and CSV export
- Uses Yahoo Finance data when available; built-in synthetic demo data works offline

## Run on Windows / macOS / Linux
1. Install Python 3.10 or newer.
2. Extract this ZIP and open a terminal in the project folder.
3. Install dependencies:
   `python -m pip install -r requirements.txt`
4. Start the application:
   `streamlit run app.py`
5. Open the local address printed in the terminal (usually http://localhost:8501).

## Data integrity
Choose **Demo data** to run immediately without internet. Demo prices are synthetic and are not historical market prices.
Choose **Yahoo Finance** to attempt downloading actual historical OHLCV data. Availability depends on the data provider and internet access.
All orders are simulated. This application does not connect to Kotak Neo or any broker and cannot place live orders.

## Strategy outline
- Trend filter: EMA(12) above EMA(26) and SMA(20) above SMA(50)
- Momentum filter: RSI(14) between 50 and 70
- Confirmation: MACD above signal line
- Entry: all bullish conditions align
- Exit: stop-loss, take-profit, or bearish trend/momentum reversal
- One position per symbol at a time; quantity is limited by available virtual cash.
- Indicative charges are model assumptions for educational comparison, not a current broker fee quote.

## Project structure
- `app.py` – Streamlit dashboard and controls
- `trading_engine.py` – indicators, signal logic and backtest
- `data_provider.py` – Yahoo Finance and offline demo data
- `requirements.txt` – dependencies
