"""JCHENG Agent Harness."""
from pathlib import Path

VERSION = "1.0.0rc1"
ROOT = Path(__file__).resolve().parent / "resources"
if not ROOT.is_dir():
    ROOT = Path(__file__).resolve().parents[2]
