from support import Lab
from jah.evidence import produce,inspect
from jah.freeze import thaw
from jah.contracts import load,canonical
from jah.trust import envelope,root
from jah.verdict import decide

class Seals(Lab):
    def test_tamper(self):
        result=produce(self.repo,self.record,self.head,self.bundle)
        self.assertEqual(result["checks"],"accepted")
        self.assertEqual(inspect(self.bundle),result)
        for file in ("logs/0.json","evidence/1.json","manifest.json","freeze.json"):
            path=self.bundle/file
            old=path.read_bytes()
            for corrupted in (b"{",b'{"token":"DO_NOT_SHARE"}',old+b" " if file!="manifest.json" else b"{}"):
                path.write_bytes(corrupted)
                with self.assertRaises((ValueError,PermissionError,KeyError)):
                    inspect(self.bundle)
            path.write_bytes(old)
        manifest=self.bundle/"manifest.json"
        data=load(manifest)
        for delta in [dict(candidate="0"*40),dict(files={"../escape":"f"*64}),dict(expires="2000-01-01T00:00:00Z")]:
            manifest.write_bytes(canonical(envelope(data["body"]|delta,"verifier")))
            with self.assertRaises(ValueError):
                inspect(self.bundle)
        manifest.write_bytes(canonical(data|dict(signature="0"*128)))
        with self.assertRaises(PermissionError):
            inspect(self.bundle)
        manifest.unlink()
        with self.assertRaises(FileNotFoundError):
            inspect(self.bundle)

    def test_freeze_and_revoke(self):
        thaw(self.record)
        self.record["body"]["task"]["objective"]="drift"
        with self.assertRaises(PermissionError):
            thaw(self.record)
        data=load(self.dir/"f")
        path=root()/"authority.json"
        path.write_bytes(canonical(load(path)|dict(revoked=[data["body"]["approval"]["id"]])))
        with self.assertRaises(PermissionError):
            thaw(data)

    def test_no_overwrite(self):
        produce(self.repo,self.record,self.head,self.bundle)
        with self.assertRaises(FileExistsError):
            produce(self.repo,self.record,self.head,self.bundle)
        with self.assertRaises(ValueError):
            decide(self.repo,self.record,self.task["base_commit"],self.bundle,None,None)
        self.assertEqual(inspect(self.bundle)["candidate"],self.head)
