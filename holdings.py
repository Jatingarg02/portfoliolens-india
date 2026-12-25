"""Whitelist dashboard fields from the authenticated Kite holdings response."""
import csv
import io
import math
from datetime import datetime
from analysis import analyse
from prices import IST, read_kite


def number(value):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Kite returned an incomplete numeric field. Check your holdings in Kite.")
    return value


def fetch_holdings():
    return prepare(read_kite("portfolio", "holdings"))


def prepare(rows):
    if not isinstance(rows, list):
        raise ValueError("Unexpected Kite holdings format.")
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Symbol", "Exchange", "Quantity", "Average", "Price"])
    omitted, empty, warnings = [], 0, []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid holding in Kite response.")
        symbol = str(row.get("tradingsymbol") or "").strip().upper()
        exchange = row.get("exchange")
        qty = number(row.get("quantity")) + number(row.get("t1_quantity", 0))
        if qty == 0:
            empty += 1
            continue
        if qty < 0 or exchange not in ("NSE","BSE") or not symbol:
            omitted.append(symbol or "Unnamed")
            continue
        avg, price = row.get("average_price"), row.get("last_price")
        if not avg or not price or number(avg) <= 0 or number(price) <= 0 or row.get("discrepancy"):
            omitted.append(symbol)
            continue
        writer.writerow([symbol, exchange, qty, avg, price])
    if omitted:
        raise ValueError("Import stopped. Check exchange, price or cost basis in Kite for " +
                         ", ".join(omitted[:10]) + ". No partial portfolio loaded.")
    if empty:
        warnings.append(f"{empty} zero-quantity rows ignored.")
    if len(rows) == empty:
        raise ValueError("No long-term holdings available in this Kite session.")
    df = analyse(buf.getvalue().encode())
    df["TimeIST"] = "Unknown"
    df["Source"] = "Kite holdings"
    checked = datetime.now(IST).strftime("%d %b %Y, %H:%M IST")
    return df, checked, " ".join(warnings)
