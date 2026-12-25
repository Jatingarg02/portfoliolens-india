"""Parameterized daily storage. Only the local server supplies position rows."""
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from decimal import Decimal, InvalidOperation

ROOT = Path(__file__).resolve().parent
DDL = (ROOT / "daily.sql").read_text(encoding="utf8")
COLUMNS = ["Symbol", "Exchange", "Sector", "Quantity", "Average", "Price"]


def local_database():
    folder = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / "PortfolioLens"
    folder.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(folder / "history-v5.sqlite3", timeout=8)
    db.execute("PRAGMA foreign_keys=ON")
    return db


def amount(value):
    if value is None or value == "":
        return None
    try:
        n = Decimal(str(value))
        if n.is_finite() and abs(n) <= 10**12:
            return str(n.quantize(Decimal("0.01")))
    except InvalidOperation:
        pass
    raise ValueError("Enter a valid signed net purchase amount.")


def execute(db, request, pg=False):
    book = request.get("book", "")
    if not isinstance(book,str) or not re.fullmatch("[a-zA-Z0-9 _-]{1,36}",book) or not book.strip():
        raise ValueError("Use a portfolio name with letters, numbers, spaces or dashes.")
    book = book.strip()
    action = request.get("action")
    def sql(statement):
        return statement.replace("?", "%s") if pg else statement
    with db:
        if not pg:
            db.execute("BEGIN IMMEDIATE")
        for stmt in DDL.split(";"):
            if not stmt.strip():
                continue
            if pg and stmt.strip().startswith("CREATE VIEW"):
                view = stmt.split()[5]
                if db.execute("SELECT to_regclass(%s)",(view,)).fetchone()[0]:
                    continue
                stmt = stmt.replace("CREATE VIEW IF NOT EXISTS","CREATE VIEW")
            db.execute(stmt)
        note = ""
        if action == "save":
            stamp, rows = request["stamp"], request["rows"]
            if not rows:
                raise ValueError("No positions to record.")
            key = (book, stamp[:10])
            cmd = "INSERT INTO pl5_days(book,day_ist,saved_ist) VALUES(?,?,?) ON CONFLICT(book,day_ist) DO "
            replace = request.get("replace") is True
            cmd += "UPDATE SET saved_ist=excluded.saved_ist" if replace else "NOTHING"
            changed = db.execute(sql(cmd), (*key,stamp)).rowcount
            if changed:
                if replace:
                    db.execute(sql("DELETE FROM pl5_positions WHERE book=? AND day_ist=?"),key)
                cur = db.cursor()
                cur.executemany(sql("INSERT INTO pl5_positions VALUES(?,?,?,?,?,?,?,?)"),
                                [(*key,*(row[k] for k in COLUMNS)) for row in rows])
                note = "Saved at " + stamp + " IST."
            else:
                note = "Today is already recorded. Use Replace today to update it."
        elif action == "flow":
            changed = db.execute(sql("UPDATE pl5_days SET net_buys=? WHERE book=? AND day_ist=?"),
                              (amount(request.get("flow")),book,request["day"])).rowcount
            if not changed:
                raise ValueError("Snapshot no longer available.")
            note = "Cash flow saved."
        elif action != "read":
            raise ValueError("Unknown history operation.")
        query = """SELECT day_ist,saved_ist,holdings,cost,market_value,unrealised,prior_value,net_buys
                   FROM pl5_daily WHERE book=? ORDER BY day_ist"""
        results = []
        factor = 1.0
        for day, stamp, count, cost, value, gain, prior, flow in db.execute(sql(query),(book,)).fetchall():
            prior = float(prior) if prior is not None else None
            flow = float(flow) if flow is not None else None
            change = float(value)-prior if prior else None
            rate = (change-flow)/prior if prior and flow is not None else None
            if prior:
                factor = factor*(1+rate) if factor is not None and rate is not None else None
            results.append(dict(day=day, stamp=stamp, count=count, cost=float(cost), value=float(value),
                           gain=float(gain), change=change, flow=flow, rate=rate,
                           cumulative=factor-1 if factor is not None else None))
        return {"book":book,"days":results,"note":note,"engine":"PostgreSQL" if pg else "SQLite"}


def postgres(request):
    import psycopg
    with psycopg.connect(os.environ["PORTFOLIOLENS_DSN"],connect_timeout=5) as db:
        return execute(db,request,True)


if __name__ == "__main__":
    try:
        print(json.dumps(postgres(json.load(sys.stdin))))
    except ValueError as exc:
        print(json.dumps({"error":str(exc)}))
    except Exception:
        print(json.dumps({"error":"PostgreSQL unavailable. Check the database, login and schema permissions."}))
