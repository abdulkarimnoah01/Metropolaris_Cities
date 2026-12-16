"""Offscreen layer picker regression. Uses only temporary USD geometry and a disposable catalog."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import hou
from hutil.PySide import QtCore, QtWidgets
from pxr import Usd, UsdGeom

app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
otls = Path(os.getenv("METROPOLARIS_OTLS_DIR", Path(__file__).resolve().parents[1] / "otls"))
version = os.getenv("METROPOLARIS_CITY_VERSION", "1.58")
hou.hda.installFile(str(otls / f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
n = hou.node("/stage").createNode(f"metropolaris::city::{version}")
n.setParms(dict(plan_source="grid", street_pattern="grid", grid_sizex=300, grid_sizey=300,
                grid_blockx=75, grid_blocky=75, paving_mode="basic", traffic_end=4, crowd_count=24))
m = n.hdaModule()
lib = m.library_module()
m.kz_zone_write(n, 1, dict(id="KZ_001", name="Square", layers=[
    m.kz_layer(name=name, target="sidewalk", assets="type:sidewalk") for name in ("First", "Second")]))
a = m.authored_load(n.evalParm("authored"))
m.authored_kz_bounds(a, "KZ_001", [[-500,-500], [500,-500], [500,500], [-500,500]])
n.parm("authored").set(m.authored_dump(a))
m._planting_write(n, "Park", [m.veg_layer(name="Canopy")])
snapshot = n.evalParm("deploy_assets")


def pick(button, choices, cancel=False):
    errors = []

    def select():
        win = app.activeModalWidget()
        try:
            grid = win.findChild(QtWidgets.QListWidget)
            assert grid.count() == 3
            buttons = {b.text(): b for b in win.findChildren(QtWidgets.QPushButton)}
            buttons["Clear selection"].click()
            for i in range(grid.count()):
                item = grid.item(i)
                if item.text() in choices:
                    item.setCheckState(QtCore.Qt.Checked)
            buttons["Cancel" if cancel else "Apply to layer"].click()
        except Exception as exc:
            errors.append(exc)
            if win:
                win.reject()

    QtCore.QTimer.singleShot(70, select)
    n.parm(button).pressButton()
    assert not errors, errors


with TemporaryDirectory() as tmp:
    os.environ["METROPOLARIS_LIBRARY"] = tmp
    assert Path(lib.library_dir()) == Path(tmp)
    data = lib.load_library()
    files = {}
    for name in ("One", "Two", "Three"):
        file = Path(tmp, "Model " + name + ".usda").as_posix()
        stage = Usd.Stage.CreateNew(file)
        stage.SetDefaultPrim(UsdGeom.Cube.Define(stage, "/Model").GetPrim())
        stage.GetRootLayer().Save()
        del stage
        lib.add_asset(data, file, name=name, category="Park")
        files[name] = file
    lib.save_library(data)
    catalog = Path(lib.library_file()).read_bytes()
    pick("kzl_pull1_1", ["One", "Two"])
    pick("kzl_pull1_2", ["Three"])
    ctx = {"__name__": "pull_hud", "kwargs": {"type": n.type()}}
    exec(n.type().definition().sections()["ViewerStateModule"].contents(), ctx)
    view = QtWidgets.QWidget()
    view.resize(1350, 880)
    calls = []
    hud = ctx["SectionHud"](view, lambda action, **kw: calls.append((action, kw["j"])))
    hud.update("keyzones", ctx["kz_hud_state"](m.kzones_of(n), "KZ_001", {}, "select"))
    for j in (1, 2):
        hud.layer_buttons[j]["pull"].click()
    assert calls == [("pull_assets", 1), ("pull_assets", 2)]
    pick("kzl_pull1_1", [], cancel=True)
    pick("vl_pull1_1", ["One"])
    pick("ml_pull1", ["Two"])
    for key in m.SCATTER_LABELS:
        pick(key + "_pull", ["Two"])
        assert json.loads(n.evalParm(key + "_files")) == [files["Two"]], key
    pick("crowd_pull", ["One", "Three"])
    layers = m.kzones_of(n)[0]["layers"]
    assert set(m.veg_files(layers[0])) == {files["One"], files["Two"]}
    assert m.veg_files(layers[1]) == [files["Three"]]
    assert m.veg_files(m.plantings_of(n)[0]["layers"][0]) == [files["One"]]
    assert json.loads(n.evalParm("ml_files1")) == [files["Two"]]
    n.parm("crowd_mode").set("intelligent")
    s = n.stage()
    assert s and not n.errors(), n.errors()
    names = {k: m.swap_model(f)["name"] for k, f in files.items()}
    for layer, expected in [("First", {"One", "Two"}), ("Second", {"Three"})]:
        items = m._LOT_CACHE["kz"]["kz:KZ_001:" + layer][1]
        assert {it[1] for it in items} == {names[k] for k in expected}, layer
    for key in ("trees", "vehicles", "lights", "people"):
        assert {it[1] for it in m._LOT_CACHE["street"][key]} == {names["Two"]}, key
    trees = m._LOT_CACHE["street"]["trees"]
    assert trees and all(x == y == z and 5 / 7 <= y <= 9 / 7 for *_, (x, y, z) in trees)
    pi = UsdGeom.PointInstancer.Get(s, "/World/City/Crowds/Pedestrians")
    assert pi and len(pi.GetPrototypesRel().GetTargets()) == 10
    assert max(pi.GetProtoIndicesAttr().Get(1)) >= 5
    pick("kzl_pull1_1", [])
    assert not n.evalParm("kzl_files1_1") and n.evalParm("kzl_assets1_1") == "type:sidewalk"
    assert n.stage() and not n.errors()
    assert {it[1] for it in m._LOT_CACHE["kz"]["kz:KZ_001:Second"][1]} == {names["Three"]}
    pick("trees_pull", [])
    assert n.stage() and not n.errors()
    cones = m._LOT_CACHE["street"]["trees"]
    assert [(i, pos, yaw) for i, _, pos, yaw, _ in trees] == [(i, pos, yaw + m.LIB_YAW) for i, _, pos, yaw, _ in cones]
    assert all(x == z and x == y * .7 and 5 <= y <= 9 for *_, (x, y, z) in cones)
    assert Path(lib.library_file()).read_bytes() == catalog and n.evalParm("deploy_assets") == snapshot
    hou.hipFile.clear(suppress_save_prompt=True)
print("OK", hou.applicationVersionString(), "Pull Assets, layer isolation, crowd prototypes and reset")
