import json
import os
from datetime import datetime
from prices import IST
import storage
import webbrowser
from prices import quotes
from risk import basket
from holdings import fetch_holdings
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from analysis import LIMIT, analyse, benchmark

ROOT = Path(__file__).parent


class LoopbackServer(ThreadingHTTPServer):
    def server_bind(self):
        # No DNS lookup is needed for an explicit loopback address.
        self.socket.bind(self.server_address)
        self.server_name, self.server_port = self.socket.getsockname()


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/favicon.ico":
            return self.reply(b"",status=204)
        if self.path == "/":
            page = (ROOT / "dashboard.html").read_text(encoding="utf8")
            engine = "PostgreSQL" if os.getenv("PORTFOLIOLENS_DSN") else "SQLite"
            panel = (ROOT / "journal.html").read_text(encoding="utf8").replace("__ENGINE__",engine)
            page = page.replace("<!-- daily ledger -->",panel).replace("// ledger module",(ROOT / "journal.js").read_text(encoding="utf8"))
            self.reply(page.replace("// analytics module",(ROOT / "analytics.js").read_text(encoding="utf8")).encode(), "text/html")
        elif self.path in ("/sample.csv", "/history.csv"):
            self.reply((ROOT / self.path[1:]).read_bytes(), "text/csv")
        else:
            self.send_error(404)

    def do_POST(self):
        if (self.headers.get("Origin") != "http://127.0.0.1:8768" or
                self.headers.get("Host") != "127.0.0.1:8768"):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= LIMIT:
                raise ValueError("Choose a non-empty file up to 5 MB.")
            data = self.rfile.read(size)
            if self.path == "/journal":
                if self.headers.get("X-PortfolioLens") != "journal":
                    return self.send_error(403)
                inp = json.loads(data)
                req = {k:inp.get(k) for k in ("book","action","replace","day","flow")}
                if req["action"] == "save":
                    snapshot, _, _ = fetch_holdings()
                    req["rows"] = snapshot.to_dict(orient="records")
                    req["stamp"] = datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")
                try:
                    result = storage.run(req)
                except ValueError:
                    raise
                except Exception:
                    raise ValueError("Database unavailable. Check the connection and permissions.") from None
                return self.reply(json.dumps(result,allow_nan=False).encode())
            if self.path == "/kite-holdings":
                if self.headers.get("X-PortfolioLens") != "holdings":
                    return self.send_error(403)
                book = None if data == b"import" else json.loads(data).get("book")
                frame, checked, note = fetch_holdings()
                payload = {"rows":json.loads(frame.to_json(orient="records")),"checked":checked,"note":note}
                if book:
                    try:
                        payload["journal"] = storage.run(dict(action="save",book=book,
                            rows=frame.to_dict(orient="records"),stamp=datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")))
                    except Exception:
                        payload["storageError"] = "Holdings imported but snapshot failed. Check portfolio name and database."
                return self.reply(json.dumps(payload).encode())
            if self.path == "/quotes":
                return self.reply(json.dumps(quotes(json.loads(data))).encode())
            if self.path in ("/history","/basket"):
                if self.path == "/basket" and self.headers.get("X-PortfolioLens") != "history":
                    return self.send_error(403)
                frame = (basket(json.loads(data)) if self.path == "/basket" else benchmark(data)).reset_index()
                frame.Date = frame.Date.dt.strftime("%Y-%m-%d")
            else:
                frame = analyse(data)
            self.reply(frame.to_json(orient="records").encode())
        except Exception as exc:
            msg = str(exc) if type(exc) is ValueError else "Cannot read file. Check the sample format."
            self.reply(json.dumps({"error": msg}).encode(), status=400)


if __name__ == "__main__":
    import sys
    if "--postgres" in sys.argv and not os.environ.get("PORTFOLIOLENS_DSN"):
        from getpass import getpass
        from urllib.parse import quote
        print("Use a dedicated local database and a role with schema permissions.")
        dbname = input("Database [portfoliolens]: ").strip() or "portfoliolens"
        user = input("PostgreSQL role [postgres]: ").strip() or "postgres"
        password = getpass("PostgreSQL password (session only): ")
        os.environ["PORTFOLIOLENS_DSN"] = ("postgresql://" + quote(user,safe="") + ":" +
            quote(password,safe="") + "@127.0.0.1:5432/" + quote(dbname,safe=""))
        del password
    if os.environ.get("PORTFOLIOLENS_DSN"):
        try:
            storage.run({"book":"Main","action":"read"})
        except Exception:
            sys.exit("Cannot open PostgreSQL. Check the database exists and the role can create tables and views. No fallback was used.")
    with LoopbackServer(("127.0.0.1", 8768), Handler) as server:
        print("Open http://127.0.0.1:8768   |   Ctrl+C to stop", flush=True)
        import sys
        if "--quiet" not in sys.argv:
            webbrowser.open("http://127.0.0.1:8768")
        server.serve_forever()
