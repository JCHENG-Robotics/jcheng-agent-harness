import unittest
from jah.ci import evaluate
class Origin(unittest.TestCase):
    def test_binding(self):
        expected=dict(repository="test/jah",head="a"*40,workflow_digest="b"*64,app_id=4,freeze="d"*64,
                      attempt=1,protected_ref="trusted",bundle="e"*64)
        claim=expected|dict(issued="2026-01-01T00:00:00Z",expires="2026-01-02T00:00:00Z",
                 event="trusted-verification",conclusion="success",cancelled=False,independent_verdict="accepted")
        def check(c):
            return evaluate(c,expected,"2026-01-01T01:00:00Z")
        self.assertEqual(check(claim)["binding"],"matched")
        for patch in [dict(app_id=0),dict(attempt=True),dict(app_id=True),dict(head="bad"),dict(workflow_digest="changed"),dict(attempt=2),
                dict(cancelled=True),dict(bundle="old"),dict(expires=claim["issued"]),
                dict(independent_verdict="blocked"),dict(event="pull_request")]:
            with self.assertRaises(PermissionError):
                check(claim|patch)
