"""Daily risk statistics and optional fixed-quantity Kite price history."""
from datetime import datetime, timedelta
import math
import re
import time
import pandas as pd
from prices import read_kite, IST


def statistics(levels):
    returns = levels.pct_change(fill_method=None).iloc[1:]
    gaps = levels.index.to_series().diff().dt.days.dropna()
    daily = len(returns) >= 20 and gaps.max() <= 7 and gaps.mean() <= 2.2
    var = returns.Nifty50.var() if daily else 0
    return {
        "beta": returns.Portfolio.cov(returns.Nifty50)/var if var > 1e-16 else None,
        "volatility": returns.Portfolio.std()*math.sqrt(252) if daily else None,
        "drawdown": (levels.Portfolio/levels.Portfolio.cummax()-1).min()
    }


def concentration(df):
    return 100 * math.sqrt(((df.WeightPct/100)**2).sum())


def closes(token, start, end):
    payload = read_kite("historical", "candles", "--instrument-token", str(token),
                        "--interval", "day", "--from", f"{start} 00:00:00",
                        "--to", f"{end} 23:59:59")
    rows = payload.get("candles") if isinstance(payload, dict) else payload
    if not isinstance(rows, list) or not rows:
        raise ValueError("Kite returned no daily candles. Check historical data access.")
    prices = {}
    for row in rows:
        if isinstance(row, list) and len(row) >= 5:
            date, price = row[0], row[4]
        elif isinstance(row, dict):
            date = row.get("date") or row.get("timestamp") or row.get("time")
            price = row.get("close")
        else:
            raise ValueError("Unexpected daily candle format.")
        day = datetime.fromisoformat(str(date)[:10]).date()
        if day in prices or type(price) not in (int,float) or not math.isfinite(price) or price <= 0:
            raise ValueError("Duplicate or invalid daily close.")
        if start <= day <= end:
            prices[day] = price
    return pd.Series(prices, dtype=float)


def basket(items):
    if not isinstance(items,list) or not 1 <= len(items) <= 60:
        raise ValueError("Kite history supports 1 to 60 positions per comparison.")
    holdings = {}
    for item in items:
        if not isinstance(item,dict):
            raise ValueError("Invalid holding.")
        key, qty = item.get("key"), item.get("qty")
        if (not isinstance(key,str) or not re.fullmatch(r"(NSE|BSE):[A-Z0-9][A-Z0-9&_.-]{0,49}",key)
                or key in holdings or type(qty) not in (int,float) or not 0 < qty <= 1e12):
            raise ValueError("Check trading symbols and quantities.")
        holdings[key] = qty
    index = "NSE:NIFTY 50"
    quotes = read_kite("market","quote",index,*holdings)
    if not isinstance(quotes,dict):
        raise ValueError("Cannot resolve Kite symbols.")
    end = datetime.now(IST).date()-timedelta(days=1)
    start = end-timedelta(days=364)
    series = {}
    for key in [index,*holdings]:
        token = (quotes.get(key) or {}).get("instrument_token")
        if not isinstance(token,int) or token <= 0:
            raise ValueError(f"Cannot resolve {key}. Check its exchange.")
        if series:
            time.sleep(0.4)
        try:
            series[key] = closes(token,start,end)
        except ValueError as err:
            raise ValueError(f"{key}: {err}") from None
    joined = pd.DataFrame(series).sort_index().dropna()
    if len(joined)<2:
        raise ValueError("Not enough matching dates across all stocks and Nifty 50.")
    frame = pd.DataFrame({"Portfolio":joined[list(holdings)].mul(pd.Series(holdings)).sum(axis=1),
                          "Nifty50":joined[index]})
    frame.index = pd.to_datetime(frame.index)
    frame.index.name = "Date"
    return 100*frame/frame.iloc[0]
