import tempfile, unittest, subprocess
from pathlib import Path
from jah.audit import inventory

class Baseline(unittest.TestCase):
    def test_local_only(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):
                inventory(d)
            subprocess.run(["git","init","-q",d],check=True)
            self.assertIsNone(inventory(d)["head"])
            self.assertFalse(inventory(d)["dirty"])
            Path(d,"new").touch()
            self.assertTrue(inventory(d)["dirty"])
            self.assertEqual(inventory(d)["remote_status"],"unknown")
