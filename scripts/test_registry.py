from dataclasses import replace
import unittest
from registry import Key,Record,Unavailable,prepare,recommend


class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.cpu=Key('a'*64,'b'*64,'X2',512,64,'CPU F16 KV','1')
        self.gpu=replace(self.cpu,backend='GPU')
        self.data={self.cpu:Record(300,64,65),self.gpu:Record(100,32,65)}

    def test_transfer(self):
        pair=self.gpu,self.cpu
        for data in [{},{pair:(201,65)},{pair:(1,64)},{pair:(float('nan'),65)}]:
            self.assertEqual(recommend(self.data,list(self.data),data)[1:3],(self.cpu,self.cpu))
        self.assertEqual(recommend(self.data,list(self.data),{pair:(2,65)}),(1102,*pair,2))

    def test_refuse(self):
        for key in self.cpu.__dict__:
            other=replace(self.cpu,**{key:'unknown'})
            with self.assertRaises(ValueError):
                recommend(self.data,[other],{})
        self.data[self.gpu]=Record(1,10000,0)
        with self.assertRaises(ValueError):
            recommend(self.data,[self.gpu],{})

    def test_preflight(self):
        for failure in ('library missing','unsupported initialization'):
            def check(k):
                if k==self.gpu:
                    raise Unavailable(failure)
            self.assertEqual(prepare(self.data,self.gpu,self.cpu,check,lambda:None),self.cpu)
        for fault in ('thermal','power','telemetry','hardware'):
            calls=[]
            def stop(k):
                calls.append(k)
                raise RuntimeError(fault)
            with self.assertRaises(RuntimeError):
                prepare(self.data,self.gpu,self.cpu,stop,lambda:None)
            self.assertEqual(calls,[self.gpu])
        with self.assertRaises(ValueError):
            prepare(self.data,self.gpu,replace(self.cpu,revision='stale'),lambda k:None,lambda:None)
        events=[]
        def lost_power():
            events.append('power')
            if len(events)>1:
                raise RuntimeError('unplugged')
        def unavailable(key):
            events.append(key)
            raise Unavailable()
        with self.assertRaises(RuntimeError):
            prepare(self.data,self.gpu,self.cpu,unavailable,lost_power)
        self.assertEqual(events,['power',self.gpu,'power'])
