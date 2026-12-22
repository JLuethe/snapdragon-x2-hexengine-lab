import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from supervised_report import counters


class SessionTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.sample = dict(available_kib=8000000, psi=dict.fromkeys(
            ['service', 'host'], 'some avg10=0.00'))
        self.write('exit', '0')
        self.write('memory-events', 'high 0\nmax 0\noom 0\noom_kill 0')
        self.write('pressure.jsonl', json.dumps(self.sample))
        self.write('memory-peak', '1024')
        self.write('log', 'Preflight 102 sensors, 40 C\nSampled peak 50 C')

    def write(self, name, text):
        (self.root / name).write_text(text)

    def test_valid(self):
        self.assertEqual(counters(self.root), (40, 50, 1024, 8000000, 0))

    def test_missing_host(self):
        del self.sample['psi']['host']
        self.write('pressure.jsonl', json.dumps(self.sample))
        with self.assertRaises(ValueError):
            counters(self.root)

    def test_high(self):
        self.write('memory-events', 'high 1\nmax 0\noom 0\noom_kill 0')
        with self.assertRaises(ValueError):
            counters(self.root)

    def test_hot(self):
        self.write('log', 'Preflight 102 sensors, 40 C\nSampled peak 75 C')
        with self.assertRaises(ValueError):
            counters(self.root)
