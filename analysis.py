"""Holdings calculations shared by both interfaces."""
import csv
import json
from pathlib import Path
import io
import math
import re
import zipfile
import pandas as pd
from openpyxl import load_workbook

SECTORS = {symbol: sector for sector, tickers in
           json.loads(Path(__file__).with_name("sectors.json").read_text(encoding="utf8")).items()
           for symbol in tickers.split()}

LIMIT = 5_000_000
FIELDS = {
    "Symbol": ["symbol", "instrument", "tradingsymbol", "stock"],
    "Quantity": ["quantityavailable", "qty", "quantity", "netqty"],
    "Average": ["averageprice", "avgcost", "avgprice", "averagecost", "average"],
    "Price": ["ltp", "lastprice", "previousclosingprice", "closingprice", "cmp", "price"],
    "Exchange": ["exchange", "exch"],
    "Sector": ["sector", "industry"],
}


def sheets(data):
    if len(data) > LIMIT:
        raise ValueError("Choose a file under 5 MB.")
    if data.startswith(b"PK"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(f.file_size for f in z.infolist()) > 40_000_000:
                raise ValueError("Workbook too large when expanded.")
        book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        try:
            for sheet in book:
                if sheet.sheet_state == "visible":
                    yield sheet.iter_rows(values_only=True)
        finally:
            book.close()
    else:
        raw = data.decode("utf-8-sig")
        yield csv.reader(io.StringIO(raw), delimiter=";" if raw.count(";") > raw.count(",") else ",")


def parse(data):
    for rows in sheets(data):
        columns = None
        records = []
        for line, row in enumerate(rows, 1):
            if line > 10000:
                raise ValueError("Please use fewer than 10,000 rows.")
            if columns is None:
                names = [re.sub("[^a-z0-9]", "", str(v).lower()) for v in row]
                columns = {key: next((names.index(a) for a in aliases if a in names), None)
                           for key, aliases in FIELDS.items()}
                if any(columns[k] is None for k in ("Symbol","Quantity","Average","Price")):
                    columns = None
                continue

            def cell(key):
                i = columns[key]
                return str(row[i]).strip() if i is not None and i < len(row) and row[i] is not None else ""

            symbol = cell("Symbol").upper()
            if symbol in ("TOTAL", "GRAND TOTAL"):
                break
            if not symbol and not any(cell(k) for k in FIELDS):
                continue
            if not re.fullmatch(r"[A-Z0-9][A-Z0-9&_. -]{0,60}", symbol):
                raise ValueError(f"Row {line} needs a valid stock symbol.")
            values = []
            for key in ("Quantity", "Average", "Price"):
                try:
                    num = float(cell(key).replace(",", "").replace("₹", ""))
                    if not math.isfinite(num) or not 0 < num <= 1e12:
                        raise ValueError
                except ValueError:
                    raise ValueError(f"Row {line} needs a positive number for {key}.") from None
                values.append(num)
            sector = cell("Sector")
            if sector.lower() in ("", "unknown", "unclassified", "n/a", "-"):
                sector = SECTORS.get(symbol, "Unclassified")
            if sector.startswith(("=", "+", "-", "@")):
                sector = "'" + sector
            exchange = cell("Exchange").upper() or "NSE"
            if not re.fullmatch("[A-Z0-9_-]{1,16}", exchange) or exchange.startswith("-"):
                raise ValueError(f"Row {line} needs a valid exchange.")
            records.append([symbol, sector, *values, exchange])
        if records:
            return pd.DataFrame(records, columns=["Symbol","Sector","Quantity","Average","Price","Exchange"])
    raise ValueError("No holdings found. Use Symbol, Quantity, Average Price, LTP and optional Sector.")


def analyse(data):
    df = parse(data)
    if df.Symbol.duplicated().any():
        raise ValueError("Combine repeated symbols into one row per stock before importing.")
    return calculate(df)


def calculate(df):
    df["Cost"] = df.Quantity * df.Average
    df["Value"] = df.Quantity * df.Price
    df["Gain"] = df.Value - df.Cost
    df["ReturnPct"] = 100 * df.Gain / df.Cost
    df["WeightPct"] = 100 * df.Value / df.Value.sum()
    return df.sort_values("Value", ascending=False).reset_index(drop=True)


def benchmark(data):
    """Compare matched endpoint levels for a cash-flow-free interval."""
    h = pd.read_csv(io.BytesIO(data), usecols=["Date", "Portfolio", "Nifty50"])
    h["Date"] = pd.to_datetime(h.Date, format="%Y-%m-%d", errors="raise")
    if len(h) < 2 or h.Date.isna().any() or h.Date.duplicated().any():
        raise ValueError("Provide two or more distinct dates.")
    levels = h.sort_values("Date").set_index("Date")[["Portfolio","Nifty50"]].astype(float)
    if not all(math.isfinite(x) and x > 0 for x in levels.to_numpy().flat):
        raise ValueError("All levels must be positive and finite.")
    return levels / levels.iloc[0] * 100
