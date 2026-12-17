"""Check the selected City build and the released companion Building."""
import json
import os
from pathlib import Path
from types import SimpleNamespace

import hou
from viewerstate.utils import hotkeyContextForState


root = Path(__file__).resolve().parents[1]
otls = Path(os.environ.get("METROPOLARIS_OTLS_DIR", root / "otls"))
version = os.environ.get("METROPOLARIS_CITY_VERSION", "1.60")
hou.hda.installFile(str(otls / f"metropolaris_city_{version}.hda"), change_oplibraries_file=False)
node = hou.node("/stage").createNode(f"metropolaris::city::{version}")
definition = node.type().definition()
module = {"__name__": "metropolaris_shortcut_test", "kwargs": {"type": node.type()}}
exec(definition.sections()["ViewerStateModule"].contents(), module)
module["STRICT"] = True
module["STATE_NAME"] = definition.sections()["DefaultState"].contents().strip()

keymap = Path(hou.getenv("HFS")) / "houdini/config/Hotkeys/HotkeyDefaultBindings.json"
native = {
    key.casefold()
    for context in json.loads(keymap.read_text(encoding="utf-8-sig"))["contexts"]
    for binding in context.get("bindings", [])
    for key in binding.get("keys", [])
}
keys = module["KEYS"]
hotkeys = module["HOTKEYS"]
edit = module["EDIT_ACTIONS"]
defaults = list(hotkeys.values())
assert tuple(keys[m] for m in module["PLAN_RAIL"])==tuple("QWERTYU")
assert module["PLAN_RAIL"]==("inspect","zone","road","edit","stamp","demolish","rail")
assert set(keys).issubset(module["LIVE"])
assert len(defaults) == len(set(defaults))
assert not (native & {key.split(">", 1)[0].casefold() for key in defaults})
assert len(edit) == len(keys)+len(module["ALIASES"])+14 and hotkeys == {"toggle_edit": "F6", "toggle_hud": "Shift+F9"}
assert {row["mode"]: row["key"] for row in module["hud_model"]("inspect", {})["rail"]} == {
    mode: keys[mode] for mode in module["PLAN_RAIL"]
}

context = hotkeyContextForState(module["STATE_NAME"], hou.lopNodeTypeCategory())
state = module["CityState"].__new__(module["CityState"])
state.node = node
state.picker = state.stroke = None
state.road_pts, state.road_anchors, state.road_free = [], [], None
state.kz_pts, state.kz_free = [], None
state._switch = node.parm("ia_mode").set
state._hud = lambda: None
state.hud_hidden = state.edit_mode = state.interrupted = False
indicator = []
plan_visibility, section_visibility = [], []
state.hud = SimpleNamespace(show=plan_visibility.append)
state.shud = SimpleNamespace(show=section_visibility.append, set_edit_mode=indicator.append)
deleted = []
state._emitter_delete = lambda: deleted.append(True) or True


def press(key, symbol=None, repeat=False):
    dev = SimpleNamespace(
        keyString=lambda: key,
        isAutoRepeat=lambda: repeat,
    )
    return state.onKeyEvent({"ui_event": SimpleNamespace(device=lambda: dev), "hotkey": symbol})


for letter in "qwertyuiopasdfgkjcl":
    assert not press(letter), letter
assert not press("Esc") and not press("1") and not press("]")
assert press("F6") and state.edit_mode and indicator[-1]
assert press("F6", repeat=True) and state.edit_mode
state.interrupted = True
assert not press("W") and not press("Esc")
state.interrupted = False
for mode in keys:
    assert press(keys[mode].lower()), mode
    assert node.parm("ia_mode").evalAsString() == mode
assert not press("Shift+E") and not press("Alt+E")
assert not press("Ctrl+W") and not press("Space")
assert press("e", "h.pane.gview.xformrotate") and node.parm("ia_mode").evalAsString() == "road"
for command, letter in module["VIEW_COMMAND_KEYS"].items():
    assert press("", command) and state._mode() == edit[letter]
assert press("w")
assert press("2") and node.evalParm("ia_zone") == 1
assert press("S") and state._mode()=="regen"
node.parm("ia_mode").set("height")
before = node.evalParm("ia_radius"), node.evalParm("ia_strength")
assert press("]") and press("=")
assert node.evalParm("ia_radius") > before[0] and node.evalParm("ia_strength") > before[1]
assert not press("Shift+F1")
assert press(hotkeys["toggle_hud"]) and plan_visibility[-1] is False and section_visibility[-1] is False
assert press(hotkeys["toggle_hud"], repeat=True) and state.hud_hidden
assert press(keys["crowds"])
assert press(hotkeys["toggle_hud"]) and plan_visibility[-1] is False and section_visibility[-1] is True
assert press(keys["road"]) and not press("Enter") and not press("Backspace")
assert press(keys["emitter"]) and not press("Del") and not deleted
assert press("x") and len(deleted) == 1

