import numpy as np
import pandas as pd

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy().sort_index()
    close = d["Close"].astype(float)
    d["SMA20"] = close.rolling(20).mean()
    d["SMA50"] = close.rolling(50).mean()
    d["EMA12"] = close.ewm(span=12, adjust=False).mean()
    d["EMA26"] = close.ewm(span=26, adjust=False).mean()
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    d["RSI"] = 100 - (100 / (1 + rs))
    d["RSI"] = d["RSI"].fillna(50)
    d["MACD"] = d["EMA12"] - d["EMA26"]
    d["MACD_signal"] = d["MACD"].ewm(span=9, adjust=False).mean()
    mid = close.rolling(20).mean()
    std = close.rolling(20).std()
    d["BB_upper"] = mid + 2 * std
    d["BB_lower"] = mid - 2 * std
    d["BuySignal"] = (
        (d["EMA12"] > d["EMA26"]) &
        (d["SMA20"] > d["SMA50"]) &
        (d["RSI"].between(50, 70)) &
        (d["MACD"] > d["MACD_signal"])
    )
    d["SellSignal"] = (d["EMA12"] < d["EMA26"]) | (d["MACD"] < d["MACD_signal"])
    return d

def estimate_delivery_charges(buy_value, sell_value, brokerage_rate=0.0, brokerage_cap=20.0):
    """Illustrative delivery-equity charge model; rates are editable assumptions."""
    turnover = buy_value + sell_value
    brokerage = min(brokerage_cap, turnover * brokerage_rate)
    stt = 0.001 * turnover
    exchange = 0.0000297 * turnover
    sebi = 0.000001 * turnover
    stamp = 0.00015 * buy_value
    gst = 0.18 * (brokerage + exchange + sebi)
    return brokerage + stt + exchange + sebi + stamp + gst

def run_backtest(df, symbol, initial_capital=10000, allocation_pct=0.95,
                 stop_loss_pct=0.025, target_pct=0.06, slippage_pct=0.0005,
                 brokerage_rate=0.0):
    d = add_indicators(df)
    cash = float(initial_capital)
    qty = 0
    entry = 0.0
    entry_date = None
    trades = []
    equity = []
    for date, row in d.iterrows():
        price = float(row["Close"])
        if not np.isfinite(price) or price <= 0:
            continue
        if qty > 0:
            exit_reason = None
            if price <= entry * (1 - stop_loss_pct):
                exit_reason = "Stop-loss"
            elif price >= entry * (1 + target_pct):
                exit_reason = "Target"
            elif bool(row["SellSignal"]):
                exit_reason = "Sell signal"
            if exit_reason:
                exit_price = price * (1 - slippage_pct)
                buy_value = entry * qty
                sell_value = exit_price * qty
                charges = estimate_delivery_charges(buy_value, sell_value, brokerage_rate)
                gross = (exit_price - entry) * qty
                net = gross - charges
                cash += sell_value - charges
                trades.append({
                    "Symbol": symbol, "Entry Date": entry_date, "Exit Date": date,
                    "Quantity": qty, "Entry Price": round(entry, 2),
                    "Exit Price": round(exit_price, 2), "Exit Reason": exit_reason,
                    "Gross P&L": round(gross, 2), "Estimated Charges": round(charges, 2),
                    "Net P&L": round(net, 2), "Capital After Trade": round(cash, 2)
                })
                qty, entry, entry_date = 0, 0.0, None
        elif bool(row["BuySignal"]):
            buy_price = price * (1 + slippage_pct)
            budget = cash * allocation_pct
            affordable = int(budget // buy_price)
            if affordable > 0:
                qty = affordable
                entry = buy_price
                entry_date = date
                cash -= buy_price * qty
        market_value = cash + qty * price
        equity.append({"Date": date, "Equity": market_value, "Cash": cash,
                       "Shares Held": qty, "Close": price})
    if qty > 0:
        date = d.index[-1]
        price = float(d["Close"].iloc[-1])
        exit_price = price * (1 - slippage_pct)
        buy_value, sell_value = entry * qty, exit_price * qty
        charges = estimate_delivery_charges(buy_value, sell_value, brokerage_rate)
        gross = (exit_price - entry) * qty
        net = gross - charges
        cash += sell_value - charges
        trades.append({
            "Symbol": symbol, "Entry Date": entry_date, "Exit Date": date,
            "Quantity": qty, "Entry Price": round(entry, 2),
            "Exit Price": round(exit_price, 2), "Exit Reason": "End of period",
            "Gross P&L": round(gross, 2), "Estimated Charges": round(charges, 2),
            "Net P&L": round(net, 2), "Capital After Trade": round(cash, 2)
        })
        if equity:
            equity[-1]["Equity"] = cash
            equity[-1]["Cash"] = cash
            equity[-1]["Shares Held"] = 0
    eq = pd.DataFrame(equity).set_index("Date") if equity else pd.DataFrame(columns=["Equity","Cash","Shares Held","Close"])
    trades_df = pd.DataFrame(trades)
    final_equity = float(eq["Equity"].iloc[-1]) if not eq.empty else initial_capital
    daily_returns = eq["Equity"].pct_change().dropna() if not eq.empty else pd.Series(dtype=float)
    peak = eq["Equity"].cummax() if not eq.empty else pd.Series(dtype=float)
    drawdown = (eq["Equity"] / peak - 1) if not eq.empty else pd.Series(dtype=float)
    wins = int((trades_df["Net P&L"] > 0).sum()) if not trades_df.empty else 0
    count = len(trades_df)
    metrics = {
        "Initial Capital": float(initial_capital),
        "Final Capital": final_equity,
        "Net P&L": final_equity - initial_capital,
        "Return (%)": (final_equity / initial_capital - 1) * 100 if initial_capital else 0,
        "Total Trades": count,
        "Win Rate (%)": wins / count * 100 if count else 0,
        "Max Drawdown (%)": float(drawdown.min() * 100) if not drawdown.empty else 0,
        "Sharpe Ratio": float(np.sqrt(252) * daily_returns.mean() / daily_returns.std()) if len(daily_returns) > 1 and daily_returns.std() else 0
    }
    return d, trades_df, eq, metrics
