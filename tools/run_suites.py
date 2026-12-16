"""Run the Houdini suites one by one: python tools/run_suites.py [name ...]

Runs every tests/validate_*.py (or the names given, e.g. road_fit zoning) with H22 hython, one process each, writes a log
per suite to cache/suites/, prints a pass/fail table and exits 1 if any failed. validate_release.py needs a built package
and runs with plain Python, so it is left to tools/release.py. Set HYTHON to use another hython.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HYTHON = os.environ.get("HYTHON", r"C:\Program Files\Side Effects Software\Houdini 22.0.368\bin\hython.exe")
LOGS = ROOT / "cache" / "suites"


def suites(names):
    every = sorted(p for p in (ROOT / "tests").glob("validate_*.py") if p.name != "validate_release.py")
    if not names:
        return every
    picked = [p for p in every if p.stem.removeprefix("validate_") in names or p.stem in names]
    missing = set(names) - {p.stem for p in picked} - {p.stem.removeprefix("validate_") for p in picked}
    if missing:
        sys.exit("no such suite: " + ", ".join(sorted(missing)))
    return picked


def main(names):
    LOGS.mkdir(parents=True, exist_ok=True)
    failed = []
    for p in suites(names):
        log = LOGS / (p.stem + ".log")
        t = time.time()
        with open(log, "w", encoding="utf-8", errors="replace") as fh:
            code = subprocess.run([HYTHON, str(p)], cwd=ROOT, stdout=fh, stderr=subprocess.STDOUT).returncode
        sec = time.time() - t
        print(f"{'ok  ' if code == 0 else 'FAIL'}  {p.stem:28s} {sec:6.0f} s", flush=True)
        if code:
            failed.append(p.stem)
            tail = log.read_text(encoding="utf-8", errors="replace").strip().splitlines()[-3:]
            print("      " + "\n      ".join(tail))
    print(f"{len(failed)} failed: {', '.join(failed)}" if failed else "all passed", f"(logs: {LOGS})")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
