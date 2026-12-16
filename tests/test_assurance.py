"""Synthetic fixtures only. Neither this test nor its labels represent an external review."""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from jah import ROOT, assurance
from jah.cli import main
from jah.contracts import canonical, load, publish, sha
from jah.trust import open_signed

PEER = {"workspace": "a"*64, "network": "b"*64}
SAMPLES = ROOT / "examples"


class Levels(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.req = self.root/"request"
        self.res = self.root/"observation"

    def cli(self, code, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = main(["assurance", *map(str, args)])
        self.assertEqual(rc, code, out.getvalue())
        result = json.loads(out.getvalue())
        if code == 0:
            self.assertIs(result["release_authorized"], False)
        return result

    def prepare(self, *args):
        receipt = self.cli(0, "prepare", *args, "--author", "fixture-dev", "--out", self.req)
        self.pin = sha(self.req.read_bytes())
        self.assertEqual(receipt["request_pin"], self.pin)
        self.assertNotIn("observations", load(self.req))
        self.assertEqual(receipt["status"], "prepared")

    def replay(self, code=0):
        with patch("jah.assurance.environment", return_value=PEER):
            receipt = self.cli(code, "l2", "--request", self.req, "--pin", self.pin,
                               "--reviewer", "fixture-other", "--out", self.res)
        self.result_pin = sha(self.res.read_bytes())
        self.assertEqual(receipt["result_pin"], self.result_pin)

    def compare(self, code=0):
        return self.cli(code, "compare", "--request", self.req, "--pin", self.pin,
                        "--result", self.res, "--result-pin", self.result_pin)

    def test_local(self):
        with patch("jah.trust.root", side_effect=AssertionError):
            result = self.cli(0, "l1", "--suite")
            self.assertEqual(result["level"], "L1")
            self.assertEqual(len(result["observations"]["cases"]), 8)
            self.assertFalse(result["formal_verdict"])
            self.cli(0, "l1", "--input", SAMPLES/"qc.json")
            self.cli(4, "l1", "--input", SAMPLES/"qc-invalid.json")
            self.cli(2, "l1", "--input", SAMPLES/"qc.json", "--standard-pin", "0"*64)
            self.cli(2, "l1", "--suite", "--task", SAMPLES/"task.json")
            self.cli(2, "l1", "--suite", "--candidate", "0"*40)
            self.cli(2, "l1")

    def test_recompute_and_return(self):
        self.prepare("--suite")
        self.replay()
        receipt = self.compare()
        self.assertEqual(receipt["consistency"], "matched")
        self.assertEqual(receipt["identity"], "declared")
        self.assertFalse(receipt["formal_verdict"])
        with patch("jah.assurance.environment", return_value=PEER):
            with self.assertRaises(FileExistsError):
                assurance.replay(self.req, self.pin, "fixture-other", self.res)
        self.assertEqual(sha(self.res.read_bytes()), self.result_pin)

    def test_failed_replay_cannot_be_laundered(self):
        self.prepare("--input", SAMPLES/"qc-invalid.json")
        self.replay(4)
        self.assertEqual(self.compare(4)["status"], "rejected")
        obj = load(self.res)
        for edit in [dict(status="passed"), dict(level="L3"), dict(observations={}),
                     dict(formal_verdict=True), dict(extra=True), dict(request_pin="0"*64)]:
            self.res.write_bytes(canonical(obj | edit) + b"\n")
            self.result_pin = sha(self.res.read_bytes())
            self.compare(2)

    def test_identity_and_environment(self):
        self.prepare("--suite")
        with self.assertRaises(PermissionError):
            assurance.replay(self.req, self.pin, "Fixture-DEV", self.res)
        with patch("jah.isolation.socket.if_nameindex", return_value=[(1,"lo"),(2,"eth0")]):
            with self.assertRaises(PermissionError):
                assurance.replay(self.req, self.pin, "other", self.res)
        with patch("jah.assurance.os.geteuid", return_value=0):
            with self.assertRaises(PermissionError):
                assurance.replay(self.req, self.pin, "other", self.res)
        for key in PEER:
            peer = PEER | {key: load(self.req)["origin"][key]}
            with patch("jah.assurance.environment", return_value=peer), self.assertRaises(PermissionError):
                assurance.replay(self.req, self.pin, "other", self.res)
        self.assertFalse(self.res.exists())

    def test_task_preflight_only(self):
        self.prepare("--task", SAMPLES/"task.json")
        with patch("jah.runner.execute", side_effect=AssertionError):
            self.replay()
            self.assertEqual(self.compare()["scope"], "preflight")
        self.assertFalse(load(self.res)["observations"]["executed"])

    def test_do_not_export_real_or_unknown_metadata(self):
        spec = assurance.subject(input=SAMPLES/"qc.json")
        for change, exc in [(dict(source="real"), PermissionError), (dict(private_note="omit"), ValueError)]:
            altered = deepcopy(spec)
            altered["data"]["episodes"][0].update(change)
            with self.assertRaises(exc):
                assurance.prepare(altered, "fixture-dev", self.req)
        self.assertFalse(self.req.exists())

    def test_external_pins_and_wrong_request(self):
        self.prepare("--suite")
        self.replay()
        saved = self.result_pin
        self.result_pin = "0"*64
        self.compare(2)
        self.result_pin = saved
        other = self.root/"other"
        receipt = assurance.prepare(assurance.subject(suite=True), "fixture-dev", other)
        with self.assertRaises(ValueError):
            assurance.compare(other, receipt["request_pin"], self.res, self.result_pin)
        self.req.write_bytes(self.req.read_bytes()+b" ")
        self.compare(2)
        self.pin = sha(self.req.read_bytes())
        self.compare(2)

    def test_wrong_build_and_unknown_scope(self):
        self.prepare("--suite")
        original = load(self.req)
        for edit in [dict(version="1.0.0"), dict(bundle="0"*64), dict(level="L3"),
                     dict(subject=dict(kind="shell")), dict(subject=dict(kind="suite", samples="0"*64))]:
            body = original | edit
            self.req.write_bytes(canonical(body)+b"\n")
            with patch("jah.assurance.environment", return_value=PEER), self.assertRaises(ValueError):
                assurance.replay(self.req, sha(self.req.read_bytes()), "other", self.res)
        self.assertFalse(self.res.exists())

    def test_no_promotion(self):
        self.prepare("--suite")
        self.replay()
        for file in (self.req, self.res):
            for role in ("owner", "reviewer", "release", "verifier"):
                with self.assertRaises(ValueError):
                    open_signed(load(file), role)
            result = self.cli(5, "l3", "--freeze", file, "--candidate", "f"*40,
                              "--bundle", self.root, "--review", file, "--replay", self.root)
            self.assertEqual(result["status"], "blocked")
            self.assertFalse(result["formal_verdict"])
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["verdict","--freeze",str(self.res),"--candidate","f"*40,
                                   "--bundle",str(self.root),"--review",str(self.res)]), 5)
            self.assertEqual(main(["verify","--level","L1","--freeze",str(self.req),
                                   "--candidate","f"*40,"--out",str(self.res)]), 2)

    def test_native_verdict_forwarding(self):
        publish(self.req, {"synthetic": True})
        for status in ("blocked", "rejected"):
            with patch("jah.assurance.decide", return_value={"status":status}) as native:
                result = assurance.formal("repo", self.req, "sha", "bundle", "replay", "review")
                native.assert_called_once_with("repo", {"synthetic": True}, "sha", "bundle", "replay", "review")
                self.assertEqual(result["level"], "L3")
                self.assertEqual(result["status"], status)
                self.assertFalse(result["release_authorized"])
