import unittest
from project_history import efficiency,regression,render

class History(unittest.TestCase):
    def test_meter(self):
        self.assertEqual(efficiency(60,[(1,5),(2,15),(4,5)]),2)
        for bad in [[],[(1,1)],[(1,0),(2,0)],[(3,1),(2,1)],[(0,1),(2,float('nan'))]]:
            with self.assertRaises(ValueError): efficiency(1,bad)
    def test_direction(self):
        self.assertTrue(regression(100,94,'tok/s'))
        self.assertFalse(regression(100,105,'PPL'))
        self.assertTrue(regression(0,0.001,'NMSE'))
        self.assertTrue(regression(100,99,'correct'))
        self.assertNotIn('<script>',render({('<script>','tok/s'):[10,9]}))
