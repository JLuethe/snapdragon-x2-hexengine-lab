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