state.picker = object()
assert press("Esc") and state.picker is None and state.edit_mode
assert press("Escape") and not state.edit_mode and not indicator[-1]
assert not any(press(k) for k in edit)
assert not any(press("", command) for command in module["VIEW_COMMAND_KEYS"])
assert press("F12", context + ".toggle_edit") and state.edit_mode
assert press("F6") and not state.edit_mode
state._section_action("toggle_edit")
assert state.edit_mode and indicator[-1]
assert press("Esc") and not state.edit_mode

hou.hda.installFile(str(otls / f"metropolaris_building_{version}.hda"), change_oplibraries_file=False)
building = hou.node("/obj").createNode("geo").createNode(f"metropolaris::building::{version}")
assert len(building.geometry().prims()) > 0 and not building.errors()
print(f"OK {hou.applicationVersionString()}: {len(defaults)} defaults, viewer-state dispatch, native pass-through and Building cook")

# Exercise real Qt events on a stand-in drawable, without attaching to a Houdini window.
if module["QtCore"] is not None:
    core, widgets, gui = (module[name] for name in ("QtCore", "QtWidgets", "QtGui"))
    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = widgets.QWidget()
    window.winId()
    view = widgets.QWidget(window)
    view.setObjectName("RE_WindowDrawable")
    view.resize(1280, 720)
    state.hud = SimpleNamespace(parent=view, alive=lambda: True)
    state.shud = module["SectionHud"](view, state._section_action)
    state.shud.edit_button.click()
    assert state.edit_mode and state.shud.edit_button.property("active")
    filt = module["_DropFilter"](state)
    other = widgets.QWidget()
    other.setObjectName(view.objectName())
    event = gui.QKeyEvent(core.QEvent.KeyPress, core.Qt.Key_W, core.Qt.NoModifier)
    assert not filt.eventFilter(other, event)
    assert not filt.eventFilter(view, gui.QKeyEvent(core.QEvent.KeyPress, core.Qt.Key_W, core.Qt.ControlModifier))
    assert filt.eventFilter(view, event) and state._mode() == "zone"
    # The offscreen window has no desktop pointer. Supply the widget under it.
    from unittest.mock import patch
    handle = window.windowHandle()
    assert handle is not None
    for letter, expected in zip("ERTS", ("road", "edit", "stamp", "regen")):
        event = gui.QKeyEvent(core.QEvent.KeyPress, ord(letter), core.Qt.NoModifier)
        with patch.object(widgets.QApplication, "widgetAt", return_value=other):
            assert not filt.eventFilter(handle, event)
        with patch.object(widgets.QApplication, "widgetAt", return_value=view):
            override = gui.QKeyEvent(core.QEvent.ShortcutOverride, ord(letter), core.Qt.NoModifier)
            assert filt.eventFilter(handle, override) and override.isAccepted()
            assert filt.eventFilter(handle, event) and state._mode() == expected
            state.interrupted = True
            assert not filt.eventFilter(handle, event)
            state.interrupted = False
            assert not filt.eventFilter(handle, gui.QKeyEvent(core.QEvent.KeyPress, ord(letter), core.Qt.ShiftModifier))
    assert filt.eventFilter(view, gui.QKeyEvent(core.QEvent.KeyPress, core.Qt.Key_Escape, core.Qt.NoModifier))
    assert not state.edit_mode and not filt.eventFilter(view, event)
    # Check the actual HUD pieces after resize, including the icon-only switch.
    state.hud = module["HudOverlay"](view)
    state.hud.update(module["hud_model"]("inspect", {"v_hover": "Corner & Market <Shop>"}, "City1", version),
                     "<table><tr><td>Residential</td><td>179</td></tr></table>")
    state.shud.update("plan", module["plan_hud_state"]())
    window.resize(1536, 900)
    window.setAttribute(core.Qt.WA_DontShowOnScreen)
    window.show()
    view.installEventFilter(filt)
    for width, height in [(1536, 900), (740, 640), (1280, 720)]:
        view.resize(width, height)
        app.processEvents()
        assert view.rect().contains(state.shud.switch.geometry()), state.shud.switch.geometry()
        assert all(b.toolTip() and not b.icon().isNull() for b in state.shud.switch_buttons.values())
        assert all(bool(b.text()) == (width >= 1100) for b in state.shud.switch_buttons.values())
        assert not state.shud.switch.geometry().intersects(state.hud.rail.geometry())
        assert not state.hud.rail.geometry().intersects(state.hud.card.geometry())
        assert "&lt;Shop&gt;" in state.hud.card_values.text()
        assert not view.grab().isNull()
    view.removeEventFilter(filt)
    assert "X in Edit Mode" in module["atmo_hud_state"]([dict(id="A", kind="fog", strength=1)],"A")["status"]
    state.hud.close()
    state.shud.close()
    window.close()
    print("OK Qt edit button, viewport isolation, modified keys and Esc")
