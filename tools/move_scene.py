"""Move a Houdini 22 scene to another folder of the checkout and keep its $HIP/../ paths valid.

    python tools/move_scene.py <scene.hip> <new/location.hip>

Only the relative path text changes ($HIP/../buildings becomes $HIP/../../buildings one folder deeper); every other byte
of every scene record stays. AGENTS.md allows this path-only edit for released *_v###.hip scenes. The source stays: remove
it with git rm. The new file must not exist.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_UP = re.compile(rb"\$HIP((?:/\.\.)+)")  # $HIP/.. chains; $HIPNAME and $HIP/folder are not matched


def depth(scene):
    """Folders between the checkout root and the scene: 1 for h22/x.hip, 2 for h22/Topic/x.hip."""
    return len(Path(scene).resolve().parent.relative_to(ROOT).parts)


def shift_paths(raw, delta):
    """(bytes, count): the HIP with every $HIP/.. chain lengthened by delta folder levels (negative shortens)."""
    def move(m):
        n = m.group(1).count(b"/..") + delta
        if n < 0:
            raise ValueError("a $HIP/.. path would leave the scene's own folder")
        return b"$HIP" + b"/.." * n

    out, offset, count = bytearray(), 0, 0
    while offset < len(raw):
        header = raw[offset:offset + 76]
        if len(header) != 76 or header[:6] != b"070707":
            raise ValueError("Expected an H22 HIP with ASCII CPIO headers")
        size = int(header[65:76], 8)
        start = offset + 76 + int(header[59:65], 8)
        value = raw[start:start + size]
        if len(value) != size:
            raise ValueError("Truncated HIP record")
        value, n = _UP.subn(move, value)
        count += n
        out += header[:65] + b"%011o" % len(value) + raw[offset + 76:start] + value
        offset = start + size
    return bytes(out), count


def move_scene(source, destination):
    """Write destination from source with its paths shifted by the folder depth difference; returns the path count."""
    data, count = shift_paths(Path(source).read_bytes(), depth(destination) - depth(source))
    with Path(destination).open("xb") as out:
        out.write(data)
    return count


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    print(move_scene(*sys.argv[1:]), "paths moved")
