import unittest
from types import SimpleNamespace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from allocator_report import control
from repack_plan import tensors
from resident_repack import plan
from resident_report import sequence


class Resident(unittest.TestCase):
    def setUp(self):
        t = {}
        end = 0
        for layer, key, k, m, q in tensors():
            name = ('output' if layer < 0 else f'blk.{layer}.{key}') + '.weight'
            t[name] = ((k,m), {4:12,6:14}[q], end)
            end += k*m//256*(144 if q==4 else 210)
        self.model = SimpleNamespace(t=t,base=0,mm=SimpleNamespace(size=end))

    def test_limits(self):
        for scale,n in [('8',583816704),('4',1167633408),('3of8',1751450112)]:
            rows = plan(self.model,scale)
            self.assertEqual(len(rows),253)
            self.assertEqual(sum(row[-1] for row in rows),n)
        with self.assertRaises(ValueError):
            plan(self.model,'2')

    def test_wrong_type(self):
        dims,_,off = self.model.t['output.weight']
        self.model.t['output.weight'] = dims,12,off
        with self.assertRaises(ValueError):
            plan(self.model,'8')

    def test_truncated_model(self):
        self.model.mm.size -= 1
        with self.assertRaises(ValueError):
            plan(self.model,'3of8')

    def test_hybrid_report(self):
        with TemporaryDirectory() as tmp, patch('allocator_report.summarize') as summary:
            root = Path(tmp)
            folder = root/'resident-3of8-hybrid'
            folder.mkdir()
            command = folder/'command'
            modes = ('default','hybrid','arena')
            row = (list(range(18)), [], ['same'])
            summary.return_value = row
            command.write_text('probe.so 3of8 default')
            with self.assertRaisesRegex(ValueError, 'missing hybrid'):
                list(control(root, modes))
            command.write_text('probe.so 3of8 hybrid ')
            self.assertEqual([r[0] for r in control(root, modes)][1:], list(modes))
            summary.side_effect = [row, (row[0], [], ['different'])]
            with self.assertRaisesRegex(ValueError, 'different packed'):
                list(control(root, modes))

    def test_checkpoint_order(self):
        steps = sequence(True)
        self.assertEqual(len(steps),78)
        self.assertEqual(steps[-4:],[('source',35),('pack',35),('verify',35),('release',36)])
        self.assertEqual(steps[:-2]+steps[-1:],sequence(False))
