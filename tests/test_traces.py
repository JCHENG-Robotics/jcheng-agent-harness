from test_contracts import unittest
from jah.contracts import replay,now
from jah.policy import authorize

class Traces(unittest.TestCase):
    def test_late_evidence(self):
        history=[]
        prev="draft"
        for i,state in enumerate(["frozen","running","rejected","running","submitted","verified"]):
            history.append(dict(version="1.0",time=now(),key=str(i),previous=prev,state=state,
                          candidate=("a" if i<3 or i==5 else "b")*40))
            prev=state
        with self.assertRaises(ValueError):
            replay(history)
    def test_revoked_before_accept(self):
        grant=dict(issuer="owner",scope="t",id="g",actions=["offline.check"],deny=[],start=1,end=5)
        with self.assertRaises(PermissionError):
            authorize(grant["actions"],"offline","t",grant,"owner",2,{"g"},active=True)
