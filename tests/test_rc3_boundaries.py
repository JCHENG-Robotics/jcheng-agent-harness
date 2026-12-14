"""RC3 review regressions. Only synthetic requests and filesystem views."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from jah import assurance, isolation
from jah.contracts import canonical, load, sha


class RuntimeClaims(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.request, self.out = (Path(tmp.name, name) for name in ("request", "observations"))
        self.pin = assurance.prepare(assurance.subject(suite=True), "fixture-author",
                                     self.request, expected_reviewer="fixture-peer")["request_pin"]
        self.peer = {"workspace": "1"*64, "network": "2"*64}

    def replay(self):
        with patch.object(assurance, "environment", return_value=self.peer):
            return assurance.replay(self.request, self.pin, "fixture-peer", self.out)

    def compare(self, record):
        raw = canonical(record) + b"\n"
        self.out.write_bytes(raw)
        return assurance.compare(self.request, self.pin, self.out, sha(raw))

    def test_invalid_runtime_before_execution(self):
        invalid = assurance._runtime() | {"architecture": "riscv64"}
        with patch.object(assurance, "_runtime", return_value=invalid), \
                patch.object(assurance, "_run", side_effect=AssertionError), \
                self.assertRaisesRegex(ValueError, "invalid runtime"):
            self.replay()
        self.assertFalse(self.out.exists())

    def test_rehashed_unsupported_claims(self):
        self.replay()
        record = load(self.out)
        for delta in [{"python": v} for v in ("3.11.9", "3.13.0", "3.99.99", "3.12.01", None)] + [
                {"architecture": "riscv64"}, {"implementation": "PyPy"},
                {"os": "Other"}, {"lock_sha256": "0"*64}]:
            with self.subTest(delta=delta), patch.object(assurance, "_run", side_effect=AssertionError), \
                    self.assertRaisesRegex(ValueError, "invalid runtime"):
                self.compare(record | {"runtime": record["runtime"] | delta})
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            self.compare(record | {"runtime_attested": True})

    def test_supported_patch_levels_remain_unattested(self):
        self.assertIs(self.replay()["runtime_attested"], False)
        record = load(self.out)
        for version in ("3.12.0", "3.12.3", "3.12.16"):
            result = self.compare(record | {"runtime": record["runtime"] | {"python": version}})
            self.assertEqual(result["consistency"], "matched")
            for name in ("runtime_attested", "environment_attested", "identity_attested",
                         "formal_verdict", "release_authorized"):
                self.assertIs(result[name], False)

    def test_commit_mismatch_keeps_kit_binding(self):
        other = None if load(self.request)["source_commit"] else "f"*40
        with patch.object(assurance, "_commit", return_value=other), \
                self.assertRaisesRegex(ValueError, "original offline kit"):
            self.replay()
        self.assertFalse(self.out.exists())


class ExposureChecks(unittest.TestCase):
    def test_restricted_mounts(self):
        for path in ("/etc", "/etc/ssh", "/etc/ssh/fixture", "/root", "/home/user"):
            with self.subTest(path=path), self.assertRaisesRegex(PermissionError, "restricted mount"):
                isolation._check_paths([path])

    def test_non_mount_views(self):
        with TemporaryDirectory() as temp:
            base = Path(temp)
            (base/"root").mkdir()
            (base/"etc").mkdir()
            original = isolation.os
            with patch.object(isolation, "os") as view:
                view.lstat.side_effect = lambda p: original.lstat(base/p[1:])
                view.scandir.side_effect = lambda p: original.scandir(base/p[1:])
                isolation._check_paths(["/etc/ld.so.cache"])
                (base/"root/fixture").touch()
                with self.assertRaisesRegex(PermissionError, "nonempty"):
                    isolation._check_paths([])
                (base/"root/fixture").unlink()
                (base/"etc/ssh").mkdir()
                with self.assertRaisesRegex(PermissionError, "visible"):
                    isolation._check_paths([])
                (base/"etc/ssh").rmdir()
                (base/"home").symlink_to("root")
                with self.assertRaisesRegex(PermissionError, "visible"):
                    isolation._check_paths([])
                (base/"home").unlink()
                view.scandir.side_effect = PermissionError("unreadable")
                with self.assertRaisesRegex(PermissionError, "unreadable"):
                    isolation._check_paths([])
