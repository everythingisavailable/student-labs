import csv
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from geo_audit import REQUIRED,read_rows,calculate

class AuditTests(unittest.TestCase):
    def fixture(self):
        return [dict(zip(REQUIRED,r)) for r in [
            ['N01','брендовый','Поиск_A','1','ok','1','1','2','0','0'],
            ['N02','брендовый','Поиск_A','1','ok','1','0','1','1','0'],
            ['I01','информационный','Поиск_A','1','ok','0','0','1','0','1'],
            ['N01','брендовый','Поиск_B','1','ok','1','1','2','0','0'],
            ['N02','брендовый','Поиск_B','1','ok','0','0','1','0','1'],
            ['I01','информационный','Поиск_B','1','unavailable','','','','','']]]
    def read(self,rows,headers=REQUIRED):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent) as d:
            assert Path(d).resolve().parent == Path(__file__).resolve().parent
            p=Path(d)/'fixture.csv'
            with p.open('w',encoding='utf-8',newline='') as f:
                w=csv.DictWriter(f,fieldnames=headers,extrasaction='ignore');w.writeheader();w.writerows(rows)
            return read_rows(p)
    def test_example_two_totals(self):
        r=calculate(self.read(self.fixture()))
        totals=[x for x in r if x['segment']=='ИТОГО']
        self.assertEqual(len(totals),2)
        self.assertEqual(totals[0]['mention_rate_pct'],66.7)
        self.assertEqual(totals[0]['claims'],6)
    def test_missing_query_id(self):
        with self.assertRaisesRegex(ValueError,'query_id'):self.read(self.fixture(),REQUIRED[1:])
    def test_duplicate(self):
        f=self.fixture()
        with self.assertRaisesRegex(ValueError,'Дубликат'):self.read(f+[f[0]])
    def test_unavailable_denominator(self):
        r=next(x for x in calculate(self.read(self.fixture())) if x['system']=='Поиск_B' and x['segment']=='ИТОГО')
        self.assertEqual((r['attempts'],r['successful'],r['completion_pct']),(3,2,66.7))
    def test_all_unavailable(self):
        r=calculate(self.read([self.fixture()[-1]]))
        self.assertTrue(all(x['mention_rate_pct']=='н/д' and x['verified_claims_pct']=='н/д' for x in r))
    def test_repeat_is_separate(self):
        f=self.fixture();new=dict(f[0],run='2');r=calculate(self.read(f+[new]))
        self.assertEqual(len([x for x in r if x['segment']=='ИТОГО' and x['phase']=='повтор']),1)
    def test_empty_dataset_is_not_zero_percent(self):
        with self.assertRaisesRegex(ValueError,'пуста'):self.read([])
if __name__=='__main__':unittest.main(verbosity=2)
