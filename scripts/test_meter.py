import io
import unittest
from meter import read
from project_history import efficiency

class MeterTest(unittest.TestCase):
    def test_trapezoid(self):
        samples=read(io.StringIO("seconds,volts,amps\n0,20,1\n1,20,2\n3,20,1\n"),3)
        self.assertEqual(efficiency(180,samples),2)
    def test_reject(self):
        for rows in ["0,1,1\n1,1,1","0,1,1\n2,1,1\n2,1,1","0,1,1\n2,1,nan","0,1,1\n2,1,-1"]:
            with self.assertRaises(ValueError):
                read(io.StringIO("seconds,volts,amps\n"+rows),2)
