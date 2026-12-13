import unittest
from jah.policy import authorize, RULES

class Authority(unittest.TestCase):
    def test_policy(self):
        self.assertEqual(len(RULES),7)
        grant=dict(id="g",issuer="host",scope="task@1",actions=["workspace.write"],deny=[],start=1,end=3)
        args=dict(requested=["workspace.write"],profile="offline",binding="task@1",grant=grant,principal="host",now=1,revoked=set(),active=True)
        self.assertEqual(authorize(**args),args["requested"])
        for diff in [dict(grant=None),dict(now=3),dict(now=0),dict(active=False),dict(revoked={"g"}),dict(binding="x"),dict(principal="other"),dict(profile="read-only"),dict(restrictions=["remote.write"]),dict(grant=grant|dict(deny=grant["actions"]))]+[dict(requested=[k]) for k in ["hardware.connect","remote.write","standard.modify","unknown"]]:
            with self.subTest(diff=diff),self.assertRaises(PermissionError):
                authorize(**(args|diff))
