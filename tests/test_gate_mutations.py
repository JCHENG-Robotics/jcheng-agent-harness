from support import Lab
from jah.evidence import produce,inspect
from jah.trust import envelope
from jah.contracts import canonical,sha,load
from jah.verdict import decide

class Mutations(Lab):
    def test_resigned_lie(self):
        produce(self.repo,self.record,self.head,self.bundle)
        doc=self.bundle/"evidence/0.json"
        row=self.bundle/"logs/0.json"
        index=self.bundle/"manifest.json"
        body=load(index)["body"]
        value=load(row)
        self.assertEqual(value["result"],"fail")
        row.write_bytes(canonical(value|dict(result="pass")))
        summary=load(doc)
        summary.update(result="pass",attachments=[dict(path="logs/0.json",sha256=sha(row.read_bytes()))])
        doc.write_bytes(canonical(summary))
        for path in (row,doc):
            body["files"][path.relative_to(self.bundle).as_posix()]=sha(path.read_bytes())
        index.write_bytes(canonical(envelope(body,"verifier")))
        with self.assertRaisesRegex(ValueError,"inconsistent observation"):
            inspect(self.bundle)
    def test_no_failed_success(self):
        bad=self.commit("def valid(rows): return False")
        self.assertEqual(produce(self.repo,self.record,bad,self.bundle)["checks"],"rejected")
        self.assertEqual(decide(self.repo,self.record,bad,self.bundle,None,None)["status"],"rejected")
    def test_write_outside(self):
        with self.assertRaises(ValueError):
            produce(self.repo,self.record,self.head,self.repo/"report")
