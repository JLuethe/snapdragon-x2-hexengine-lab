"""Patch checks on source archives nested in a checkout must read the files."""
from pathlib import Path
import subprocess
import tempfile
import unittest


class Compatibility(unittest.TestCase):
    def test_nested_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            subprocess.run(['git', 'init', '-q', tmp], check=True)
            tree = root / 'archive'
            tree.mkdir()
            for subdir, names in [
                ('patches', ['address-space', 'argsort', 'moe', 'uniform',
                             'listener-stop', 'prefill-detail']),
                ('candidates', ['portable-mv', 'portable-q8']),
            ]:
                (root / subdir).mkdir()
                for name in names:
                    (root / subdir / (name + '.patch')).write_text(
                        '--- a/source\n+++ b/source\n@@ -1 +1 @@\n-before\n+after\n')
            scripts = root / 'scripts'
            scripts.mkdir()
            script = scripts / 'compat.sh'
            script.write_bytes(Path(__file__).with_name('compat.sh').read_bytes())
            for value, label, code in [('before', 'applies', 0),
                                       ('after', 'already present', 0),
                                       ('drift', 'review needed', 1)]:
                (tree / 'source').write_text(value + '\n')
                result = subprocess.run(['bash', script, root, tree, tree, tree],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stdout.count(label), 8, result.stdout)
