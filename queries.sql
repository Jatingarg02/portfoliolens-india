-- Saved values, open gains and changes since the preceding capture.
SELECT book, day_ist, holdings, cost, market_value, unrealised,
       market_value - prior_value AS value_change, net_buys,
       (market_value - prior_value - net_buys) * 100.0 / NULLIF(prior_value, 0) AS estimated_return_pct
FROM pl5_daily ORDER BY book, day_ist;

-- Latest sector weights for each portfolio.
SELECT s.* FROM pl5_sectors s
JOIN (SELECT book, MAX(day_ist) AS day_ist FROM pl5_days GROUP BY book) latest
USING (book, day_ist) ORDER BY book, weight_pct DESC;

-- Largest open gains and losses, ranked by absolute size within each date.
SELECT book, day_ist, symbol, sector, quantity * (price-average_price) AS open_gain,
 DENSE_RANK() OVER (PARTITION BY book, day_ist ORDER BY ABS(quantity*(price-average_price)) DESC) AS magnitude_rank
FROM pl5_positions ORDER BY book,day_ist,magnitude_rank;
