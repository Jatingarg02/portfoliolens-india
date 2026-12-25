import io
import unittest
from openpyxl import Workbook
from analysis import analyse, benchmark

HEADER = b"Instrument,Qty.,Avg. cost,LTP\n"


class Tests(unittest.TestCase):
    def test_returns(self):
        df = analyse(HEADER + b"AAA,3,100,120\nBBB,1,100,40")
        self.assertEqual(df.Gain.sum(), 0)
        self.assertEqual(df.WeightPct.tolist(), [90, 10])
        self.assertEqual(df.ReturnPct.tolist(), [20, -60])
        self.assertEqual(df.Sector.iloc[0], "Unclassified")

    def test_excel(self):
        book = Workbook()
        sheet = book.active
        sheet.append(["Holdings report"])
        sheet.append(["Symbol","Quantity Available","Average Price","Previous Closing Price","Sector"])
        sheet.append(["INFY",5,"1,000",1250,"Technology"])
        data = io.BytesIO()
        book.save(data)
        self.assertEqual(analyse(data.getvalue()).Gain.sum(), 1250)

    def test_bad_rows(self):
        for body in [b"AAA,-1,3,4", b"AAA,1,,4", b"AAA,1,2,NaN", b"AAA,1,1,1\naaa,1,1,1", b"=cmd,1,2,3"]:
            with self.assertRaises(ValueError):
                analyse(HEADER + body)

    def test_index(self):
        levels = benchmark(b"Date,Portfolio,Nifty50\n2026-02-01,120,210\n2026-01-01,100,200")
        self.assertEqual(levels.iloc[-1].tolist(), [120,105])

    def test_duplicate_date(self):
        with self.assertRaises(ValueError):
            benchmark(b"Date,Portfolio,Nifty50\n2026-01-01,100,200\n2026-01-01,120,210")
