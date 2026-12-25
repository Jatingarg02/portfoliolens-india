"""Read-only quote adapter. The CLI owns authentication."""
import json
import os
import math
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def quotes(keys):
    if not isinstance(keys, list) or not 1 <= len(keys) <= 500:
        raise ValueError("Select 1–500 stocks per refresh.")
    if not all(isinstance(k, str) and re.fullmatch(r"(NSE|BSE):[A-Z0-9][A-Z0-9&_.-]{0,49}", k) for k in keys):
        raise ValueError("Check exchange and trading symbols. Only NSE and BSE equities are supported.")
    result = read_kite("market", "quote", *keys)
    if not isinstance(result, dict):
        raise ValueError("Unexpected quote format.")
    return clean(result, keys)


def read_kite(group, action, *keys):
    if (group, action) not in (("market","quote"), ("portfolio","holdings"),("historical","candles")):
        raise ValueError("Unsupported Kite request.")
    cli = shutil.which("kite")
    if not cli:
        raise ValueError("Kite CLI missing. Check that kite is on PATH.")
    try:
        response = subprocess.run([cli, "--json", group, action, *keys],
                                  env={k:v for k,v in os.environ.items() if k not in ("PORTFOLIOLENS_DSN","PGPASSWORD")},
                                  stdin=subprocess.DEVNULL, capture_output=True, timeout=18,
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        payload = json.loads(response.stdout or response.stderr)
    except subprocess.TimeoutExpired:
        raise ValueError("Kite timed out. Check connectivity and try again.") from None
    except (ValueError, OSError):
        raise ValueError("Could not read Kite CLI output. Check kite --help.") from None
    if not response.returncode and isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        raise ValueError("Unexpected Kite response.")
    if response.returncode or payload.get("error") or payload.get("ok") is False:
        error = str(payload.get("error", "")).lower()
        if any(word in error for word in ("dns", "connect", "network")):
            raise ValueError("Cannot reach Kite. Check network and DNS.")
        if any(word in error for word in ("token", "login", "session", "auth")):
            raise ValueError("Check your session. Run kite auth login in your own terminal.")
        raise ValueError("Kite rejected the request. Check quote access and session.")
    return payload.get("data", payload)


def clean(result, keys):
    prices = {}
    missing = []
    now = datetime.now(IST)
    for key in keys:
        q = result.get(key)
        price = q.get("last_price") if isinstance(q, dict) else None
        if type(price) not in (float, int) or not math.isfinite(price) or price <= 0:
            missing.append(key)
            continue
        stamp = q.get("last_trade_time") or q.get("timestamp")
        try:
            dt = datetime.fromisoformat(str(stamp))
            dt = dt.astimezone(IST) if dt.tzinfo else dt.replace(tzinfo=IST)
            age = (now - dt).total_seconds()
            time = dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            age, time = -1, "Unknown"
        prices[key] = {"Price":price, "TimeIST":time,
                       "Source":"Kite" if 0 <= age <= 120 else "Kite · old or unverified"}
    if missing:
        raise ValueError("No usable price for " + ", ".join(missing[:8]) +
                         (" …" if len(missing)>8 else "") + ". Check symbols and exchanges.")
    return {"prices":prices, "checked":now.strftime("%Y-%m-%d %H:%M:%S IST")}


def update(frame):
    from analysis import calculate
    keys = (frame.Exchange + ":" + frame.Symbol).tolist()
    batch = quotes(keys)
    updated = frame.copy()
    for name in ("Price", "Source", "TimeIST"):
        updated[name] = [batch["prices"][key][name] for key in keys]
    return calculate(updated), batch["checked"]
