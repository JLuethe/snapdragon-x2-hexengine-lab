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

    def test_repeat(self):
        self.rows[8][8] -= 1
        with self.assertRaisesRegex(ValueError, "return"):
            parse(self.text())


if __name__ == "__main__":
    unittest.main()
