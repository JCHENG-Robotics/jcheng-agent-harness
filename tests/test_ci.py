import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jah import VERSION
from jah.ci import evaluate, verify
from jah.contracts import digest, load, publish, sha
from jah.trust import envelope, init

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


class SignedResult(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "keys"
        init(self.home)
        self.enterContext(patch.dict(os.environ, JAH_HOME=str(self.home)))
        self.archive = Path(tmp.name) / "kit.tar.gz"
        self.archive.write_bytes(b"offline kit fixture")
        self.claim_path = Path(tmp.name) / "ci.json"
        self.expected = dict(repository="test/jah", head="a" * 40, workflow_digest="b" * 64,
                             app_id=4, freeze="d" * 64, attempt=2, protected_ref="refs/heads/trusted",
                             bundle=sha(self.archive.read_bytes()), version=VERSION, run_id=123)
        self.body = self.expected | dict(kind="jah-ci-v1", issued="2026-01-01T00:00:00Z",
                                         expires="2026-01-02T00:00:00Z", event="trusted-verification",
                                         conclusion="success", cancelled=False, independent_verdict="accepted")
        self.host = load(self.home / "authority.json") | {"ci": self.expected}
        self.enterContext(patch("jah.ci.authority", return_value=self.host))
        self.enterContext(patch("jah.ci.now", return_value="2026-01-01T12:00:00Z"))

    def check(self):
        return verify(self.expected["head"], self.claim_path, self.archive)

    def test_developer_keys_cannot_establish_provider_trust(self):
        publish(self.claim_path, envelope(self.body, "verifier"))
        with self.assertRaisesRegex(PermissionError, "protected CI"):
            self.check()

    @patch("jah.ci.protected", return_value=True)
    def test_pinned_claim_and_archive(self, _protected):
        signed = envelope(self.body, "verifier")
        publish(self.claim_path, signed)
        result = self.check()
        self.assertEqual(result["binding"], "matched")
        self.assertIs(result["release_authorized"], False)
        with self.assertRaisesRegex(PermissionError, "stale CI"):
            verify("f" * 40, self.claim_path, self.archive)
        self.host["revoked"].append(digest(self.body))
        with self.assertRaisesRegex(PermissionError, "revoked"):
            self.check()
        self.host["revoked"].clear()
        self.archive.write_bytes(b"replaced")
        with self.assertRaisesRegex(ValueError, "archive mismatch"):
            self.check()

    @patch("jah.ci.protected", return_value=True)
    def test_different_signed_runs_and_issuers(self, _protected):
        for change in (dict(run_id=True), dict(run_id=456), dict(attempt=1), dict(version="0.1.1"),
                       dict(kind="advisory"), dict(protected_ref="refs/heads/other")):
            with self.subTest(change=change):
                publish(self.claim_path, envelope(self.body | change, "verifier"))
                with self.assertRaises((ValueError, PermissionError)):
                    self.check()
                self.claim_path.unlink()
        publish(self.claim_path, envelope(self.body, "reviewer"))
        with self.assertRaises(ValueError):
            self.check()
        self.claim_path.unlink()
        forged = envelope(self.body, "verifier") | {"signature": "0" * 128}
        publish(self.claim_path, forged)
        with self.assertRaisesRegex(PermissionError, "invalid signature"):
            self.check()
