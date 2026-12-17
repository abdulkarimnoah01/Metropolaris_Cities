"""Release in two guarded steps. Publishing needs the owner's explicit go for this version (AGENTS.md).

    python tools/release.py build      clean tree only: zip from a detached worktree of HEAD, validate_release.py
    python tools/release.py publish    tag v<ver>, push, GitHub release (Latest), download and checksum the published
                                       zip, install it here with install.ps1 -Quiet, smoke-cook it in a fresh hython

Run tools/run_suites.py before build. After publish, update docs/STATUS.md, CHANGELOG and the handoff.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "abdulkarimnoah01/Metropolaris_Cities"  # 1.59: the successor of metropolaris-city
sys.path.insert(0, str(ROOT / "tools"))
import run_suites  # noqa: E402  (shares the hython path)

SMOKE = """import hou
v = %r
t = hou.lopNodeTypeCategory().nodeType("metropolaris::city::" + v)
assert t, "city %%s not on the package path" %% v
path = t.definition().libraryFilePath()
assert "Metropolaris/versions/" + v in path.replace("\\\\", "/"), path
n = hou.node("/stage").createNode(t.name())
n.setParms(dict(plan_source="grid", grid_sizex=490, grid_sizey=490, grid_blockx=80, grid_blocky=80, zone_mode="auto",
                tile_size=120, paving_mode="basic"))
g = n.node("generate")
assert g.stage() and not g.errors() and not n.errors(), (g.errors(), n.errors())
print("smoke ok", path, "lots", len(n.hdaModule().lot_index() or []))
"""


def run(*cmd, cwd=ROOT, out=False):
    r = subprocess.run(list(cmd), cwd=cwd, capture_output=out, text=True)
    if r.returncode:
        sys.exit(f"failed ({r.returncode}): {' '.join(map(str, cmd))}\n{(r.stderr or '') if out else ''}")
    return r.stdout if out else ""


def version():
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def clean():
    if run("git", "status", "--porcelain", out=True).strip():
        sys.exit("the working tree is not clean: commit first (releases come only from committed work)")


def build():
    clean()
    ver, head = version(), run("git", "rev-parse", "--short", "HEAD", out=True).strip()
    wt = Path(tempfile.mkdtemp()) / "wt"
    run("git", "worktree", "add", "--detach", str(wt), "HEAD")
    try:
        run(sys.executable, "tools/make_release.py", cwd=wt)
        out = ROOT / "release"
        out.mkdir(exist_ok=True)
        for f in (f"Metropolaris-{ver}.zip", "version.json"):
            shutil.copy2(wt / "release" / f, out / f)
        run(sys.executable, "tests/validate_release.py", str(out))
    finally:
        run("git", "worktree", "remove", "--force", str(wt))
    info = json.loads((ROOT / "release" / "version.json").read_text())
    print(f"\nBuilt Metropolaris {ver} from {head}: {info['zip']} {info['size'] / 2**20:.1f} MB sha256 {info['sha256']}")
    print("Notes:\n  " + "\n  ".join(info.get("notes") or []))
    print(f"\nShow the owner the version, tag v{ver} and notes. Only after their go: python tools/release.py publish")


def publish():
    clean()
    ver = version()
    rel = ROOT / "release"
    info = json.loads((rel / "version.json").read_text())
    zp = rel / f"Metropolaris-{ver}.zip"
    assert info["version"] == ver and zp.exists(), "build first: python tools/release.py build"
    assert hashlib.sha256(zp.read_bytes()).hexdigest() == info["sha256"], "zip and version.json differ: build again"
    if run("git", "tag", "-l", f"v{ver}", out=True).strip():
        sys.exit(f"tag v{ver} exists already: released versions are immutable, bump to the next version")
    run("git", "tag", f"v{ver}")
    run("git", "push", "origin", "HEAD:main", f"v{ver}")
    notes = "\n".join("- " + n for n in info.get("notes") or [])
    run("gh", "release", "create", f"v{ver}", str(zp), str(rel / "version.json"), "-R", REPO,
        "--title", f"Metropolaris {ver}", "--notes", notes or f"Metropolaris {ver}", "--latest")
    dl = Path(tempfile.mkdtemp())
    run("gh", "release", "download", f"v{ver}", "-R", REPO, "-D", str(dl))
    got = hashlib.sha256((dl / zp.name).read_bytes()).hexdigest()
    assert got == info["sha256"], f"published zip checksum {got} differs from {info['sha256']}"
    with zipfile.ZipFile(dl / zp.name) as z:
        z.extractall(dl / "x")
    run("powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
        str(dl / "x" / f"Metropolaris-{ver}" / "install.ps1"), "-Quiet")
    smoke = dl / "smoke.py"
    smoke.write_text(SMOKE % ver, encoding="utf-8")
    run(run_suites.HYTHON, str(smoke), cwd=dl)
    shutil.rmtree(dl, ignore_errors=True)
    print(f"Released and installed {ver}: https://github.com/{REPO}/releases/tag/v{ver}")
    print("Next: update docs/STATUS.md, CHANGELOG and the handoff; the next change goes into a new version "
          "(python tools/bump_version.py <next>).")


if __name__ == "__main__":
    steps = {"build": build, "publish": publish}
    if len(sys.argv) != 2 or sys.argv[1] not in steps:
        sys.exit(__doc__)
    steps[sys.argv[1]]()
