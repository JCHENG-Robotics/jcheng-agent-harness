from support import Lab
from jah.evidence import produce
from jah.verdict import review,decide
from jah.trust import envelope
from jah.contracts import load,canonical
class Independence(Lab):
    def test_self_review(self):
        replay=self.dir/"replay"
        file=self.dir/"review"
        produce(self.repo,self.record,self.head,self.bundle)
        produce(self.repo,self.record,self.head,replay,"reviewer")
        review(self.bundle,replay,out=file)
        with self.assertRaises(PermissionError):
            decide(self.repo,self.record,self.head,self.bundle,replay,file)
        doc=load(file)["body"]
        for delta in [dict(candidate_commit="a"*40),dict(results=[]),dict(replay_digest="b"*64),dict(findings=[
            dict(severity="blocking",path="src/manifest.py",observation="bad",reproduction="test",impact="unsafe")])]:
            file.write_bytes(canonical(envelope(doc|delta,"reviewer")))
            with self.assertRaises((ValueError,PermissionError)):
                review(self.bundle,replay,review_file=file)
        (replay/"logs/0.json").unlink()
        with self.assertRaises(ValueError):
            review(self.bundle,replay,review_file=file)
