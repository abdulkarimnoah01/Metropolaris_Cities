"""Build the release package: python tools/make_release.py [--allow-dirty] [--version=X.Y.Z]

Writes release/Metropolaris-<ver>.zip and release/version.json (the manifest the Update button reads: version, zip
name, SHA-256, size, supported Houdini, notes = commit subjects since the previous tag). The zip holds
Install Metropolaris.cmd, Uninstall Metropolaris.cmd, install.ps1, README.md and payload/ (the Houdini 22 HDAs in otls/,
h22/, buildings/, fixtures/, docs/, src/, rules/, the Metropolaris menu, VERSION.json and update_source.txt). Only files
git tracks go in, and they must match the last commit (--allow-dirty skips that).

Publish (after the release commit is tagged and pushed):
    gh release create v<ver> release/Metropolaris-<ver>.zip release/version.json --title "Metropolaris <ver>"
Every installed copy then finds it through releases/latest/download/.
"""
import datetime
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UPDATE_SOURCE = "https://github.com/abdulkarimnoah01/Metropolaris_Cities/releases/latest/download/"  # 1.59: the successor repository
# builds: Houdini version (major.minor, or major) -> payload folder whose otls/ holds that build ("" = the top level).
# 1.51 and later: Houdini 22 only (otls/, built and tested with 22.0.368). The published 20.5 builds stay in h20.5/otls
# for older scenes, but the installer and updater no longer offer them (releases up to 1.50 keep their own manifests).
HOUDINI = {"min": "22.0", "max_exclusive": "23.0", "builds": {"22": ""}}
PAYLOAD_DIRS = ("otls", "h22", "launchers", "src", "buildings", "assets", "fixtures", "docs", "rules", "textures",
                "tools", "tests", "installer", "vendor")
PAYLOAD_ROOT = {"VERSION", "README.md", "AGENTS.md", "CLAUDE.md", "LICENSE", ".gitignore", ".gitattributes"}


def version():
    ver = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    text = (ROOT / "tools" / "build_metropolaris.py").read_text(encoding="utf-8")
    built = re.search(r"metropolaris_city_(\d+\.\d+)\.hda", text).group(1)
    assert ver == built, f"VERSION {ver} but build_metropolaris.py builds {built}: run tools/bump_version.py"
    return ver


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT)] + list(args), capture_output=True, text=True, check=True).stdout


def payload_files():
    """Tracked files that go into payload/: the folders above, plus project metadata."""
    tracked = git("ls-files", "--cached").splitlines()
    return [f for f in tracked if f.split("/")[0] in PAYLOAD_DIRS or f in PAYLOAD_ROOT]


def notes():
    if version() == "1.60":
        return ["Render & Sample integrates native Karma CPU and XPU controls, city IDs, Cryptomatte and light groups.",
                "Lookdev recovers legacy painted cells and supports Fast Preview for street lights and traffic signals.",
                "Sun / Dome, Street Lights & Signals and Windows & Signs switch independently in Lookdev and the HUD.",
                "Manhattan Aerial v012 opens in daylight with a 27 mm camera, 920-person target and Fast Preview. Supply your own licensed kits for render models.",
                "Demos are grouped by topic under h22 and the packaged demos folder."]
    if version() == "1.59":
        return ["Every street lamp lights the street in Karma through one light inside each lamp model.",
                "Lookdev > Lighting sets lamps and signals city-wide; the Lookdev viewport HUD (F6 > L) shows the same controls.",
                "Includes the Lighting demo and its launcher. Releases now come from Metropolaris_Cities."]
    if version() == "1.58":
        return ["Standard traffic follows emissive three-aspect signals with amber and all-red clearance.",
                "Street plates use mapped or procedural names. Plan groups street and terrain controls.",
                "Includes the Signals demo, launcher, model, look layer and all 16 runtime texture maps."]
    try:
        previous = git("describe", "--tags", "--abbrev=0", "HEAD~1").strip()
        return [s for s in git("log", "--format=%s", previous + "..HEAD").splitlines() if s][:20]
    except subprocess.CalledProcessError:
        return []


