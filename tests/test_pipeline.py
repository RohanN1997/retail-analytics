"""Small, explicitly synthetic edge-case fixtures test logic, not business findings."""
import unittest
import pandas as pd
from src.pipeline import clean, EXPECTED

def sample():
    return pd.DataFrame([
        ["001","A","Item",2,"2011-01-01 12:00",1.125,101,"UK"],
        ["001","A","Item",2,"2011-01-01 12:00",1.125,101,"UK"],
        ["C001","A","Item",-1,"2011-01-02 12:00",1.125,101,"UK"],
        ["002","B","Item",1,"2011-01-02 12:00",3,None,"UK"],
        ["003","B","Free",1,"2011-01-02 12:00",0,102,"UK"],
        ["004","B","Invalid",1,"2011-01-02 12:00",-1,102,"UK"],
        ["005","B","Item",1,"bad date",2,102,"UK"],
        ["C006","B","Invalid cancellation",1,"2011-01-02 12:00",2,102,"UK"],
        ["007","B","Zero quantity",0,"2011-01-02 12:00",2,102,"UK"],
    ], columns=EXPECTED)

class PipelineTests(unittest.TestCase):
    def test_dispositions_and_value(self):
        fact, audit, excluded = clean(sample())
        self.assertEqual(len(fact),3)
        self.assertEqual(audit["raw_rows"],9)
        self.assertEqual(audit["included_missing_customer_id"],1)
        self.assertEqual(set(excluded.disposition),{
            "exact_repeat","zero_price","invalid_numeric","missing_required",
            "positive_cancellation","zero_quantity"})
        self.assertEqual(int(fact.value_1e4.sum()),41250)
        self.assertEqual(audit["repeat_net_value_if_included_1e4"],22500)
        self.assertEqual(fact.iloc[0].invoice_no,"001")
    def test_schema_failure(self):
        with self.assertRaises(ValueError):
            clean(sample().drop(columns=["Country"]))
    def test_outliers_retained(self):
        rows = [["001","A","Item",1,"2011-01-01",1,101,"UK"] for _ in range(10)]
        for i,row in enumerate(rows):
            row[0] = str(i)
        rows[-1][5] = 100
        fact, _, _ = clean(pd.DataFrame(rows,columns=EXPECTED))
        self.assertEqual(len(fact),10)
        self.assertEqual(int(fact.high_value_flag.sum()),1)

if __name__ == "__main__":
    unittest.main()
