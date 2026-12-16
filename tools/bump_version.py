"""Start the next version: python tools/bump_version.py 1.59        (check only: python tools/bump_version.py --check)

VERSION holds the version in development. A bump rewrites the current version to the new one in the City and Building
builders (HDA file names, type names) and in the default METROPOLARIS_CITY_VERSION of the suites, then writes VERSION.
It never touches released HDAs or versioned scenes: rebuild with tools/build_metropolaris.py and tools/build_building.py
to create the new HDA files. Release-specific files (make_release.py, validate_release.py, the Signals demo tools) are
edited by hand for each release.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = [ROOT / "tools" / "build_metropolaris.py", ROOT / "tools" / "build_building.py"] + sorted(
    p for p in (ROOT / "tests").glob("validate_*.py") if p.name != "validate_release.py")


def patterns(v):
    v = re.escape(v)
    return [re.compile(r"(metropolaris_(?:city|building)_)%s(\.hda)" % v),
            re.compile(r"(metropolaris::(?:city|building|atmolayer)::)%s()(?![\d.])" % v),
            re.compile(r"(METROPOLARIS_CITY_VERSION\"\s*,\s*\")%s(\")" % v)]


def current():
    return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def stale(v):
    """Files whose current-version references name another version (a missed bump)."""
    other = re.compile(r"(?:metropolaris_(?:city|building)_|METROPOLARIS_CITY_VERSION\"\s*,\s*\")(\d+\.\d+)")
    out = []
    for p in FILES:
        found = set(other.findall(p.read_text(encoding="utf-8")))
        if found and v not in found:
            out.append((p.relative_to(ROOT).as_posix(), sorted(found)))
    return out


def bump(new):
    old = current()
    key = lambda s: tuple(int(x) for x in s.split("."))
    if key(new) <= key(old):
        sys.exit(f"{new} is not newer than VERSION {old}")
    if (ROOT / "otls" / f"metropolaris_city_{new}.hda").exists():
        sys.exit(f"otls/metropolaris_city_{new}.hda already exists")
    total = 0
    for p in FILES:
        raw = p.read_bytes()  # bytes keep line endings and non-ASCII text exactly
        text = raw.decode("utf-8")
        n = 0
        for pat in patterns(old):
            text, k = pat.subn(lambda m: m.group(1) + new + m.group(2), text)
            n += k
        if n:
            p.write_bytes(text.encode("utf-8"))
            print(f"{n:4d}  {p.relative_to(ROOT).as_posix()}")
            total += n
    (ROOT / "VERSION").write_text(new + "\n", encoding="utf-8")
    print(f"{old} -> {new}: {total} references. Next: rebuild both HDAs, run tools/run_suites.py, add a CHANGELOG entry.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        bad = stale(current())
        for f, vs in bad:
            print(f"stale  {f}: {', '.join(vs)}")
        sys.exit(1 if bad else print(f"all {len(FILES)} files follow VERSION {current()}"))
    if len(sys.argv) != 2 or not re.fullmatch(r"\d+\.\d+", sys.argv[1]):
        sys.exit(__doc__)
    bump(sys.argv[1])
