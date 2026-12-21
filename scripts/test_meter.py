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

    def test_sync(self):
        from project_history import verified_energy
        run=dict(calibration='synthetic',period_s=1,host_seconds=[0,1,2],duration=2,
                 samples=[[0,10],[1,20],[2,10]],battery_state=['Full']*3,tokens=60)
        self.assertEqual(1/verified_energy(run),.5)
        for change in (dict(calibration=''),dict(host_seconds=[0,1.03,2]),dict(period_s=.25),
                       dict(battery_state=['Full','Charging','Full']),dict(battery_state=['Discharging']*3),
                       dict(host_seconds=[0,2]),dict(duration=3),dict(host_seconds=[0,float('nan'),2])):
            with self.assertRaises(ValueError):
                verified_energy(run|change)
