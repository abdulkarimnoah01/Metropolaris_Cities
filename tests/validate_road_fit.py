"""1.56 road fit: lots_off_roads trims or drops lots a ground road runs into, and kit_file finds a flat Manhattan kit.
Run with hython; it needs no scene and no KitBash files."""
import os
import tempfile
from pathlib import Path

import hou

root = Path(__file__).resolve().parents[1]
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.57")
otls = Path(os.getenv("METROPOLARIS_OTLS_DIR", root / "otls"))
hou.hda.installFile(str(otls / f"metropolaris_city_{version}.hda"), change_oplibraries_file=False, force_use_assets=True)
m = hou.node("/stage").createNode("metropolaris::city::" + version).hdaModule()

road = [dict(pts=[(0.0, 0.0, -100.0), (0.0, 0.0, 100.0)], width=10.0)]  # carriageway |x| < 5 (4.5 with the slack)


def lot(i, cx, w=20.0, d=20.0, **kw):
    return dict(id=i, c=(cx, 0.0), t=(1.0, 0.0), w=w, d=d, box=m._corners((cx, 0.0), (1.0, 0.0), w, d), **kw)


clear, edge, across, pinned = lot("clear", 30.0), lot("edge", 12.0), lot("across", 0.0), lot("pin", 0.0, pinned=True)
out, trimmed, dropped = m.lots_off_roads([clear, edge, across, pinned], road)
ids = {l["id"]: l for l in out}
assert ids["clear"] is clear, "a lot off the road stays as it was"
assert "edge" in ids and ids["edge"]["w"] < 20.0 and ids["edge"]["c"] == edge["c"], ids.get("edge")
assert 12.0 - ids["edge"]["w"] / 2 >= 4.5, "the trimmed lot clears the carriageway"
assert "across" not in ids, "a lot the road runs through the middle of is left out"
assert ids["pin"] is pinned, "pinned lots stay"
assert (trimmed, dropped) == (1, 1), (trimmed, dropped)
assert m.lots_off_roads([clear], [])[0] == [clear]

with tempfile.TemporaryDirectory() as kit:
    os.makedirs(os.path.join(kit, "Manhattan"))
    flat = os.path.join(kit, "Manhattan", "KB3D_MIM_Test_A.usdc")
    open(flat, "w").close()
    assert m.kit_file(kit, "D:/elsewhere/KB3D_MIM_Test_A.usdc") == flat.replace("\\", "/"), "the flat Manhattan layout resolves"
    assert m.kit_file(kit, "KB3D_NTO_Missing.usdc").endswith("Tokyo/Assets/KB3D_NTO_Missing.usdc"), "a missing file keeps the kit path"
    os.makedirs(os.path.join(kit, "NeoTokyo"))
    nto = os.path.join(kit, "NeoTokyo", "KB3D_NTO_BldgLG_A.usdc")
    open(nto, "w").close()
    assert m.kit_file(kit, "KB3D_NTO_BldgLG_A.usdc") == nto.replace("\\", "/"), "any kit folder under the root"
    assert m.kit_file("Z:/nowhere", flat) == flat.replace("\\", "/"), "a row whose own file exists keeps it"
assert m.asset_stem(dict(file="X:/a/KB3D_MIM_Office_A.usdc", stem="kb3d_lnd_tower_b")) == "kb3d_lnd_tower_b", "a stand-in keeps its stem"
assert m.asset_stem(dict(file="X:/a/KB3D_MIM_Office_A.usdc")) == "kb3d_mim_office_a"
print("validate_road_fit: ok")
