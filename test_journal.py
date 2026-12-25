import sqlite3
import tempfile
import unittest
from pathlib import Path
from ledger import execute

ROW = dict(Symbol="AAA",Exchange="NSE",Sector="Test",Quantity=2,Average=40,Price=50)


class Journal(unittest.TestCase):
    def setUp(self):
        folder=tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file=Path(folder.name)/"test.sqlite"
        self.db=sqlite3.connect(self.file)
        self.addCleanup(self.db.close)

    def save(self,day,price,**more):
        return execute(self.db,dict(action="save",book="A",stamp=day+" 15:30:00",
                               rows=[dict(ROW,Price=price)],**more))["days"]

    def test_duplicate_and_replace(self):
        self.save("2026-01-01",50)
        self.assertEqual(self.save("2026-01-01",99)[0]["value"],100)
        self.assertEqual(self.save("2026-01-01",55,replace=True)[0]["gain"],30)
        self.assertEqual(execute(self.db,dict(action="read",book="B"))["days"],[])
        with sqlite3.connect(self.file) as other:
            self.assertEqual(execute(other,dict(action="read",book="A"))["days"][0]["value"],110)
        other.close()

    def test_known_net_purchases_and_sales(self):
        self.save("2026-01-01",50)
        self.save("2026-01-02",65)
        self.assertIsNone(self.save("2026-01-03",62.5)[-1]["cumulative"])
        def flow(date,value):
            return execute(self.db,dict(action="flow",book="A",day=date,flow=value))["days"]
        self.assertAlmostEqual(flow("2026-01-02",20)[1]["rate"],.1)
        self.assertAlmostEqual(flow("2026-01-03",-5)[2]["cumulative"],.1)
        self.assertAlmostEqual(flow("2026-01-03",0)[2]["cumulative"],1.1*125/130-1)
        self.assertIsNone(flow("2026-01-02","")[2]["cumulative"])
        with self.assertRaises(ValueError):
            flow("2026-01-02","NaN")

    def test_rollback(self):
        self.save("2026-01-01",50)
        with self.assertRaises(sqlite3.IntegrityError):
            self.save("2026-01-01",-1,replace=True)
        self.assertEqual(self.db.execute("SELECT market_value FROM pl5_daily").fetchone()[0],100)
        self.assertEqual(self.db.execute("SELECT weight_pct FROM pl5_sectors").fetchone()[0],100)
        for sql in Path(__file__).with_name("queries.sql").read_text().split(";"):
            if sql.strip():
                self.db.execute(sql).fetchall()

    def test_invalid_book(self):
        with self.assertRaises(ValueError):
            execute(self.db,dict(book=" ",action="read"))
