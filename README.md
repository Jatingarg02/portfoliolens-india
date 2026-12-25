# PortfolioLens India

Explore Indian equity holdings on your computer. Find the stocks driving gains and losses, see how much capital sits in one sector, and compare a portfolio with the Nifty 50.

**Try the demo** · Download and extract the repository, then open [PortfolioLens.html](PortfolioLens.html) in a browser. The demo uses eight fictional positions and a separate synthetic price history. It works offline without Python or a brokerage login.

![Sample dashboard with five sectors and three concentration flags](docs/overview.png)

## Choose a workflow

| What you want to do | Where to start |
| --- | --- |
| Explore holdings and export a report | Open the offline demo, then import a [CSV](sample.csv). |
| Load an Excel statement or connect Kite | Run the [local dashboard](docs/install.md). Kite operations are read-only. |
| Track holdings over time | Save daily snapshots from Kite to SQLite or PostgreSQL. Review [example SQL queries](queries.sql). |
| Study risk and benchmark returns | Load a [dated series](history.csv) or model one year with current quantities. |

### A worked example

In the sample, INFY has 60 shares bought at ₹1,450 and valued at ₹1,620. The position contributes ₹10,200 to unrealised gains. Across all eight positions the gain is ₹34,325 on ₹4,99,045 invested, or **6.88%**. Switch the P&L chart to **Sector** to see how much each group contributed.

## Read the comparison correctly

The chart below uses 65 synthetic observations. Its period return starts on the first observation. The overview above uses each position’s purchase cost, so the two percentages can differ.

![Illustrative benchmark comparison with beta, annualised volatility and drawdown](docs/benchmark.png)

The Kite model assumes today's quantities throughout the comparison period. It excludes actual trades and dividends. For realised experience, use a cash-flow-adjusted series. Saved snapshots estimate linked price returns only after net purchases are supplied for each interval. See the [calculation guide](docs/guide.md) for formulas and limitations.

## Architecture

```mermaid
flowchart TD
    A[CSV or XLSX] --> B[Python import and validation]
    K[Kite CLI] -->|Holdings| B
    K -->|Quotes and candles| C[Pricing and risk model]
    B --> D[Local dashboard]
    C --> D
    D -->|Save from Kite| E[Snapshot service]
    K -->|Fresh holdings| E
    E --> F[(SQLite or PostgreSQL)]
    F -->|Daily totals| D
    G[Sample or CSV] --> H[Standalone HTML]
```

The local server binds to loopback. Pandas handles the portfolio calculations, JavaScript draws the charts, and SQL views summarise recorded holdings. The [architecture notes](docs/architecture.md) map these components to source files.

## Run locally

With Python 3.11 or 3.12 in a virtual environment, run the following from the extracted folder.

```sh
python -m pip install -r requirements-core.txt
python local.py
```

Open [the local dashboard](http://127.0.0.1:8768/) and keep the terminal open. See [installation and troubleshooting](docs/install.md) for Windows launchers, optional dependencies and PostgreSQL.

## Privacy

Use the authenticated dashboard only on a trusted personal machine. It has no user accounts or access controls for remote deployment. Keep brokerage statements, exported reports, passwords, database files and screenshots of real holdings outside the repository. The demo has no order placement or account connection. See [security notes](SECURITY.md).

## Development

[Contributing and testing](CONTRIBUTING.md) covers the Python tests, JavaScript checks and rebuilding the offline page. The project is independent of Zerodha and NSE. It is for portfolio analysis and education.

## License

[MIT](LICENSE)
