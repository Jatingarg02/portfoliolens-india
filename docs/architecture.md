# How the application works

## Local request flow

[local.py](../local.py) serves the main dashboard on 127.0.0.1. It embeds the chart and journal scripts in the page. All API requests use POST. The server checks Host and Origin. The journal, broker holdings and basket requests also require endpoint-specific headers.

| Route | Implementation | Result |
| --- | --- | --- |
| /holdings | analysis.py | Validated CSV or XLSX rows, costs, gains and weights |
| /history | analysis.py | Matching positive series normalised to 100 |
| /kite-holdings | holdings.py and prices.py | Selected fields from a fresh broker read |
| /quotes | prices.py | Validated last prices and timestamp warnings |
| /basket | risk.py | Fixed-quantity model using common daily closes |
| /journal | storage.py and ledger.py | Saved positions, flows and daily summaries |

The CLI handles sign-in separately. The adapter restricts commands to quote, historical candle and portfolio holdings requests. Imported brokerage data is held in memory until the user saves a snapshot or exports data.

## Storage model

```mermaid
erDiagram
    pl5_days ||--|{ pl5_positions : contains
    pl5_days {
        text book PK
        text day_ist PK
        text saved_ist
        numeric net_buys
    }
    pl5_positions {
        text book PK,FK
        text day_ist PK,FK
        text symbol PK
        text exchange
        text sector
        numeric quantity
        numeric average_price
        numeric price
    }
```

The composite key gives each named portfolio one snapshot per IST day. A replacement updates the timestamp and rewrites that day's position rows in a transaction. It preserves the recorded net purchases. A failed write rolls back.

[Daily SQL](../daily.sql) defines two views. **pl5_daily** calculates portfolio totals and uses LAG to retrieve the preceding saved value within each portfolio. **pl5_sectors** aggregates by sector and divides by the day's total. The journal links interval returns only when the flow is known.

## Rendering and build

[analytics.js](../analytics.js) renders P&L bars, concentration flags and benchmark charts. [journal.js](../journal.js) renders saved history. The offline build combines the shared template, local CSV parser, ticker map and sample series. It removes the broker controls and does not embed database history. The Streamlit entry point is independent of the main JavaScript UI.
