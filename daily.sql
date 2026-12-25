CREATE TABLE IF NOT EXISTS pl5_days (
  book TEXT NOT NULL,
  day_ist TEXT NOT NULL,
  saved_ist TEXT NOT NULL,
  net_buys NUMERIC,
  PRIMARY KEY(book, day_ist)
);
CREATE TABLE IF NOT EXISTS pl5_positions (
  book TEXT NOT NULL,
  day_ist TEXT NOT NULL,
  symbol TEXT NOT NULL,
  exchange TEXT NOT NULL,
  sector TEXT NOT NULL,
  quantity NUMERIC NOT NULL CHECK(quantity>0),
  average_price NUMERIC NOT NULL CHECK(average_price>0),
  price NUMERIC NOT NULL CHECK(price>0),
  PRIMARY KEY(book,day_ist,symbol),
  FOREIGN KEY(book,day_ist) REFERENCES pl5_days(book,day_ist)
);
CREATE VIEW IF NOT EXISTS pl5_daily AS
WITH totals AS (
 SELECT book, day_ist, COUNT(*) AS holdings,
 SUM(quantity*average_price) AS cost, SUM(quantity*price) AS market_value
 FROM pl5_positions GROUP BY book,day_ist
)
SELECT book, day_ist, saved_ist, holdings, cost, market_value, market_value-cost AS unrealised,
 LAG(market_value) OVER (PARTITION BY book ORDER BY day_ist) AS prior_value, net_buys
FROM totals JOIN pl5_days USING(book,day_ist);
CREATE VIEW IF NOT EXISTS pl5_sectors AS
SELECT book,day_ist,sector,SUM(quantity*price) AS market_value,
 SUM(quantity*(price-average_price)) AS unrealised,
 100.0*SUM(quantity*price)/SUM(SUM(quantity*price)) OVER(PARTITION BY book,day_ist) AS weight_pct
FROM pl5_positions GROUP BY book,day_ist,sector;
