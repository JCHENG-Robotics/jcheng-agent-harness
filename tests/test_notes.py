from support import Lab
from jah.knowledge import check,promote
from jah.contracts import now,sha
class Lesson(Lab):
    def test_knowledge(self):
        note=dict(event="read-only-root",scope="runner",owner="verification",
             evidence="f",sha256=sha((self.dir/"f").read_bytes()),verified=now(),expires="2099-01-01T00:00:00Z",
             invalid_if="sandbox-change",regression="test_process_faults")
        self.assertTrue(check(note,self.dir))
        for diff in [dict(event="token"),dict(evidence="missing"),dict(expires="2020-01-01T00:00:00Z"),dict(extra="x")]:
            with self.assertRaises(ValueError):
                check(note|diff,self.dir)
        with self.assertRaises(PermissionError):
            promote(note,self.dir,{},self.dir)
