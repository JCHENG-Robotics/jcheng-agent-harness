"""Offline comparison of a Git SHA-1 commit object and a regular-files-only source archive."""
from pathlib import Path
import hashlib
import re
import sys
import tarfile


def oid(kind, payload):
    prefix = f"{kind} {len(payload)}\0".encode()
    return hashlib.sha1(prefix + payload).digest()


def tree_id(tree):
    rows = []
    for key, value in tree.items():
        folder = isinstance(value, dict)
        mode, obj = (b"40000", tree_id(value)) if folder else value
        rows.append((key + (b"/" if folder else b""), mode + b" " + key + b"\0" + obj))
    return oid("tree", b"".join(row for _, row in sorted(rows)))


def verify(archive, raw_commit, expected):
    commit = Path(raw_commit).read_bytes()
    if not re.fullmatch("[0-9a-f]{40}", expected) or oid("commit", commit).hex() != expected:
        raise ValueError("source commit mismatch")
    tree = {}
    size = 0
    prefix = None
    with tarfile.open(archive, "r:gz") as tar:
        for entry in tar:
            parts = entry.name.rstrip("/").split("/")
            prefix = prefix or parts[0]
            if prefix != parts[0] or set(parts) & {"", ".", "..", ".git"}:
                raise ValueError("unexpected source path")
            if entry.isdir():
                continue
            size += entry.size
            if not entry.isfile() or len(parts) < 2 or len(parts) > 64 or size > 64*1024*1024:
                raise ValueError("unexpected source entry")
            parent = tree
            for folder in parts[1:-1]:
                parent = parent.setdefault(folder.encode(), {})
                if not isinstance(parent, dict):
                    raise ValueError("source prefix conflict")
            name = parts[-1].encode()
            if name in parent:
                raise ValueError("duplicate source file")
            mode = b"100755" if entry.mode & 0o100 else b"100644"
            parent[name] = mode, oid("blob", tar.extractfile(entry).read())
    actual = tree_id(tree).hex()
    if not tree or not commit.startswith(f"tree {actual}\n".encode()):
        raise ValueError("source tree mismatch")
    print("matched", expected, actual)


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("usage: verify-source.py SOURCE.tar.gz COMMIT.raw EXPECTED_COMMIT")
    verify(*sys.argv[1:])
