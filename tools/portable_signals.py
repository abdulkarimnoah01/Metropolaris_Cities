"""Make the H22 Signals study portable while keeping all scene and node data intact."""
import re
from pathlib import Path

LIB = b"$HIP/../otls/metropolaris_city_1.58.hda"
TYPES = (b"metropolaris::Sop/atmolayer::1.58", b"metropolaris::Lop/city::1.58")
PREFS = b"".join(kind + b" " + LIB + b"\n" for kind in TYPES)


def write_public_demo(source, destination):
    """Edit metadata records of a Houdini ASCII-header CPIO archive into an unused HIP."""
    dest = Path(destination)
    raw = Path(source).read_bytes()
    offset = 0
    result = bytearray()
    seen = set()
    while offset < len(raw):
        header = raw[offset:offset+76]
        if len(header) != 76 or header[:6] != b"070707":
            raise ValueError("Expected an H22 HIP with ASCII CPIO headers")
        size = int(header[65:76], 8)
        start = offset + 76 + int(header[59:65], 8)
        name = raw[offset+76:start-1]
        seen.add(name)
        value = raw[start:start+size]
        if len(value) != size:
            raise ValueError("Truncated HIP record")
        if name == b".variables":
            keep = {b"ACTIVETAKE", b"E", b"EYE", b"PI", b"_HIP_SAVEPLATFORM", b"_HIP_SAVETIME",
                    b"_HIP_SAVEVERSION", b"status"}
            lines = [line for line in value.splitlines() if line.startswith(b"set -g ") and line.split()[2] in keep]
            lines.extend([b"set -g HIPNAME = '" + dest.stem.encode("ascii") + b"'", b'set -g JOB = "$HIP/.."'])
            value = b"\n".join(lines) + b"\n"
        elif name == b".OPlibraries":
            value = LIB + b"\n"
        elif name == b".OPpreferences":
            value = PREFS
        elif name == b".OPfallbacks":
            value = b"".join(line for line in value.splitlines(True)
                             if b":/" not in line and not line.startswith(b"metropolaris::")) + PREFS
        elif name.endswith(b".def"):
            value = re.sub(rb"(?m)^  author [^\r\n]+", b"  author Metropolaris", value)
        result.extend(header[:65] + (b"%011o" % len(value)) + raw[offset+76:start] + value)
        offset = start+size
    required = {b".variables", b".OPlibraries", b".OPpreferences", b".OPfallbacks", b"stage/Signals.def"}
    if not required <= seen or re.search(rb"(?i)[A-Z]:[/\\](?:Users|Projects|Assets)[/\\]", result):
        raise ValueError("Incomplete or nonportable Signals HIP")
    with dest.open("xb") as out:
        out.write(result)
