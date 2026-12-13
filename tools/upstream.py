"""Check a previously fetched byte cache without executing any upstream content."""
from pathlib import Path
import hashlib, json, sys

def verify(rows, cache):
    notice = Path("third_party/NOTICE.md").read_text()
    for row in rows:
        repo = row["origin"].split("/")[-1]
        root = cache/repo
        file = root/row["path"]
        assert row["origin"].split("github.com/")[1] in notice
        assert row["usage"] == "reference-only" and len(row["commit"]) == 40
        assert hashlib.sha256(file.read_bytes()).hexdigest() == row["content_sha256"]
        if row["license"] == "unknown":
            assert row["license_sha256"] is None and "no copying" in notice
        else:
            license_file = root/("pstack/LICENSE" if repo=="plugins" else "LICENSE")
            assert hashlib.sha256(license_file.read_bytes()).hexdigest() == row["license_sha256"]
            assert row["license"] in ("MIT","Apache-2.0") and row["license"] in notice
    return len(rows)

if __name__=="__main__":
    rows=json.loads(Path("third_party/sources.lock.json").read_text())
    cache=Path(sys.argv[1])
    print("pinned files",verify(rows,cache))
    for change in [{"content_sha256":"0"*64},{"usage":"import"},{"license":""}]:
        try:
            verify([rows[0]|change],cache)
        except AssertionError:
            print("rejected",change)
        else:
            raise RuntimeError("mutation survived")
