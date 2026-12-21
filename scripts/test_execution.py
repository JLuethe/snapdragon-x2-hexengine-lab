"""Check paired evidence consistency without model artifacts."""
import json
import math
from pathlib import Path
import unittest

def load(name):
    return json.loads((Path(__file__).resolve().parents[1]/'results'/(name+'.json')).read_text())

class Execution(unittest.TestCase):
    def test_branchpoints(self):
        baseline={r['case']:r for r in load('ranked')['novel']['0.2']['samples']}
        rows=load('branchpoint')
        self.assertEqual({r['case'] for r in rows},set(baseline))
        for r in rows:
            self.assertEqual(r['position'],baseline[r['case']]['prefix'])
            d=r['device']
            self.assertNotEqual(d['cpu'],d['other'])
            self.assertEqual(len({x[0] for x in d['top100']}),100)
            self.assertAlmostEqual(sum(abs(p-q) for _,p,q in d['top100']),d['top100_l1'])
            self.assertLessEqual(d['top100_l1'],2*d['tv']+1e-8)
            self.assertGreaterEqual(d['kl']+1e-8,2*d['tv']**2)
    def test_cases(self):
        rows=load('answers')
        self.assertEqual(len(set(r['question'] for r in rows)),100)
        self.assertEqual([r['index'] for r in rows],list(range(100)))
        for r in rows:
            if r['response']==r['cpu_response']:
                self.assertEqual(r['correct'],r['cpu_correct'])
    def test_stream(self):
        for run in load('stream'):
            self.assertLess(run['peak_c'],72)
            self.assertEqual(len(run['samples']),4)
            for r in run['samples']:
                self.assertTrue(math.isfinite(r['tok_s']))
                self.assertAlmostEqual(r['tok_s'],64000/r['decode_ms'],places=4)
                self.assertLessEqual(r['hmx_ms'],r['prefill_mat_ms'])

    def test_ring(self):
        for name,trial in [('ring-pairs','three'),('five-pairs','five')]:
            rows=load(name)
            self.assertEqual(len(rows),6)
            self.assertEqual([r['label'].split('-')[1] for r in rows].count(trial),3)
            for r in rows:
                self.assertEqual([s['case'] for s in r['samples']],['math','json','arabic','chinese'])
                for s in r['samples']:
                    self.assertEqual(s['generated_tokens'],64)
                    self.assertLessEqual(s['decode_dma_ms'],s['decode_mat_ms'])

    def test_selective(self):
        trials=load('selective')
        self.assertEqual(len(trials),10)
        for row in trials:
            self.assertLessEqual(row['flips'],row['contested'])
            self.assertLessEqual(row['contested'],row['scores'])
            if row['flips']==0:
                self.assertTrue(row['same'])
