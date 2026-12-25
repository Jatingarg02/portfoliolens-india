import json
import subprocess
import unittest
from unittest.mock import patch
from datetime import datetime
from prices import IST, clean, quotes, update
from analysis import analyse


class QuoteTests(unittest.TestCase):
    def test_batched_refresh(self):
        df = analyse(b"Symbol,Exchange,Qty,Avg cost,LTP\nINFY,,1,100,110\nABC,BSE,2,40,20")
        payload = {"data":{"NSE:INFY":{"last_price":80,"last_trade_time":datetime.now(IST).isoformat()},
                           "BSE:ABC":{"last_price":60,"timestamp":"2020-01-01 12:00:00"}}}
        result = subprocess.CompletedProcess([],0,json.dumps(payload).encode(),b"")
        with patch("prices.shutil.which",return_value="kite"), patch("prices.subprocess.run",return_value=result) as run:
            new, _ = update(df)
            self.assertEqual(run.call_args.args[0],["kite","--json","market","quote","NSE:INFY","BSE:ABC"])
        self.assertEqual(new.Symbol.tolist(), ["ABC","INFY"])
        self.assertEqual(new.WeightPct.tolist(),[60,40])
        self.assertEqual(new.Gain.sum(),20)
        self.assertEqual(df.Gain.sum(),-30)
        self.assertIn("old",new.Source.iloc[0])
        self.assertEqual(new.Source.iloc[1],"Kite")

    def test_reject_partial(self):
        for q in [{},{"last_price":0},{"last_price":float("nan")}]:
            with self.assertRaisesRegex(ValueError,"BSE:ABC"):
                clean({"NSE:INFY":{"last_price":100},"BSE:ABC":q},["NSE:INFY","BSE:ABC"])

    def test_bad_key(self):
        for keys in [[],["--help"],["NSE:ABC;"],["NFO:FUT"],["NSE:X"]*501]:
            with self.assertRaises(ValueError):
                quotes(keys)

    def test_session(self):
        with patch("prices.shutil.which",return_value="kite"), patch("prices.subprocess.run") as run:
            run.return_value=subprocess.CompletedProcess([],1,b'{"error":{"message":"Invalid token"}}',b"")
            with self.assertRaisesRegex(ValueError,"kite auth login"):
                quotes(["NSE:INFY"])
            run.side_effect=subprocess.TimeoutExpired("kite",18)
            with self.assertRaisesRegex(ValueError,"timed out"):
                quotes(["NSE:INFY"])
