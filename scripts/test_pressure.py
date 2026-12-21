import tempfile
import unittest
from pathlib import Path

import guard


class MemoryCheck(unittest.TestCase):
    def test_limits(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for sub in ('self', 'pressure', 'groups/app/service'):
                (root/sub).mkdir(parents=True)
            (root/'self/cgroup').write_text('0::/app/service\n')
            (root/'meminfo').write_text('MemAvailable: 7340032 kB\n')
            paths = [root/f for f in ('pressure/memory', 'groups/app/memory.pressure',
                                      'groups/app/service/memory.pressure')]
            for p in paths:
                p.write_text('some avg10=0.00')
            def check():
                guard.memory_check(root, root/'groups')
            check()
            for p in paths:
                for bad in ('some avg10=10.00', 'some avg10=nan', ''):
                    p.write_text(bad)
                    with self.assertRaises(RuntimeError):
                        check()
                p.write_text('some avg10=0.00')
            (root/'meminfo').write_text('MemAvailable: 6000000 kB')
            with self.assertRaisesRegex(RuntimeError, 'RAM'):
                check()

    def test_stop_sample(self):
        from collections import deque
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for sub in ('self','pressure','groups/app/service'):
                (root/sub).mkdir(parents=True)
            (root/'self/cgroup').write_text('0::/app/service\n')
            (root/'meminfo').write_text('MemAvailable: 7340032 kB\n')
            raw = 'some avg10=0.01 total=100\nfull avg10=0.00 total=20\n'
            for sub in ('pressure/memory','groups/app/service/memory.pressure'):
                (root/sub).write_text(raw)
            parent = root/'groups/app/memory.pressure'
            parent.write_text(raw)
            history = deque(maxlen=61)
            for _ in range(63):
                guard.memory_check(root,root/'groups',history)
            parent.write_text('some avg10=12.40 total=6000\nfull avg10=9.00 total=4000')
            with self.assertRaisesRegex(RuntimeError,'pressure stop'):
                guard.memory_check(root,root/'groups',history)
            self.assertEqual(len(history),61)
            self.assertEqual(history[-1]['available_kib'],7340032)
            self.assertEqual(history[-1]['psi']['service'],raw.strip())
            self.assertIn('12.40',history[-1]['psi']['parent_1'])
            self.assertNotIn('12.40',history[-2]['psi']['parent_1'])

    def test_cleanup_before_write(self):
        import json
        from types import SimpleNamespace
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dest = root/'pressure.jsonl'
            args = SimpleNamespace(metadata_only=False, output=root, seconds=10,
                                   command=['sleep','10'], growth_gib=0,
                                   monitor_memory=True, memory_history=True)
            def sample(history):
                history.append({'tick':len(history)})
                if len(history)==2:
                    raise RuntimeError('fixture pressure stop')
            real_kill = guard.os.killpg
            def kill(group, sig):
                real_kill(group,sig)
                self.assertFalse(dest.exists())
            with patch.object(guard.Path,'home',return_value=root), \
                    patch.object(guard,'sensors',return_value=[]), \
                    patch.object(guard,'check',return_value=(40,40*guard.GIB)), \
                    patch.object(guard,'memory_check',side_effect=sample), \
                    patch.object(guard.os,'killpg',side_effect=kill) as stop:
                with self.assertRaisesRegex(RuntimeError,'fixture pressure stop'):
                    guard.run(args)
                self.assertEqual(stop.call_count,1)
            self.assertEqual([json.loads(x)['tick'] for x in dest.read_text().splitlines()],[0,1])
