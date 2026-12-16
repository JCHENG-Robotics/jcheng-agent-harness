"""Shared pre-install and runtime checks. The operator supplies the isolation."""
import os
from pathlib import Path
import socket
import stat
import sys


def _check_paths(mounts):
    homes = ("/home", "/root")
    endpoints = ("/etc/jah", "/etc/ssh", "/run/docker.sock", "/run/containerd",
                 "/var/run/docker.sock", "/run/podman")
    if "/etc" in mounts or any(p == root or p.startswith(root + "/")
                              for p in mounts for root in homes + endpoints):
        raise PermissionError("L2 restricted mount")
    for path in homes + endpoints:
        try:
            mode = os.lstat(path).st_mode
        except FileNotFoundError:
            continue
        if path in endpoints or not stat.S_ISDIR(mode):
            raise PermissionError("L2 host directories or service endpoints visible")
        with os.scandir(path) as entries:
            if next(entries, None) is not None:
                raise PermissionError("L2 nonempty home directory")


def check_offline():
    if os.geteuid() == 0 or {name for _, name in socket.if_nameindex()} != {"lo"}:
        raise PermissionError("L2 requires a non-root offline environment with loopback only")
    status = dict(row.split(":", 1) for row in Path("/proc/self/status").read_text().splitlines()
                  if ":" in row)
    if any(int(status.get(key, "1"), 16) != 0 for key in ("CapEff", "CapPrm", "CapBnd")):
        raise PermissionError("L2 requires zero effective, permitted and bounding capabilities")
    # Look for exposed mounts and endpoints. Never read the contents of a credential.
    mounts = [line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    _check_paths(mounts)
    if any(item.name.startswith(("video", "ttyUSB", "ttyACM", "gpiochip", "hidraw", "spidev",
                                 "i2c-", "nvidia", "kvm", "bus")) for item in Path("/dev").iterdir()):
        raise PermissionError("L2 requires a minimal device view")


if __name__ == "__main__":
    try:
        check_offline()
    except (OSError, ValueError) as error:
        print(f"L2 BLOCKED: {error}", file=sys.stderr)
        sys.exit(3)
