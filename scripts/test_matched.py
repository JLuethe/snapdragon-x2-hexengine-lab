from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from matched_report import lane, verify, np
from norm26 import rounded


class Match(unittest.TestCase):
    def test_rounding(self):
        x = np.zeros(1536, dtype='f4')
        x[:3] = (127, 0.5, -0.5)
        expected = x.copy()
        expected[1:3] = (1, -1)
        np.testing.assert_array_equal(rounded(x), expected)

    def test_report(self):
        w = np.eye(1536, dtype='f4')
        b = np.zeros(1536, dtype='f4')
        with TemporaryDirectory() as temp:
            d = Path(temp)
            (d/'exit').write_text('0')
            lines = []
            for i in range(12):
                n = 2 if i%2 else 4
                lines.append(f'vtcm {i//4} {i//2%2} {i%2} {i} 8388608 4096 8192 {n} 8192 1 1 0')
                lane(i//4).tofile(d/f'run{i//4}-pc{i//2%2}-{i%2}.bin')
            (d/'out').write_text('\n'.join(lines))
            self.assertEqual([r[2] for r in verify(d,w,b)], [0]*6)
            lane(1).tofile(d/'run2-pc1-1.bin')
            with self.assertRaisesRegex(ValueError,'response'):
                verify(d,w,b)
            lane(0).tofile(d/'run1-pc0-1.bin')
            with self.assertRaisesRegex(ValueError,'unequal'):
                verify(d,w,b)


if __name__ == '__main__':
    unittest.main()
