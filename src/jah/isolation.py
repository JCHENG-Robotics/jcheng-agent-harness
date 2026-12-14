"""Shared pre-install and runtime checks. The operator supplies the isolation."""
import os
from pathlib import Path
import socket
import sys


def check_offline():
    if os.geteuid() == 0 or {name for _, name in socket.if_nameindex()} != {"lo"}:
        raise PermissionError("L2 requires a non-root offline environment with loopback only")
    status = dict(row.split(":", 1) for row in Path("/proc/self/status").read_text().splitlines()
                  if ":" in row)
    if any(int(status.get(key, "1"), 16) != 0 for key in ("CapEff", "CapPrm", "CapBnd")):
        raise PermissionError("L2 requires zero effective, permitted and bounding capabilities")
    # Look for exposed mounts and endpoints. Never read the contents of a credential.
    mounts = [line.split()[4] for line in Path("/proc/self/mountinfo").read_text().splitlines()]
    restricted = ("/home", "/root", "/etc/jah", "/run/docker.sock", "/run/containerd",
                  "/var/run/docker.sock", "/run/podman")
    if any(p == root or p.startswith(root + "/") for p in mounts for root in restricted):
        raise PermissionError("L2 restricted mount")
    if any(os.path.lexists(p) for p in restricted[2:]) or (
            Path("/home").is_dir() and any(Path("/home").iterdir())):
        raise PermissionError("L2 host directories or service endpoints visible")
    if any(item.name.startswith(("video", "ttyUSB", "ttyACM", "gpiochip", "hidraw", "spidev",
                                 "i2c-", "nvidia", "kvm", "bus")) for item in Path("/dev").iterdir()):
        raise PermissionError("L2 requires a minimal device view")


if __name__ == "__main__":
    try:
        check_offline()
    except (OSError, ValueError) as error:
        print(f"L2 BLOCKED: {error}", file=sys.stderr)
        sys.exit(3)
