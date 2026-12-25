import unittest
from unittest.mock import patch
import pandas as pd
from risk import basket, concentration, statistics


class Analytics(unittest.TestCase):
    def test_drawdown(self):
        series=pd.DataFrame({"Portfolio":[100,120,90,125],"Nifty50":[100]*4},
                            index=pd.bdate_range("2025-01-01",periods=4))
        stats=statistics(series)
        self.assertAlmostEqual(stats["drawdown"],-.25)
        self.assertIsNone(stats["beta"])
        self.assertIsNone(stats["volatility"])

    def test_beta(self):
        x=pd.Series([0]+[.01,-.01]*10)
        levels=pd.DataFrame({"Portfolio":(1+2*x).cumprod(),"Nifty50":(1+x).cumprod()})
        levels.index=pd.bdate_range("2025-01-01",periods=len(x))
        stats=statistics(levels)
        self.assertAlmostEqual(stats["beta"],2)
        self.assertAlmostEqual(stats["volatility"],.02*(252*20/19)**.5)
        levels["Nifty50"]=100
        self.assertIsNone(statistics(levels)["beta"])

    def test_score(self):
        self.assertEqual(concentration(pd.DataFrame({"WeightPct":[25]*4})),50)

    @patch("risk.time.sleep")
    @patch("risk.read_kite")
    def test_alignment(self,cli,sleep):
        from datetime import datetime,timedelta
        from prices import IST
        dates=[str(datetime.now(IST).date()-timedelta(days=i)) for i in [6,5,4]]
        cli.side_effect=[{"NSE:NIFTY 50":{"instrument_token":1},"NSE:A":{"instrument_token":2},"BSE:B":{"instrument_token":3}},
                         {"candles":[[d,0,0,0,v,0] for d,v in zip(dates,[100,110,115])]},
                         [{"date":dates[0],"close":50},{"date":dates[2],"close":70}],
                         [[dates[0],0,0,0,100],[dates[2],0,0,0,80]]]
        frame=basket([dict(key="NSE:A",qty=2),dict(key="BSE:B",qty=1)])
        self.assertEqual(frame.Portfolio.tolist(),[100,110])
        self.assertEqual(frame.Nifty50.tolist(),[100,115])
        self.assertEqual(cli.call_count,4)

    def test_reject_bad_request(self):
        for items in [[],[dict(key="--help",qty=2)],[dict(key="NSE:A",qty=0)]]:
            with self.assertRaises(ValueError):
                basket(items)
