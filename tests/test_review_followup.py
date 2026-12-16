"""Regression cases from the external RC2 review. All records are local synthetic fixtures."""
from copy import deepcopy
from pathlib import Path
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from unittest.mock import patch

from jah import ROOT, assurance, isolation, release
from jah.cli import main
from jah.contracts import canonical, digest, load, publish, sha
from jah.freeze import freeze, thaw
from jah.qc import batch
from jah.runner import execute, git, sandbox
from jah.trust import envelope
from support import Lab


def call(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        status = main(list(map(str, args)))
    return status, json.loads(out.getvalue())


class Sharing(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)
        self.task = load(ROOT/"examples/task.json")

    def test_refused_requests_never_written(self):
        for i, delta in enumerate([
            {"allowed_paths": ["credentials/placeholder.txt"]},
            {"allowed_paths": [".ssh/config"]}, {"allowed_paths": ["jobs/.env.local"]},
            {"environment": "hardware"}, {"data_class": "real"}, {"type": "unknown"},
        ]):
            t = self.d/str(i)
            publish(t, self.task | delta)
            check, _ = call("check", "--task", t)
            local, _ = call("assurance", "l1", "--task", t)
            self.assertIn(check, (3, 5))
            self.assertEqual(check, local)
            out = self.d/"request"
            code, result = call("assurance", "prepare", "--author", "fixture",
                                "--task", t, "--out", out)
            self.assertEqual(code, 3)
            self.assertFalse(out.exists())
            self.assertNotIn("placeholder", str(result))
        del self.task["data_class"]
        with self.assertRaises(PermissionError):
            assurance.prepare(dict(kind="preflight", task=self.task, candidate=None), "fixture", out)
        self.assertFalse(out.exists())

    def test_incoming_denied_task(self):
        path = self.d/"req"
        assurance.prepare(assurance.subject(task=ROOT/"examples/task.json"), "fixture", path)
        body = load(path)
        body["subject"]["task"]["environment"] = "hardware"
        path.write_bytes(canonical(body) + b"\n")
        peer = {"workspace": "1"*64, "network": "2"*64}
        with patch("jah.assurance.environment", return_value=peer), self.assertRaises(PermissionError):
            assurance.replay(path, sha(path.read_bytes()), "peer", self.d/"obs")
        self.assertFalse((self.d/"obs").exists())

    def test_review_metadata(self):
        path, out = self.d/"request", self.d/"obs"
        receipt = assurance.prepare(assurance.subject(suite=True), "fixture", path, expected_reviewer="peer")
        pin = receipt["request_pin"]
        peer = {"workspace": "1"*64, "network": "2"*64}
        with patch("jah.assurance.environment", return_value=peer):
            with self.assertRaises(PermissionError):
                assurance.replay(path, pin, "another", out)
            assurance.replay(path, pin, "peer", out)
        body = load(out)
        self.assertFalse(body["identity_attested"] or body["environment_attested"])
        self.assertEqual(body["runtime"]["lock_sha256"], sha((ROOT/"requirements.lock").read_bytes()))
        for delta in [{"reviewer":"another"}, {"environment_attested": True},
                      {"source_commit":"f"*40},
                      {"started":"2098-01-01T00:00:00Z", "ended":"2098-01-01T00:01:00Z"},
                      {"runtime":body["runtime"] | {"lock_sha256":"0"*64}}]:
            out.write_bytes(canonical(body | delta) + b"\n")
            with self.assertRaises((ValueError, PermissionError)):
                assurance.compare(path, pin, out, sha(out.read_bytes()))
        with patch("jah.assurance.now", return_value=load(path)["expires"]), self.assertRaises(ValueError):
            assurance.replay(path, pin, "peer", self.d/"again")

    def test_legacy_return_is_diagnosed_before_replay(self):
        path, out = self.d/"request", self.d/"obs"
        pin = assurance.prepare(assurance.subject(suite=True), "fixture", path)["request_pin"]
        publish(out, {"kind":"jah-l2-observation-v1", "version":"1.0.0rc2", "level":"L2"})
        with patch("jah.assurance._run", side_effect=AssertionError):
            code, result = call("assurance", "compare", "--request", path, "--pin", pin,
                                "--result", out, "--result-pin", sha(out.read_bytes()))
        self.assertEqual(code, 2)
        self.assertIn("version mismatch", result["reason"])

    def test_caps_and_mounts(self):
        with patch("os.geteuid",return_value=1000), patch("socket.if_nameindex",return_value=[(1,"lo")]):
            for key in ("CapEff", "CapPrm", "CapBnd"):
                caps = "\n".join(f"{k}: {int(k==key)}" for k in ("CapEff","CapPrm","CapBnd"))
                with patch.object(Path, "read_text", return_value=caps), self.assertRaisesRegex(PermissionError, "capabilities"):
                    isolation.check_offline()
            with patch.object(Path, "read_text", side_effect=[
                    "CapEff: 0\nCapPrm: 0\nCapBnd: 0", "1 2 1:2 / /home/account rw - tmpfs"]), \
                    self.assertRaisesRegex(PermissionError, "restricted mount"):
                isolation.check_offline()

    def test_sample_binding(self):
        for name in ("task.json", "qc.json", "qc-invalid.json", "qc-batch.json", "qc-views.jsonl"):
            (self.d/"examples").mkdir(exist_ok=True)
            shutil.copyfile(ROOT/"examples"/name, self.d/"examples"/name)
        shutil.copyfile(ROOT/"requirements.lock", self.d/"requirements.lock")
        with patch.object(release, "ROOT", self.d):
            before = release.release_hash()
            (self.d/"examples/task.json").write_text("{}")
            self.assertNotEqual(release.release_hash(), before)
        spec = assurance.subject(suite=True)
        with patch.object(assurance, "_samples", wraps=assurance._samples) as read:
            assurance.local(spec)
            read.assert_called_once()

    def test_qc_access_and_extensions(self):
        data = load(ROOT/"examples/qc.json")
        data["episodes"][0]["streams"]["rgb"]["authorized"] = False
        with self.assertRaisesRegex(ValueError, "channel rights"):
            batch(data)
        data = load(ROOT/"examples/qc.json")
        data["episodes"][0]["extra"] = "fixture"
        self.assertEqual(batch(data)["status"], "metadata-pass")
        with self.assertRaisesRegex(ValueError, "unexpected record fields"):
            assurance.prepare(dict(kind="metadata", data=data, standard_pin=None), "fixture", self.d/"req")


class HistoryAndScope(Lab):
    def test_history(self):
        rev2, rev3 = self.dir/"f2", self.dir/"f3"
        freeze(self.task | {"revision":2}, rev2, self.dir/"f")
        freeze(self.task | {"revision":3}, rev3, rev2)
        self.assertEqual(thaw(load(rev3))["task"]["revision"], 3)
        for mutation in ("absent", "forged", "signature", "unexpected", "wrong-parent", "no-link"):
            body = deepcopy(load(self.dir/"f" if mutation=="unexpected" else rev3)["body"])
            if mutation=="absent":
                del body["freeze"]["previous"]
            elif mutation=="forged":
                body["freeze"]["previous"] = "a"*64
            elif mutation=="signature":
                body["parent"]["signature"] = "0"*128
            elif mutation=="wrong-parent":
                body["parent"] = self.record
                body["freeze"]["previous"] = digest(self.record["body"])
            elif mutation=="no-link":
                del body["parent"]
            else:
                body["freeze"]["previous"] = "b"*64
            body["approval"]["id"] = digest(body["freeze"])
            with self.assertRaises((ValueError,PermissionError), msg=mutation):
                thaw(envelope(body,"owner"))

    def test_ancestry_and_missing(self):
        path = self.dir/"task.json"
        publish(path, self.task | {"base_commit":self.head})
        for revision, code in [(self.task["base_commit"],3), ("f"*40,2)]:
            status, info = call("check","--task",path,"--repo",self.repo,"--candidate",revision)
            self.assertEqual(status,code)
            self.assertNotEqual(info["reason"],"CalledProcessError")

    def test_changed_file_must_be_exported(self):
        name = "src/jcheng_learning/validate/engine.py"
        file = self.repo/name
        file.parent.mkdir(parents=True)
        file.write_text("# offline fixture")
        git(self.repo, "add", name)
        git(self.repo, "-c","user.name=fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")
        head = git(self.repo,"rev-parse","HEAD").decode().strip()
        task = self.task | dict(base_commit=self.head, allowed_paths=[name])
        with patch("jah.runner.sandbox", side_effect=AssertionError), self.assertRaises(PermissionError):
            execute(self.repo,task,head)

    def test_network_check_cannot_be_omitted(self):
        check = load(ROOT/"checks/registry.yaml")["manifest.accept-valid"]
        with patch("jah.runner._NET_CHECK", "raise SystemExit(0)"), self.assertRaisesRegex(PermissionError, "network"):
            sandbox(self.repo, ROOT/"checks/offline/check.py", check)
