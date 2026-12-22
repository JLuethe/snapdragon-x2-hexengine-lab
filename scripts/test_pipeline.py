import unittest
from prefill_overlap import schedule
from natural_projection import quant,np


class TestPipeline(unittest.TestCase):
    def test_one(self):
        for mode in (True,False):
            self.assertEqual(schedule([([1],1)],2,1,2,3,mode),6)

    def test_overlap(self):
        plan=[([1,1],1)]
        self.assertEqual(schedule(plan,2,1,2,3,True),9)
        self.assertEqual(schedule(plan,2,1,2,3,False),11)
        self.assertEqual(schedule([([1],1)]*2,2,1,2,3,True),11)

    def test_groups(self):
        x=np.zeros(512,dtype='f4')
        x[:4]=[127,-127,1.5,-2.5]
        y=quant(x)
        np.testing.assert_array_equal(y[:4],[127,-127,2,-3])
        np.testing.assert_array_equal(y[4:],0)
