import unittest
from vtcm_lifetime import verify, GRANT


class TestLife(unittest.TestCase):
    def test_disjoint(self):
        verify([('bias',0,256,0,0),('a',0,4096,1,6),('x',4096,8192,0,6)])

    def test_conflict(self):
        with self.assertRaises(ValueError):
            verify([('bias',0,256,0,1),('a',0,4096,1,6)])

    def test_bounds(self):
        with self.assertRaises(ValueError):
            verify([('ring',GRANT-128,GRANT+1,0,6)])
