CREATE TABLE IF NOT EXISTS lens_holdings (
    snapshot uuid NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT now(),
    symbol text NOT NULL,
    sector text NOT NULL,
    quantity numeric NOT NULL CHECK (quantity > 0),
    average_price numeric NOT NULL CHECK (average_price > 0),
    price numeric NOT NULL CHECK (price > 0),
    PRIMARY KEY (snapshot, symbol)
);

CREATE OR REPLACE VIEW lens_sector_summary AS
SELECT snapshot, sector, SUM(quantity * price) AS market_value,
       SUM(quantity * (price - average_price)) AS unrealised_gain,
       100 * SUM(quantity * price) / SUM(SUM(quantity * price)) OVER (PARTITION BY snapshot) AS weight_pct
FROM lens_holdings
GROUP BY snapshot, sector;
