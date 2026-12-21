import csv
import tempfile
import unittest
from pathlib import Path
from leaderboard import ROOT, collect, render


class League(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.league=ROOT.parent/'snapdragon-x2-opencl-lab/results/x2/league.csv'

    def test_dashboard(self):
        data=list(collect(self.league))
        self.assertEqual(len(data),52)
        self.assertEqual(len({(r['model'],r['protocol'],r['metric']) for r in data}),11)
        self.assertEqual(render(data),(ROOT/'results/league.html').read_text())

    def test_reject(self):
        with self.league.open() as handle:
            rows=list(csv.DictReader(handle))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'invalid.csv'
            for field,value in [('sha256','0'*64),('run1','nan'),('n_batch','512')]:
                with path.open('w') as f:
                    writer=csv.DictWriter(f,fieldnames=rows[0])
                    writer.writeheader()
                    writer.writerows([dict(rows[0],**{field:value}),*rows[1:]])
                with self.assertRaises(ValueError):
                    list(collect(path))
