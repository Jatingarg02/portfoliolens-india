import json
import subprocess
import unittest
from unittest.mock import patch
from analysis import analyse
from holdings import prepare, fetch_holdings

ROW = dict(tradingsymbol="INFY", exchange="NSE", quantity=8, t1_quantity=2,
           realised_quantity=8, average_price=100, last_price=115, isin="PRIVATE")


class ImportTests(unittest.TestCase):
    def test_read_only(self):
        with patch("prices.shutil.which",return_value="kite"), patch("prices.subprocess.run") as run:
            for payload in [[ROW], {"data":[ROW]}]:
                run.return_value=subprocess.CompletedProcess([],0,json.dumps(payload).encode(),b"")
                df, _, _ = fetch_holdings()
                self.assertEqual(run.call_args.args[0],["kite","--json","portfolio","holdings"])
                self.assertEqual(df.Quantity.sum(),10)
                self.assertEqual(df.Gain.sum(),150)
                self.assertEqual(df.Sector.iloc[0],"Technology")
                self.assertNotIn("PRIVATE",df.to_json())

    def test_no_partial_import(self):
        for items in [[],[ROW,dict(ROW,average_price=0)],[dict(ROW,discrepancy=True)],[ROW,ROW]]:
            with self.assertRaises(ValueError):
                prepare(items)

    def test_sector_priority(self):
        df=analyse(b"Symbol,Qty,Average,Price,Sector\nINFY,1,10,10,Custom\nSBIN,1,10,10,\nZZ,1,10,10,")
        self.assertEqual(dict(zip(df.Symbol,df.Sector)),dict(INFY="Custom",SBIN="Banking",ZZ="Unclassified"))

    def test_zero_quantity(self):
        df, _, note=prepare([ROW,dict(ROW,quantity=0,t1_quantity=0)])
        self.assertEqual(len(df),1)
        self.assertIn("zero-quantity",note)
