from domain_cases import cases
import unittest
from collections import Counter


class TestDomain(unittest.TestCase):
    def test_grid(self):
        rows=list(cases())
        self.assertEqual(len(set(q for k,q,v in rows)),100)
        self.assertEqual(Counter(Counter(k for k,q,v in rows).values()),{10:10})
        for i in range(10):
            a,b,c=i+3,i+2,3+i%4
            values=[sum([b]*a)-c,-(-(a*b+1)//b),a*b+10-sum([a]*b)-c,
                    60+2*i-(10+i),sum([a]*4)-b,
                    sum(range(a,a+2*c,2)),len(list(range(2*a+1))[1::2]),
                    a+sum(range(b)),sum([a,b,c]),divmod(a*b+1,a)[0]]
            self.assertEqual([v for k,q,v in rows[i*10:i*10+10]],values)

    def test_report(self):
        from domain_report import load
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            with self.assertRaises(ValueError):
                load(root)
            for i,(k,q,v) in enumerate(cases()):
                if i%10==0:
                    p=root/str(i//10)
                    p.mkdir()
                    (p/'verified').touch()
                    batch=[]
                batch.append(dict(index=i,kind=k,question=q,expected=str(v),response=str(v)+'.',correct=True))
                if i%10==9:
                    (p/'scored.json').write_text(json.dumps(batch))
            self.assertEqual(sum(ok for _,ok in load(root)),100)
            batch[0]['response']='wrong'
            (p/'scored.json').write_text(json.dumps(batch))
            with self.assertRaises(ValueError):
                load(root)
