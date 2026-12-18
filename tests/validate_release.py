"""Check the packaged public project against its checkout and updater manifest."""
import hashlib
import json
import subprocess
import sys
import re
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
release = Path(sys.argv[1]) if len(sys.argv)>1 else root / "release"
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
              "h22/Manhattan/Live/metropolaris_manhattan_live_v004.hip", "tests/validate_midtown.py",
              "src/plan_actions.py", "tests/validate_plan.py",
              "src/roadways.py", "src/roadway_hud.py", "tests/validate_roadways.py",
              "tools/make_roadway_demo.py", "h22/Streets/metropolaris_roadways_v001.hip",
              "h22/Manhattan/Aerial/README.md",
              "h22/Manhattan/Aerial/metropolaris_manhattan_live_v007.hip",
              "src/crowd_agents.py", "tools/build_electra.py", "tests/validate_crowd_agents.py"):
        assert payload + f in names
    for path in ("assets/traffic/Traffic.usdc", "assets/traffic/Looks.usda", "src/signals.py",
                 "launchers/Open Signals Demo.cmd", "h22/Traffic_Crowds/metropolaris_signals_v002.hip", "tests/validate_signals.py"):
        assert payload + path in names
    maps = set(re.findall(r"Textures/[A-Za-z]+[.]png", z.read(payload+"assets/traffic/Looks.usda").decode()))
    assert len(maps) == 16 and all(payload+"assets/traffic/"+path in names for path in maps)
    assert payload + "demos/Traffic_Crowds/metropolaris_signals_v002.hip" in names
    assert all(z.getinfo(payload+"assets/traffic/"+path).file_size > 0 for path in maps)
    assert b"metropolaris_signals_v002.hip" in z.read(payload + "launchers/Open Signals Demo.cmd")
    scene = z.read(payload+"h22/Traffic_Crowds/metropolaris_signals_v002.hip")
    assert b"$HIP/../../otls/metropolaris_city_1.58.hda" in scene
    assert not re.search(rb"(?i)(?:[a-z]:[/\\](?:users|assets|projects)[/\\]|PRISM_?JOB)", scene)
    assert not any(name.endswith("metropolaris_signals_v001.hip") for name in names)
    for path in ("src/lighting.py", "tests/validate_lighting.py", "tools/make_lighting_demo.py",
                 "launchers/Open Lighting Demo.cmd", "h22/Look_Publish/metropolaris_lighting_v001.hip"):
        assert payload + path in names, path
    assert b"metropolaris_lighting_v002.hip" in z.read(payload + "launchers/Open Lighting Demo.cmd")
    for scene_version, city_version in (("001", "1.59"), ("002", "1.60")):
        lit = z.read(payload + f"h22/Look_Publish/metropolaris_lighting_v{scene_version}.hip")
        assert f"$HIP/../../otls/metropolaris_city_{city_version}.hda".encode() in lit
        assert not re.search(rb"(?i)(?:[a-z]:[/\\](?:users|assets|projects)[/\\]|PRISM_?JOB)", lit)
    for path in ("src/karma.py", "tests/validate_karma.py", "tools/make_render_demo.py"):
        assert payload + path in names, path
    render = z.read(payload + "h22/Look_Publish/metropolaris_render_v001.hip")
    assert b"$HIP/../../otls/metropolaris_city_1.60.hda" in render and b"/Render/Metropolaris" in render
    assert not re.search(rb"(?i)(?:[a-z]:[/\\](?:users|assets|projects)[/\\]|PRISM_?JOB)", render)
    for scene_version in ("008", "009", "012"):
        aerial = z.read(payload + f"h22/Manhattan/Aerial/metropolaris_manhattan_live_v{scene_version}.hip")
        assert b"$HIP/../../../otls/metropolaris_city_1.60.hda" in aerial
        assert not re.search(rb"(?i)(?:[a-z]:[/\\](?:users|assets|projects|workshop|3d)[/\\]|PRISM_?JOB)", aerial)
    doc = z.read(payload + "docs/HANDOFF.md")
    assert z.read(top + "HANDOFF.md") == doc.replace(b"](handoff/", b"](payload/docs/handoff/").replace(
        b"](../h22/", b"](payload/h22/").replace(b"](REFERENCE.md", b"](payload/docs/REFERENCE.md")
    assert not any({"cache", "backup", ".git", "__pycache__"} & set(f.split("/")) for f in names)
    assert not any(f.lower().endswith((".rat", ".pyc")) for f in names)
print("Verified", len(tracked), "project files and", len(names), "ZIP entries")
