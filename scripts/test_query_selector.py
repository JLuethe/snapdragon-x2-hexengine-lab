import unittest
from query_selector import plan, evaluate


class Selector(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(block=str(i), input='0', hvx=str(i), hmx='1') for i in range(28)]

    def test_budget(self):
        self.assertEqual(plan(self.rows, 2), [27,26])
        self.assertEqual(len(plan(self.rows, 28)), 26)
        self.assertEqual(plan(self.rows, 0), [])

    def test_split(self):
        held = [dict(r, input='1', hvx='0') for r in self.rows]
        self.assertEqual(list(evaluate(self.rows+held))[1][2], 4/28)
        with self.assertRaises(ValueError):
            plan(held, 1)

    def test_reject(self):
        for bad in (self.rows[:-1], self.rows+self.rows[:1], [dict(self.rows[0], hvx='nan')]+self.rows[1:]):
            with self.assertRaises(ValueError):
                plan(bad, 1)
