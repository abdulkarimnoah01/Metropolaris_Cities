"""Check the packaged public project against its checkout and updater manifest."""
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
release = root / "release"
info = json.loads((release / "version.json").read_text())
archive = release / info["zip"]
assert archive.stat().st_size == info["size"]
assert hashlib.sha256(archive.read_bytes()).hexdigest() == info["sha256"]
top = archive.stem + "/"
payload = top + "payload/"
tracked = subprocess.check_output(["git", "ls-files"], cwd=root, text=True).splitlines()
tracked = [f for f in tracked if not f.startswith("h20.5/")]
assert info["houdini"] == {"min": "22.0", "max_exclusive": "23.0", "builds": {"22": ""}}
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    names = set(z.namelist())
    assert len(names) == len(z.namelist())
    assert not any("h20.5" in name.split("/") for name in names)
    installed = json.loads(z.read(payload + "VERSION.json"))
    assert all(installed[k] == info[k] for k in ("name", "version", "houdini"))
    for kind in ("city", "building"):
        assert payload + f"otls/metropolaris_{kind}_{info['version']}.hda" in names
    for f in tracked:
        assert z.read(payload + f) == (root / f).read_bytes(), f
        if f.startswith("h22/"):
            assert z.read(payload + "demos/" + f[4:]) == z.read(payload + f), f
    for f in ("docs/HANDOFF.md", "docs/handoff/Manhattan_Live_143.md",
              "h22/metropolaris_manhattan_live_v004.hip", "tests/validate_midtown.py",
              "src/plan_actions.py", "tests/validate_plan.py",
              "src/roadways.py", "src/roadway_hud.py", "tests/validate_roadways.py",
              "tools/make_roadway_demo.py", "h22/metropolaris_roadways_v001.hip",
              "demos/Manhattan_Project/Public/README.md",
              "demos/Manhattan_Project/Public/metropolaris_manhattan_live_v007.hip",
              "src/crowd_agents.py", "tools/build_electra.py", "tests/validate_crowd_agents.py"):
        assert payload + f in names
    doc = z.read(payload + "docs/HANDOFF.md")
    assert z.read(top + "HANDOFF.md") == doc.replace(b"](handoff/", b"](payload/docs/handoff/")
    assert not any({"cache", "backup", ".git", "__pycache__"} & set(f.split("/")) for f in names)
    assert not any(f.lower().endswith((".rat", ".pyc")) for f in names)
print("Verified", len(tracked), "project files and", len(names), "ZIP entries")
