"""Reproduce the two-system example and check the submitted measurements."""
import csv
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from geo_audit import REQUIRED, read_rows, calculate
import test_geo_audit as example


def load(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


class ExperimentTests(unittest.TestCase):
    def test_example_cli(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'tests') as tmp:
            src = Path(tmp)/'example.csv'
            dest = Path(tmp)/'summary.csv'
            with src.open('w', encoding='utf-8', newline='') as stream:
                writer = csv.DictWriter(stream, fieldnames=REQUIRED)
                writer.writeheader()
                writer.writerows(example.AuditTests().fixture())
            subprocess.run([sys.executable, '-X', 'utf8', str(ROOT/'scripts/geo_audit.py'),
                            str(src), str(dest)], check=True, capture_output=True)
            self.assertEqual(sum(r['segment']=='ИТОГО' for r in load(dest)), 2)

    def test_queries_and_files(self):
        rows = read_rows(ROOT/'data/responses.csv')
        queries = load(ROOT/'data/queries.csv')
        self.assertEqual(len(queries), 20)
        expected = {(q['query_id'], system, run) for system in ('ChatGPT','Алиса AI')
                    for q in queries for run in ('1','2')
                    if run=='1' or q['query_id'].endswith('01')}
        self.assertEqual(expected, {(r['query_id'],r['system'],r['run']) for r in rows})
        self.assertEqual(len({r['answer_file'] for r in rows}), 50)
        for row in rows:
            self.assertTrue((ROOT/row['answer_file']).read_text(encoding='utf8').strip())

    def test_claims_and_citations(self):
        claims = load(ROOT/'data/claims.csv')
        facts = {r['fact_id']:r['source_url'] for r in load(ROOT/'data/facts.csv')}
        rows = read_rows(ROOT/'data/responses.csv')
        self.assertEqual(len({r['code'] for r in rows}), len(rows))
        for c in claims:
            self.assertEqual(c['comparison_url'], facts[c['reference']])
            self.assertIn(c['code'], {r['code'] for r in rows if r['status']=='ok'})
        for row in rows:
            subset = [c for c in claims if c['code']==row['code']]
            for category in ('true','false','unknown'):
                self.assertEqual(sum(c['verdict']==category for c in subset),
                                 int(row['claims_'+category] or 0))
            if row['brand_cited']=='1':
                self.assertIn(row['owned_url'], row['source_urls'].split(' | '))
                host = urlsplit(row['owned_url']).hostname
                self.assertIn('.'.join(host.split('.')[-2:]), ['kontur.ru', 'diadoc.ru'])
                self.assertIn(row['support'], {c['reference'] for c in subset if c['verdict']=='true'})
            else:
                self.assertFalse(row['owned_url'])

    def test_recheck(self):
        primary = {r['code']: r for r in read_rows(ROOT/'data/responses.csv') if r['status']=='ok'}
        reviewed = load(ROOT/'data/recheck.csv')
        self.assertEqual(len(reviewed), len({r['code'] for r in reviewed}))
        self.assertGreaterEqual(10 * len(reviewed), len(primary))
        for row in reviewed:
            original = primary[row['code']]
            for name in (*REQUIRED[5:], 'owned_url', 'answer_file'):
                self.assertEqual(row[name], original[name], (row['code'],name))
            self.assertTrue(row['reason'] and row['resolution'] and row['checked_at'])
            if row['brand_cited']=='1':
                self.assertIn(row['owned_url'], original['source_urls'].split(' | '))

    def test_summary(self):
        calculated = calculate(read_rows(ROOT/'data/responses.csv'))
        self.assertEqual([{k:str(v) for k,v in row.items()} for row in calculated],
                         load(ROOT/'results/summary.csv'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
