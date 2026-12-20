import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

from checkpoint import identify, save, resume
import guard


class GuardTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'result.json'

    def test_stops(self):
        sensor = Mock()
        for value,online,expected in [('80000','1','thermal'),('0','1','invalid'),('46000','0','power')]:
            sensor.read_text.return_value = value
            with patch.object(Path,'read_text',return_value=online), patch.object(guard.shutil,'disk_usage',return_value=Mock(free=99*guard.GIB)):
                with self.assertRaisesRegex(RuntimeError,expected):
                    guard.check([sensor],self.root)

    def test_space(self):
        sparse = self.root/'large'
        with sparse.open('wb') as f:
            f.truncate(2*guard.GIB)
        with patch.object(guard.shutil,'disk_usage',return_value=Mock(free=22*guard.GIB)):
            with self.assertRaisesRegex(RuntimeError,'space'):
                guard.check([Mock(read_text=lambda:'40000')],self.root,sparse.stat().st_size)

    def test_atomic(self):
        save(self.path,'k',[1])
        with patch.object(os,'replace',side_effect=InterruptedError):
            with self.assertRaises(InterruptedError):
                save(self.path,'k',[2])
        self.assertEqual(resume(self.path,'k'),[1])

    def test_resume(self):
        ran = []
        for _ in range(3):
            for i in range(4):
                path = self.root/str(i)
                if resume(path,str(i)) is None:
                    ran.append(i)
                    save(path,str(i),i)
        self.assertEqual(ran,list(range(4)))

    def test_identity(self):
        binary = self.root/'exe'
        binary.write_bytes(b'1')
        save(self.path,identify('a',binary,[1],{}),42)
        for model,cores,content in [('b',[1],b'1'),('a',[2],b'1'),('a',[1],b'2')]:
            binary.write_bytes(content)
            with self.assertRaisesRegex(ValueError,'identity'):
                resume(self.path,identify(model,binary,cores,{}))

    def test_group(self):
        other = subprocess.Popen(['sleep','10'])
        self.addCleanup(other.wait)
        self.addCleanup(other.kill)
        args = Mock(output=self.root,growth_gib=0,seconds=0.5,
                    command=['sh','-c','sleep 10 & echo $! > "$1"; wait','test',str(self.path)])
        with patch.object(guard,'sensors'), patch.object(guard,'check',return_value=(40,99*guard.GIB)):
            with self.assertRaisesRegex(RuntimeError,'timeout'):
                guard.guarded(args)
            args.command = [sys.executable,'-c','raise SystemExit(17)']
            self.assertEqual(guard.guarded(args),17)
        stat = Path('/proc')/self.path.read_text().strip()/'stat'
        self.assertTrue(not stat.exists() or stat.read_text().split()[2]=='Z')
        self.assertIsNone(other.poll())


if __name__ == '__main__':
    unittest.main()
