# Data and calculations

## Daily snapshots

Use Start.cmd for SQLite (default file %LOCALAPPDATA%/PortfolioLens/history-v5.sqlite3). For PostgreSQL 17, create an empty database named portfoliolens in pgAdmin, then start PostgreSQL.cmd instead. Stop the previous v5 window with Ctrl+C before switching modes. Both use port 8768. Enter your local database name, role and password in the terminal only. Use a dedicated role with schema permissions. The launcher also accepts PORTFOLIOLENS_DSN from the process environment. Credentials are never embedded in the project. The server uses psycopg from requirements.txt or the local PostgreSQL 17 pgAdmin Python runtime. Failed PostgreSQL connections stop startup. The databases have independent histories. Use one consistently. The optional Streamlit UI still has its own legacy snapshot table.

Under Daily snapshots, use one name per Kite login. Open history retrieves previous records. Enable Save the first Kite import each day in this tab to save when you click Import from Kite. This opt-in resets on reload or portfolio name change. Save today from Kite reads the currently signed-in account afresh even if the page displays sample data. Only real holdings are saved. Replace today re-reads Kite and updates the same IST date after confirmation. The saved time is not the market timestamp. Use this once each trading day at a consistent time. There is no unattended background login or historical backfill. Local data and exports are private financial records. Do not commit them.

Enter the rupee amount bought minus proceeds sold for each interval. Enter zero explicitly for no trades. If you hold stocks only and deposit uninvested cash, leave that deposit out. Interval price return = (ending value minus starting value minus net buys) divided by starting value. Link intervals by multiplying one plus each return, then subtract one. The estimate assumes end-of-interval cash flows, ignores dividends, brokerage, taxes and uninvested cash, and is not broker XIRR. Unusual intraday trading, transfers and corporate actions may distort results. Unknown flows suppress linked performance until filled. CSV rates are decimals.

Use daily.sql for the table and view definitions. Run queries.sql in pgAdmin after saving data. The separate schema.sql belongs to Streamlit. Test with python -m unittest and node check_journal.js. The standalone HTML edition has no database access.

## Analytics

Use the stock/sector and INR/Percent menus to compare unrealised gains. Sector returns are total gains divided by total cost. Select any bar for the amounts. The concentration score is 100 times the square root of the sum of squared current position weights (fractions). One position scores 100, four equal positions score 50. This is a project-specific exposure indicator, not a comprehensive risk rating. The 15% position and 30% group flags are illustrative thresholds, not trading recommendations.

Choose one of two independent histories.

* Model 1 year vs Nifty 50 requests daily closes via the signed-in Kite CLI for up to 60 holdings and the index, ending yesterday IST. Allow time for one request per instrument. It assumes current quantities throughout, keeps common dates only and normalises both series to 100 at the first common observation. This can shorten the period, especially with IPOs and suspensions. Historical access is required. Corporate actions and the choice of surviving stocks may distort results. No dividends, transaction costs or actual historical trades are modelled.
* Import history from a CSV with Date (YYYY-MM-DD), Portfolio and Nifty50. Use daily positive, cash-flow-adjusted portfolio levels and a consistent benchmark. Never treat deposits as returns. The included series is fictional. A fresh holdings import clears historical charts. The HTML-only edition supports CSV analytics without Kite.

Maximum drawdown is the worst percentage fall from a previous observed peak. Beta is covariance of simple returns divided by the variance of benchmark returns. Annualised volatility is sample standard deviation of simple returns times sqrt(252). Beta and volatility require at least 20 returns, average spacing at most 2.2 calendar days and no gap over 7 days. This checks spacing, not the exchange calendar. Zero index variance makes beta undefined. A short sample can be unreliable. Charts use equal spacing per observation.

Run python -m unittest, node check.js, node check_prices.js and node check_risk.js. Use Start.cmd to serve dashboard.html, which requires analytics.js. The standalone PortfolioLens.html embeds the module.

Import runs the read-only portfolio holdings command on demand. It replaces the sample, clears the comparison and uses quantity plus T1 quantity. Zero balances are skipped. Unsupported exchanges, discrepancies or missing cost/price stop the import. Intraday positions, separate mutual fund accounts and separate margin balances are outside this view. Check the result against your broker before relying on it. Refresh prices to retrieve quote timestamps. Re-import for changed quantities. Exports and any optional database saves contain personal information.

The curated local sectors.json groups symbols by broad sector. Supplied file labels take priority. Missing matches appear as Unclassified. For a correction, edit the map and restart or export CSV, edit Sector and reimport. The standalone HTML supports sector identification for CSV only. Run python build.py to embed a revised map in that page.


## Import rules

- Use sample.csv as the template. Common Zerodha headings include Instrument, Qty., Avg. cost and LTP, or Symbol, Quantity Available, Average Price and Previous Closing Price. LTP takes priority. Verify that Quantity Available includes the shares you want to track. Pledged and unsettled columns are not added.
- Use one row per stock with positive quantity, average and price. Use an equity-only file. Funds are not automatically excluded. Sector is optional. Unclassified is a group of unknown sectors. The Python importer reads the first visible sheet with matching holdings. Only use trusted, unencrypted files under 5 MB.
- For offline CSV use UTF-8 and ordinary comma-separated values. Avoid embedded double quotes. For full CSV parsing use Python.
- For benchmarks use history.csv with Date (YYYY-MM-DD), Portfolio and Nifty50 on matching dates, no deposits or withdrawals. Use comparable series, e.g. price-only returns for both. Each is divided by its starting value and multiplied by 100. This is separate from buy-to-date holdings P&L. The sample is illustrative.
- Concentration measures exposure, not volatility or a forecast. No realised trades, splits, fees, dividends or taxes are calculated. Adjust input prices and quantities for corporate actions. Values use floating point for analysis, not accounting.

## First exercise

Start in analysis.py with analyse(). For INFY, multiply 60 by ₹1,450 and by ₹1,620. Subtract ₹87,000 from ₹97,200 to get ₹10,200. Check the row in the dashboard. Across the sample, cost is ₹4,99,045 and value is ₹5,33,370. Divide the ₹34,325 gain by total cost to find the return. Why would averaging eight percentages give a different answer?

Next trace the groupby in app.py and the SQL view in schema.sql. Both sum position values by sector. Try moving a stock between sectors in a copy of sample.csv. Total value should stay fixed.
