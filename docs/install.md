# Installation and troubleshooting

Extract the entire archive first. Use the folder containing `local.py`. For a quick demo, open `PortfolioLens.html` directly. The standalone edition has CSV import and charting. The remaining instructions cover the local server.

## Windows PowerShell

Use Python 3.11 or 3.12. If the Python launcher is unavailable, substitute `python` for `py` in the first command.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-core.txt
.\Start.cmd
```

The launcher prefers the project virtual environment, then the local Codex Python runtime if present, then Python on PATH. The server opens [the dashboard](http://127.0.0.1:8768/). Stop it with Ctrl+C before switching launchers.

## macOS and Linux

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-core.txt
python local.py
```

Use `python local.py --quiet` to skip opening the browser. Windows is the primary tested platform.

## Check the first run

The eight sample stocks should total ₹5,33,370 with ₹34,325 in open gains. Click **Load sample** to reset. To test file handling, import [sample.csv](../sample.csv), then [history.csv](../history.csv). Importing new holdings clears the previous comparison.

## Optional Kite connection

The project does not bundle a brokerage client. It expects the separate Kite CLI on PATH, with access to the corresponding market data. In a private terminal, check the interface and sign in if needed.

```sh
kite --help
kite auth login
kite --json market quote NSE:INFY
```

- **Import from Kite** loads the signed-in account’s long-term positions.
- **Refresh Kite prices** retrieves a quote snapshot for the displayed symbols. Blank exchanges default to NSE. The dashboard flags missing or older timestamps. A missing price leaves the previous batch in place.
- **Model 1 year vs Nifty 50** requires historical candle access. It can take a while because it requests each instrument separately.

Check the signed-in account before saving. Use separate portfolio names for different logins. Never enter a broker password or token in a holdings file.

## Optional PostgreSQL storage

SQLite is the default when no database connection is configured. PostgreSQL is an alternative for the daily snapshot feature. Their histories stay separate.

1. Create an empty database named `portfoliolens` on a local PostgreSQL server. Use a dedicated role that can connect and create tables and views in its own schema.
2. Install the driver in the same Python environment with `python -m pip install "psycopg[binary]>=3.2,<4"`.
3. Run `PostgreSQL.cmd` on Windows or `python local.py --postgres` in a terminal with the environment activated. Enter the database name, role and password privately. The interactive launcher uses 127.0.0.1 on port 5432. A private process-level `PORTFOLIOLENS_DSN` overrides the prompt and also selects PostgreSQL in the standard launcher.
4. Verify **PostgreSQL** appears next to **Daily snapshots**. Save a snapshot, open history and run [queries.sql](../queries.sql) in pgAdmin. The app creates the daily tables and views when it connects.

A failed PostgreSQL connection stops startup. The app does not redirect writes to SQLite. See [the snapshot guide](guide.md) for storage paths and cash-flow handling.

## Optional Streamlit interface

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1
```

This alternative uses Plotly. Its PostgreSQL save button uses the separate [schema.sql](../schema.sql) and a configured DSN. Use the main local dashboard for the daily journal.

## Common problems

| Symptom | Action |
| --- | --- |
| Missing local.py | Use Extract All and launch from the extracted folder. |
| Missing pandas or openpyxl | Install the core requirements using the interpreter that starts the server. |
| Port 8768 in use | Stop the older PortfolioLens process in its terminal. |
| Kite session expired | Sign in again in a private terminal. |
| No history chart | Save observations on at least two distinct dates under the same portfolio name. |
| Linked return unavailable | Fill in net purchases for every interval, including explicit zeros for no trades. |
| Sector shows Unclassified | Provide a Sector column or update the local ticker map. |
