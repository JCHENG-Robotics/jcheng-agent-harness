from support import Lab
from jah.integration import plan,apply,rollback,binding,check_lock,check_binding
from jah.contracts import publish,load
from jah.freeze import freeze
from jah.trust import envelope
from jah.release import release_hash
from jah import VERSION

class Adoption(Lab):
    def setUp(self):
        super().setUp()
        self.release=self.dir/"release"
        self.release.mkdir()
        self.lock=dict(schema_version="1.0",release=VERSION,source_commit="b"*40,
            bundle_sha256=release_hash(),contracts_major=1,compatibility=dict(python_min="3.12",adapter="codex-v1"))
        self.body=dict(lock=self.lock,expires="2099-12-31T23:59:59Z")
        publish(self.release/"lock.json",envelope(self.body,"release"))
        self.user=self.repo/"AGENTS.md"
        self.user.write_bytes(b"owner\r\n")
        self.receipt=self.dir/"receipt"
    def test_adoption(self):
        request=plan(self.repo,self.release)
        with self.assertRaises(ValueError):
            apply(self.repo,self.release,request|dict(after={}),self.receipt)
        apply(self.repo,self.release,request,self.receipt)
        self.assertTrue(binding(self.repo))
        self.assertFalse(apply(self.repo,self.release,plan(self.repo,self.release),self.receipt)["changed"])
        with self.assertRaises(PermissionError):
            freeze(self.task,self.dir/"illegal",repo=self.repo)
        managed=self.user.read_bytes()
        self.user.write_text("owner changed")
        with self.assertRaises(PermissionError):
            rollback(self.repo,self.receipt)
        self.assertEqual(self.user.read_text(),"owner changed")
        self.user.write_bytes(managed)
        rollback(self.repo,self.receipt)
        self.assertEqual(self.user.read_bytes(),b"owner\r\n")
        self.assertIsNone(binding(self.repo))
    def test_profile_tamper(self):
        apply(self.repo,self.release,plan(self.repo,self.release),self.receipt)
        (self.repo/".jah/profile.yaml").write_text('{"profile":"offline"}')
        with self.assertRaises(PermissionError):
            binding(self.repo)
    def test_version(self):
        for change in [dict(release="1.0.0" if "rc" in VERSION else "1.0.0rc1"),
                       dict(compatibility=self.lock["compatibility"]|dict(python_min="99.0")),
                       dict(release="9.0.0"),dict(contracts_major=2),dict(bundle_sha256="e"*64)]:
            with self.assertRaises(ValueError):
                check_lock(envelope(self.body|dict(lock=self.lock|change),"release"))
        with self.assertRaises(ValueError):
            check_lock(envelope(self.body|dict(expires="2000-01-01T00:00:00Z"),"release"))
    def test_link(self):
        (self.repo/".jah").symlink_to(self.dir)
        with self.assertRaises(ValueError):
            plan(self.repo,self.release)
