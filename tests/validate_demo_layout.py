"""STATIC: every demo scene sits in a topic folder of h22/, its $HIP/../ paths reach the checkout root from there, and the
h22/README.md index lists it. Plain Python, no Houdini: python tests/validate_demo_layout.py"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from move_scene import _UP, depth, shift_paths  # noqa: E402

ROOT_FOLDERS = {b"otls", b"buildings", b"fixtures", b"rules", b"assets", b"src", b"textures"}
scenes = [f for f in subprocess.check_output(["git", "ls-files", "h22/*.hip"], cwd=ROOT, text=True).splitlines()]
assert len(scenes) >= 48, len(scenes)
index = (ROOT / "h22/README.md").read_text(encoding="utf-8")

for f in scenes:
    path = ROOT / f
    d = depth(path)
    assert d >= 2, f"{f}: scenes go in h22/<Topic>/ (or h22/<Topic>/<Case>/), not in h22/ itself"
    assert path.name in index, f"{f}: missing from h22/README.md"
    raw = path.read_bytes()
    shift_paths(raw, 0)  # raises when the CPIO records do not parse
    for m in re.finditer(rb"\$HIP((?:/\.\.)+)/([A-Za-z0-9_]+)", raw):
        if m.group(2) in ROOT_FOLDERS:
            assert m.group(1).count(b"/..") == d, f"{f}: {m.group(0).decode('latin1')} does not reach the root from depth {d}"
    assert not re.search(rb"\$HIP\\", raw), f"{f}: backslash path"
assert not _UP.search(b"$HIPNAME/..")
print("OK demo layout:", len(scenes), "scenes, paths reach the root from their folders")
