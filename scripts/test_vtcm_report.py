import unittest
from vtcm_report import parse


class TraceTest(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i in range(12):
            n = 2 if i % 2 else 4
            self.rows.append([i//4, i//2 % 2, i % 2, (2**32-4+i) % 2**32,
                              8 << 20, 4096, 8192, n, 4096 + n*8192 - 64,
                              7, 2**n-1, 7-n])

    def text(self):
        return "\n".join("vtcm "+" ".join(map(str, row)) for row in self.rows)

    def test_triple(self):
        for row in self.rows[1::2]:
            row[7:12]=[3,4096+3*8192-64,7,7,4]
        with self.assertRaises(ValueError):
            parse(self.text())
        self.assertEqual(parse(self.text(),pf_slots=3)[1][8],28672)

    def test_wrap(self):
        self.assertEqual(parse(self.text())[-1][3], 7)

    def test_gap(self):
        self.rows.pop()
        with self.assertRaises(ValueError):
            parse(self.text())

    def test_corrupt(self):
        for column, bad in enumerate([2, 1, 1, 7, 0, 0, 1, 0, 50000, 0, 7, 2]):
            with self.subTest(column=column):
                old = self.rows[0][column]
                self.rows[0][column] = bad
                with self.assertRaises(ValueError):
                    parse(self.text())
                self.rows[0][column] = old

    def extend(self):
        for row in self.rows:
            row.extend([100, 8128, 0, 0] if row[2] else [100, 500, 90, 8128])

    def test_overlap(self):
        self.extend()
        self.rows[4][-4:-2] = [300, 200]
        rows = parse(self.text())
        self.assertEqual(rows[0][-2:], (8818, None))
        self.assertEqual(rows[4][-2:], (8718, 8518))
        self.assertEqual(rows[8][-2:], (8818, 8518))
        self.assertEqual(rows[5][-2:], (8228, 8228))

    def test_partial_ring(self):
        self.extend()
        for row in self.rows:
            row[8:] = [4096+200, 1, 1, 0, 200, 0, 0, 0]
        self.assertEqual(parse(self.text())[-1][-2:], (200, 200))

    def test_bad_extent(self):
        for index, col, value in [(0,-4,0),(0,-3,8193),(1,-1,1),(0,-1,8100),(8,-4,99)]:
            with self.subTest(index=index,col=col):
                self.setUp()
                self.extend()
                self.rows[index][col] = value
                with self.assertRaises(ValueError):
                    parse(self.text())
        self.rows[0] = self.rows[0][:-4]
        with self.assertRaisesRegex(ValueError, "mixed"):
            parse(self.text())

    def test_repeat(self):
        self.rows[8][8] -= 1
        with self.assertRaisesRegex(ValueError, "return"):
            parse(self.text())


if __name__ == "__main__":
    unittest.main()