def build(out, allow_dirty=False, ver=None):
    """Write the zip and version.json into `out`; returns (zip path, manifest)."""
    ver = ver or version()
    files = payload_files()
    required = {"src/city_paving.py", "src/city_paving_plan.py", "tests/validate_paving.py",
                "vendor/LICENSE.txt", "vendor/LICENSE_GEOS", "vendor/LICENSE_win32",
                "h22/Manhattan/Live/metropolaris_manhattan_live_v004.hip", "docs/HANDOFF.md"}
    required.update(f"h22/{folder}/metropolaris_{name}_v003.hip" for folder, name in
                    (("Traffic_Crowds", "traffic"), ("Traffic_Crowds", "crowds"), ("Streets", "streets")))
    required.update({"src/osm_adapt.py", "tests/validate_osm_adapt.py", "tests/validate_pull_assets.py",
                     "tests/validate_industrial.py", "tests/validate_planting_traffic.py"})
    required.update({"src/hud_overlay.py", "src/section_hud_overlay.py", "src/city_state.py", "tests/validate_shortcuts.py"})
    required.update({"h22/Manhattan/Aerial/README.md", "h22/Manhattan/Aerial/metropolaris_manhattan_live_v007.hip",
                     "h22/Manhattan/Aerial/metropolaris_manhattan_live_v008.hip", "tools/make_aerial_demo.py",
                     "h22/Manhattan/Aerial/metropolaris_manhattan_live_v009.hip",
                     "h22/Manhattan/Aerial/metropolaris_manhattan_live_v012.hip",
                     "tools/make_aerial_preview.py", "tests/validate_aerial.py"})
    required.update({"src/signals.py", "tests/validate_signals.py", "tools/prepare_signals.py",
                     "tools/portable_signals.py", "tools/make_signal_demo.py", "launchers/Open Signals Demo.cmd", "h22/Traffic_Crowds/metropolaris_signals_v002.hip",
                     "assets/traffic/Traffic.usdc", "assets/traffic/Looks.usda"})
    required.update({"src/karma.py", "tests/validate_karma.py", "tools/make_render_demo.py",
                     "h22/Look_Publish/metropolaris_render_v001.hip"})
    required.update({"src/lighting.py", "tests/validate_lighting.py", "tools/make_lighting_demo.py",
                     "launchers/Open Lighting Demo.cmd", "h22/Look_Publish/metropolaris_lighting_v001.hip",
                     "h22/Look_Publish/metropolaris_lighting_v002.hip"})
    required.update(f"assets/traffic/Textures/{name}.png" for name in
                    ("Red", "RedLit", "Amber", "AmberLit", "Green", "GreenLit", "GlassNormal",
                     "Iron", "IronNormal", "IronRough", "Nickel", "NickelNormal", "NickelRough",
                     "Zinc", "ZincNormal", "ZincRough"))
    required.update({"src/roadways.py", "src/roadway_hud.py", "tests/validate_roadways.py",
                     "tools/make_roadway_demo.py", "h22/Streets/metropolaris_roadways_v001.hip"})
    required.update({"src/plan_actions.py", "tests/validate_plan.py", "tests/validate_road_fit.py"})
    required.update({"src/zoning_hud.py", "tests/validate_zoning.py"})
    required.update({"src/crowd_agents.py", "src/crowds.py", "tools/build_electra.py",
                     "tests/validate_crowds.py", "tests/validate_crowd_agents.py", "docs/CROWDS.md"})
    required.update(f"vendor/shapely-2.1.2-{abi}-{abi}-win_amd64.whl" for abi in ("cp310", "cp311", "cp313"))
    required.update(f"otls/metropolaris_{kind}_{version()}.hda" for kind in ("city", "building"))
    required.update(f"textures/street/{name}.png" for name in
                    ("arrows", "paint_wear", "asphalt_color", "asphalt_rough", "asphalt_normal", "road_damage", "road_pool"))
    required.update(f"textures/grass/grass_{name}.png" for name in ("color", "normal", "patches", "rough"))
    missing = required.difference(files) | {f for f in required if not (ROOT / f).is_file() or not (ROOT / f).stat().st_size}
    if missing:
        raise SystemExit("Missing required package files: " + ", ".join(sorted(missing)))
    dirty = git("status", "--porcelain", "--untracked-files=no").strip()
    if dirty and not allow_dirty:
        raise SystemExit("These files differ from the last commit (commit them, or pass --allow-dirty):\n" + dirty)
    stage = Path(tempfile.mkdtemp(prefix="metropolaris_release_"))
    try:
        top = stage / ("Metropolaris-" + ver)
        payload = top / "payload"
        for f in files:
            (payload / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / f, payload / f)
        # Installed projects keep the old demo paths without tracking duplicate HIPs.
        shutil.copytree(payload / "h22", payload / "demos", dirs_exist_ok=True)
        handoff = (payload / "docs/HANDOFF.md").read_bytes()
        (top / "HANDOFF.md").write_bytes(handoff.replace(b"](handoff/", b"](payload/docs/handoff/").replace(
            b"](../h22/", b"](payload/h22/").replace(b"](REFERENCE.md", b"](payload/docs/REFERENCE.md"))
        shutil.copy2(ROOT / "installer" / "MainMenuCommon.xml", payload)
        for sub in filter(None, HOUDINI["builds"].values()):  # each build folder is its own Houdini path entry
            (payload / sub).mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / "installer" / "MainMenuCommon.xml", payload / sub)
        (payload / "VERSION.json").write_text(json.dumps({"name": "Metropolaris", "version": ver, "houdini": HOUDINI},
                                                         indent=2), encoding="utf-8")
        (payload / "update_source.txt").write_text(UPDATE_SOURCE + "\n", encoding="utf-8")
        for f in ("install.ps1", "Install Metropolaris.cmd", "Uninstall Metropolaris.cmd"):
            shutil.copy2(ROOT / "installer" / f, top / f)
        readme = (payload / "README.md").read_text(encoding="utf-8")
        readme = re.sub(r'(?<=\]\()(?=[a-zA-Z0-9_.-]+(?:/|\)))|(?<=src=")(?=docs/)|(?<=srcset=")(?=docs/)',
                        "payload/", readme)
        (top / "README.md").write_text(readme, encoding="utf-8")
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        archive = out / ("Metropolaris-%s.zip" % ver)
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(top.rglob("*")):
                if p.is_file():
                    z.write(p, p.relative_to(stage).as_posix())
    finally:
        shutil.rmtree(stage, ignore_errors=True)
    data = archive.read_bytes()
    manifest = {"name": "Metropolaris", "version": ver, "released": datetime.date.today().isoformat(),
                "zip": archive.name, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data),
                "houdini": HOUDINI, "notes": notes()}
    (out / "version.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return archive, manifest


if __name__ == "__main__":
    ver = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--version=")), None)  # e.g. a 1.11.1 docs release
    zip_path, info = build(ROOT / "release", allow_dirty="--allow-dirty" in sys.argv, ver=ver)
    print("built %s (%.1f MB), sha256 %s" % (zip_path, info["size"] / 1e6, info["sha256"]))
    print('publish: gh release create v%s "%s" "%s" --title "Metropolaris %s"'
          % (info["version"], zip_path, zip_path.parent / "version.json", info["version"]))
