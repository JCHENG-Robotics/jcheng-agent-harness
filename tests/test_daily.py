"""Public workflows. The local fixtures never claim an independent review."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jah.cli import main
from jah.contracts import canonical, digest, load, sha, validate, ROOT
from jah.preflight import check
from jah.qc import batch
from jah.playbook import advance
from jah.policy import PROFILES
from jah.evidence import inspect, produce
from jah.trust import root, distinct_signers, envelope
from support import Lab

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


class Daily(unittest.TestCase):
    def call(self, code, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            actual = main(list(map(str, args)))
        self.assertEqual(actual, code, out.getvalue())
        return json.loads(out.getvalue())

    def test_human_output(self):
        for command,flag,fixture,code,needle in [
                ("qc","--input","qc-invalid.json",4,"rgb.index"),
                ("check","--task","task.json",0,"未执行候选代码")]:
            out=io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([command,flag,str(EXAMPLES/fixture),"--format","text"]),code)
            self.assertIn(needle,out.getvalue())

    def test_no_keys_no_execution(self):
        with patch.dict("os.environ", {"JAH_HOME": "/no/such/authority"}), \
                patch("jah.runner.execute", side_effect=AssertionError), tempfile.TemporaryDirectory() as d:
            dest = Path(d, "plan")
            cmd = ("check", "--task", EXAMPLES/"task.json")
            result = self.call(0, *cmd, "--out", dest)
            self.assertEqual(result, self.call(0, *cmd))
            self.assertEqual(load(dest), result)
            self.assertFalse(result["executed"])
            self.assertIn("independent-review", result["manual"])
            self.call(6, *cmd, "--out", dest)
            self.assertEqual(load(dest), result)

    def test_denied_task_does_not_offer_a_plan(self):
        task = load(EXAMPLES/"task.json")
        for delta,state in [({"environment":"hardware"},"deny"), ({"type":"unknown"},"needs_input")]:
            report = check(task | delta)
            self.assertEqual(report["decision"],state)
            self.assertNotIn("steps",report)
        with self.assertRaises(ValueError):
            check(task | {"independent_review_required":False})

    def test_batch_exit_codes(self):
        p = EXAMPLES/"qc.json"
        report = self.call(0, "qc", "--input", p, "--pin", load(p)["digest"])
        self.assertTrue(report["external_pin"])
        self.assertFalse(report["training_authorized"])
        self.assertFalse(report["media_verified"])
        invalid = self.call(4, "qc", "--input", EXAMPLES/"qc-invalid.json")
        self.assertEqual(invalid["episodes"][0]["reasons"],["rgb.index"])
        self.call(2, "qc", "--input", p, "--pin", "0"*64)
        self.call(5, "qc", "--input", EXAMPLES/"absent.json")

    def test_missing_rows_and_empty_streams(self):
        for update in [{"streams":{}}, {"period":True}, {"skew":-1}, {"streams":{"rgb":[True,12]}},
                       {"sources":{"sample-01":load(EXAMPLES/"qc.json")["episodes"][0]["sha256"],"other":"0"*64}}]:
            r = load(EXAMPLES/"qc.json")
            r["standard"].update(update)
            r["digest"] = digest(r["standard"])
            with self.assertRaises(ValueError):
                batch(r)

    def test_boolean_and_rights(self):
        for change in [dict(complete="false"),dict(complete=1),dict(complete=False)]:
            r = load(EXAMPLES/"qc.json")
            r["episodes"][0].update(change)
            self.assertEqual(batch(r)["quarantined"],1)
        for change in [dict(start=False),dict(authorized=1),dict(source="unspecified")]:
            r = load(EXAMPLES/"qc.json")
            r["episodes"][0].update(change)
            with self.assertRaises(ValueError):
                batch(r)

    def test_broken_resume(self):
        plan = load(ROOT/"playbooks/bugfix-offline.yaml")
        with tempfile.TemporaryDirectory() as d:
            args = (plan, PROFILES["offline"], Path(d), "1"*64)
            receipt = {"evidence":"1"*64,"status":"pass"}
            advance(*args,"audit",receipt)
            file = Path(d,"0000.step")
            saved = load(file)
            for change in [dict(step="freeze"),dict(receipt="missing"),dict(status="unknown")]:
                file.write_bytes(canonical(saved|change))
                with self.assertRaises(ValueError):
                    advance(*args,"freeze",receipt,manual=True)

    def test_version_syntax(self):
        fixture=load(Path(__file__).parent/"fixtures/lock.json")
        for v in ("0.1.1","1.0.0rc1","1.0.0"):
            validate("lock",fixture|dict(release=v))
        for v in ("1.0.0rc","1.0.0rc0","1.0.0rc1+foo","v1","1.0"):
            with self.assertRaises(ValueError):
                validate("lock",fixture|dict(release=v))


class Bindings(Lab):
    def test_public_key_identity(self):
        distinct_signers(root())
        owner=(root()/"owner.pub").read_bytes()
        (root()/"reviewer.pub").write_bytes(owner.replace(b"\n",b"\r\n"))
        with self.assertRaisesRegex(ValueError,"shared signer"):
            distinct_signers(root())

    def test_static_scope(self):
        with patch("jah.runner.sandbox",side_effect=AssertionError):
            result=check(self.task,self.repo,self.head)
            self.assertEqual(result["changed"],["src/manifest.py"])
            with self.assertRaises(ValueError):
                check(self.task,self.repo,"HEAD")
            with self.assertRaises(ValueError):
                check(self.task,self.repo,self.task["base_commit"])
            with self.assertRaises(ValueError):
                check(self.task|dict(inputs=[dict(id="fixture.index",sha256="1"*64)]),self.repo,self.head)

    def test_signed_boolean_exit_code(self):
        produce(self.repo,self.record,self.head,self.bundle)
        row=self.bundle/"logs/0.json"
        row.write_bytes(canonical(load(row)|dict(code=False)))
        evidence=self.bundle/"evidence/0.json"
        entry=load(evidence)
        entry["attachments"][0]["sha256"]=sha(row.read_bytes())
        evidence.write_bytes(canonical(entry))
        manifest=self.bundle/"manifest.json"
        body=load(manifest)["body"]
        for p in (row,evidence):
            body["files"][p.relative_to(self.bundle).as_posix()]=sha(p.read_bytes())
        manifest.write_bytes(canonical(envelope(body,"verifier")))
        with self.assertRaisesRegex(ValueError,"order or type"):
            inspect(self.bundle)
