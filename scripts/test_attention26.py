import unittest
from attention26 import rotate, store, np


class TestAttention(unittest.TestCase):
    def test_rotate(self):
        x=np.arange(3*2*128).reshape(3,2,128)
        y=rotate(x,1e6)
        np.testing.assert_array_equal(y[0],x[0])
        np.testing.assert_allclose((x*x).sum(-1),(y*y).sum(-1))

    def test_store(self):
        x=np.zeros((2,2,128))
        x[1,1,:32]=np.arange(-16,16)
        x[1,1,32:64]=0.001
        y=store(x,'q8')
        np.testing.assert_array_equal(y[0],x[0])
        np.testing.assert_allclose(y[1,1,:32],x[1,1,:32],atol=.07)
        np.testing.assert_allclose(y[1,1,32:64],.001,atol=.00001)
        with self.assertRaises(ValueError):
            store(x,'bad')
