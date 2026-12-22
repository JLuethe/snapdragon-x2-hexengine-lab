from pathlib import Path
import unittest

from repack_plan import budget, tensors, verify
from precision_budget import screen


class Replay(unittest.TestCase):
    def test_totals(self):
        rows=list(budget())
        self.assertEqual(len(rows),37)
        self.assertEqual(rows[-1],(35,4670533632,9341067264,4698845184,145954176))
        for _,packed,retained,incr,scaled in rows:
            self.assertEqual(packed,scaled*32)
            self.assertLessEqual(incr,retained)
            self.assertGreater(incr,packed)
            self.assertLess(2*scaled,512<<20)

    def test_scaled(self):
        from scaled_replay import shape_plan
        for divisor in (4,8,32):
            rows=list(shape_plan(divisor))
            self.assertEqual(len(rows),253)
            size=sum(k*m//256*(144 if q==4 else 210) for _,_,k,m,q in rows)
            self.assertEqual(size*divisor,4670533632)
            self.assertLess(2*size,(2**34)//divisor)
        with self.assertRaises(ValueError):
            list(shape_plan(2))

    def test_trace(self):
        log=['4454.17 MiB']
        for i,name,k,m,bits in tensors():
            t=f'blk.{i}.{name}' if i>=0 else name
            log.append(f'repack tensor {t}.weight with q{bits}_K_8x8')
        verify('\n'.join(log))
        verify('\n'.join(log[:-1]))
        for broken in [log[:-2],log[:2]+log[3:],log[:1]+log[2:3]+log[1:2]+log[3:]]:
            with self.assertRaises(ValueError):
                verify('\n'.join(broken))

    def test_selection(self):
        rows=list(screen(Path('results/query-layers.csv')))
        self.assertEqual(len(rows),36)
        for mode,cap,chosen,i,base,sim,delta in rows:
            self.assertLessEqual(len(chosen.split()),cap)
            if not cap:
                self.assertEqual(sim,base)
            if cap==4 and mode=='weight':
                self.assertEqual(chosen,'4 21 1 26')
                self.assertGreater(delta,24)
