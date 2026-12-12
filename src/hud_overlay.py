
# ---- 1.35 HUD overlay (src/hud_overlay.py): the Interactive Mode's heads-up display, drawn by Qt on the Scene Viewer instead of
# Houdini's native HUD table. Appended to the ViewerStateModule section, so it uses its imports and hud_model. Pieces, all children
# of the viewer's drawable (RE_WindowDrawable): the header (logo, node, version, the current tool), the tool rail (a button per
# tool, a click switches the tool), the current tool's card (hints, live values, authored counter), the Districts legend and the
# key bar along the bottom. Only the rail, the card's "i" button and the legend's header button take the mouse; the rest lets it
# through to the viewport. CityState owns one while the state runs (and falls back to the native HUD without Qt or a drawable).
ICONS = {key: key for key in PLAN_RAIL}
ICONS.update(emitter="atmosphere", veg="vegetation", kz="keyzones", traffic="traffic", crowds="crowds")
ACCENT = "#60efd3"
HUD_CSS = """
QFrame#hud {
    background-color: rgba(19, 26, 33, 232);
    border: 1px solid rgba(183, 212, 222, 108); border-radius: 11px;
}
QLabel, QPushButton, QLineEdit, QComboBox {
    color: #f0f5f7; font-family: "Segoe UI"; font-size: 13px;
}
QLabel { background: transparent; border: none; }
QLabel#dim { color: #aec1ca; font-size: 12px; }
QLabel#chip { color: #d2e0e6; background: rgba(195,221,234,22); border-radius: 4px; padding: 1px 5px; font-size: 11px; }
QLabel#badge { color: %(a)s; background: rgba(96,239,211,22); border-radius: 6px; padding: 4px 9px; font-weight: bold; }
QLabel#sectionTitle { color: #f5f9fb; font-size: 16px; font-weight: 600; }
QFrame#divider { background-color: rgba(201,223,235,56); border: none; }
QPushButton { background-color: rgba(193,215,225,15); border: 1px solid rgba(202,221,232,70);
    border-radius: 6px; padding: 4px 9px; }
QPushButton#tool { text-align: left; border: 1px solid transparent; background: transparent; padding: 0px; }
QPushButton#seg { padding: 5px 10px; }
QPushButton#nav { border: 1px solid transparent; background: transparent; padding: 6px 12px; font-size: 14px; }
QPushButton#mini { font-size: 12px; padding: 2px 5px; border-radius: 5px; }
QPushButton#small { border-radius: 9px; padding: 0px; font-size: 11px; }
QPushButton#cell { padding: 2px; font-size: 12px; }
QPushButton:hover, QPushButton#tool:hover, QPushButton#nav:hover { background: rgba(119,219,211,38); border-color: rgba(129,236,214,120); }
QPushButton[active="true"], QPushButton#nav[active="true"], QPushButton#seg[active="true"], QPushButton#mini[active="true"] {
    color: #092322; background: %(a)s; border-color: %(a)s; font-weight: 600;
}
QPushButton#tool[active="true"], QPushButton#cell[ticked="true"], QPushButton#network[active="true"] {
    color: %(a)s; background: rgba(69,211,189,38); border: 1px solid %(a)s;
}
QPushButton#tool[active="true"] QLabel { color: %(a)s; }
QPushButton:disabled, QPushButton#cell:disabled, QPushButton#seg:disabled { color: #7e909b; }
QFrame#row { background: rgba(179,206,216,12); border: 1px solid rgba(179,206,216,42); border-radius: 7px; }
QFrame#row[open="true"] { border-color: rgba(96,239,211,148); }
QLineEdit, QComboBox { background: #151e25; border: 1px solid #495961; border-radius: 5px; padding: 3px; }
QLineEdit:focus, QComboBox:focus { border-color: %(a)s; }
""" % {"a": ACCENT}


def hud_icon(name, color="#eff5f6"):
    """Small line drawings in a 24-unit square. No glyph font or external images."""
    pix = QtGui.QPixmap(48, 48)
    pix.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pix)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.scale(2., 2.)
    pen = QtGui.QPen(QtGui.QColor(color))
    pen.setWidthF(1.55)
    pen.setJoinStyle(QtCore.Qt.RoundJoin)
    pen.setCapStyle(QtCore.Qt.RoundCap)
    p.setPen(pen)

    def line(*coords):
        p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x,y) for x,y in zip(coords[::2], coords[1::2])]))

    def circle(x,y,r):
        p.drawEllipse(QtCore.QPointF(x,y), r, r)

    if name == "plan":
        line(2,5,9,2,15,5,22,2,22,19,15,22,9,19,2,22,2,5)
        line(9,2,9,19)
        line(15,5,15,22)
    elif name == "keyzones":
        line(2,7,12,2,22,7,12,12,2,7)
        for y in (12,17):
            line(2,y,12,y+5,22,y)
    elif name == "vegetation":
        curve = QtGui.QPainterPath(QtCore.QPointF(5,19))
        curve.cubicTo(-1,5,13,6,21,2)
        curve.cubicTo(21,15,15,23,5,19)
        p.drawPath(curve)
        line(2,22,15,10)
    elif name == "atmosphere":
        curve = QtGui.QPainterPath(QtCore.QPointF(6,19))
        curve.cubicTo(0,19,0,11,5,10)
        curve.cubicTo(6,1,18,2,18,10)
        curve.cubicTo(24,10,24,19,18,19)
        curve.closeSubpath()
        p.drawPath(curve)
    elif name == "traffic":
        line(3,17,3,12,6,5,18,5,21,12,21,17,3,17)
        line(2,10,22,10)
        for x in (5,17):
            line(x,14,x+2,14)
            line(x,18,x,20)
    elif name == "crowds":
        circle(12,7,3)
        line(6,20,6,17,7,14,10,13,14,13,17,14,18,17,18,20)
        for x,d in ((4,1),(20,-1)):
            circle(x,9,2)
            line(x+d,14,x-d,15,x-2*d,17,x-2*d,20)
    elif name == "skyline":
        for x,y in ((2,15),(6,7),(10,2),(14,10),(18,5),(22,14)):
            line(x,22,x,y)
        line(1,22,23,22)
    elif name == "clock":
        circle(12,12,9)
        line(12,6,12,12,16,14)
    elif name == "motion":
        circle(15,4,2)
        line(5,11,9,8,13,8,16,12,20,12)
        line(13,8,10,14,15,17,16,22)
        line(10,14,8,19,4,21)
    elif name == "zones":
        line(2,7,12,2,22,7,22,17,12,22,2,17,2,7,12,12,22,7)
        line(12,12,12,22)
    elif name == "inspect":
        circle(10,10,7)
        line(15,15,22,22)
    elif name == "zone":
        p.drawRoundedRect(QtCore.QRectF(3,3,18,18),2,2)
        for i in (9,15):
            line(i,3,i,21)
            line(3,i,21,i)
    elif name == "district":
        line(3,4,12,2,21,5,21,19,13,22,3,18,3,4)
        line(12,2,10,13,13,22)
        line(10,13,21,10)
    elif name == "density":
        for x in (5,12,19):
            for y in (5,12,19):
                circle(x,y,1 if x<12 else 1.8)
    elif name == "road":
        line(3,21,8,3)
        line(21,21,16,3)
        for y in (3,10,17):
            line(12,y,12,y+3)
    elif name == "height":
        line(3,21,21,21)
        line(12,17,12,3)
        line(6,9,12,3,18,9)
    elif name == "edit":
        line(3,21,3,8,13,3,13,21,3,21)
        line(13,11,21,11,21,21,13,21)
        for y in (10,14,18):
            line(7,y,9,y)
    elif name == "override":
        line(3,21,4,16,17,3,21,7,8,20,3,21)
        line(14,6,18,10)
    elif name == "stamp":
        line(3,18,3,14,9,12,9,10,8,6,10,3,14,3,16,6,15,10,15,12,21,14,21,18,3,18)
        line(5,21,19,21)
    elif name == "lock":
        p.drawRoundedRect(QtCore.QRectF(4,10,16,12),2,2)
        line(7,10,7,6,9,3,15,3,17,6,17,10)
        line(12,14,12,17)
    elif name == "demolish":
        line(3,6,21,6)
        line(6,6,7,21,17,21,18,6)
        line(9,6,9,3,15,3,15,6)
        for x in (10,14):
            line(x,10,x,17)
    elif name == "regen":
        p.drawArc(QtCore.QRectF(3,3,18,18),40*16,285*16)
        line(13,5,20,6,20,0)
    elif name == "rail":
        for x in (7,17):
            line(x,2,x,22)
        for y in (5,10,15,20):
            line(3,y,21,y)
    p.end()
    pix.setDevicePixelRatio(2.)
    return pix


def hud_divider(layout, vertical=False):
    rule = QtWidgets.QFrame()
    rule.setObjectName("divider")
    if vertical:
        rule.setFixedWidth(1)
    else:
        rule.setFixedHeight(1)
    layout.addWidget(rule)


def hud_brand(parent):
    brand = QtWidgets.QFrame(parent)
    brand.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
    brand.setStyleSheet(HUD_CSS)
    row = QtWidgets.QHBoxLayout(brand)
    row.setContentsMargins(0,0,0,0)
    mark = QtWidgets.QLabel()
    mark.setPixmap(hud_icon("skyline"))
    row.addWidget(mark)
    title = QtWidgets.QLabel("Metropolaris Interactive")
    title.setStyleSheet("font-size: 18px; font-weight: 600;")
    row.addWidget(title)
    brand.adjustSize()
    return brand



def hud_drawable(viewer):
    """The viewer's drawable (the QOpenGLWidget RE_WindowDrawable) under the centre of its pane, or None."""
    if not hasattr(viewer, "qtScreenGeometry"):  # a stand-in viewer (tests, hython): no pane, the native HUD stays
        return None
    pane = viewer.qtScreenGeometry()
    widget = QtWidgets.QApplication.widgetAt(pane.center())
    while widget is not None and widget.objectName() != "RE_WindowDrawable":
        widget = widget.parentWidget()
    return widget


def widget_alive(widget):
    try:
        widget.objectName()
        return True
    except (RuntimeError, AttributeError):  # deleted with its pane, or never made
        return False


if QtCore is not None:
    class HudOverlay(object):
        """The HUD pieces on `parent` (any widget; the viewer's drawable in Houdini). `on_pick(mode)` is called when a rail button
        is clicked. update(model, legend_html) redraws from hud_model; layout() places the pieces in the parent's corners."""

        def __init__(self, parent, on_pick=None):
            self.parent, self.on_pick, self.model, self.legend_html = parent, on_pick, None, None
            self.shown, self.compact, self.legend_open = True, False, True
            QW = QtWidgets
            self.head = self._frame()
            self.logo, self.title, self.sub, self.badge = QW.QLabel("M"), QW.QLabel("METROPOLARIS"), QW.QLabel(""), QW.QLabel("")
            self.logo.setPixmap(hud_icon("skyline"))
            self.sub.setObjectName("dim")
            self.badge.setObjectName("badge")
            self.title.setStyleSheet("font-weight: bold; letter-spacing: 1px;")
            col = QW.QVBoxLayout()
            col.setSpacing(0)
            col.addWidget(self.title)
            col.addWidget(self.sub)
            row = QW.QHBoxLayout(self.head)
            row.setContentsMargins(8, 6, 10, 6)
            row.addWidget(self.logo)
            row.addLayout(col)
            row.addSpacing(10)
            row.addWidget(self.badge)
            self.rail = self._frame(mouse=True)
            lay = QW.QVBoxLayout(self.rail)
            lay.setContentsMargins(5, 5, 5, 5)
            lay.setSpacing(1)
            self.buttons, self.glyphs = {}, {}
            for mode in PLAN_RAIL:
                button = QW.QPushButton(self.rail)
                button.setObjectName("tool")
                button.setFocusPolicy(QtCore.Qt.NoFocus)  # keys stay with the viewport
                button.setCursor(QtCore.Qt.PointingHandCursor)
                inner = QW.QHBoxLayout(button)
                inner.setContentsMargins(4, 0, 4, 0)
                glyph, name, key = QW.QLabel(), QW.QLabel(RAIL_LABELS[mode]), QW.QLabel(KEYS[mode].upper())
                glyph.setFixedSize(18,18)
                glyph.setScaledContents(True)
                self.glyphs[mode] = glyph
                key.setObjectName("chip")
                for w in (glyph, name, key):
                    w.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)  # the click goes to the button under them
                inner.addWidget(glyph)
                inner.addWidget(name, 1)
                inner.addWidget(key)
                button.setFixedSize(174, 29)
                button.setAccessibleName(RAIL_LABELS[mode])
                button.clicked.connect(lambda checked=False, md=mode: self.pick(md))
                lay.addWidget(button)
                self.buttons[mode] = button
            self.card = self._frame()
            self.card_title, self.card_hints, self.card_values, self.card_foot = (QW.QLabel(), QW.QLabel(), QW.QLabel(), QW.QLabel())
            self.card_title.setObjectName("sectionTitle")
            self.card_foot.setObjectName("dim")
            for w in (self.card_hints, self.card_values):
                w.setTextFormat(QtCore.Qt.RichText)
            cl = QW.QVBoxLayout(self.card)
            cl.setContentsMargins(10, 8, 30, 8)
            cl.setSpacing(4)
            for w in (self.card_title, self.card_hints, self.card_values, self.card_foot):
                cl.addWidget(w)
            self.info = self._small("i", "Show or hide the key hints of the tool")
            self.info.clicked.connect(self.toggle_compact)
            self.legend = self._frame()
            self.legend_body = QW.QLabel()
            self.legend_body.setTextFormat(QtCore.Qt.RichText)
            ll = QW.QVBoxLayout(self.legend)
            ll.setContentsMargins(8, 22, 8, 6)
            ll.addWidget(self.legend_body)
            self.legend_head = QW.QLabel("DISTRICTS", self.legend)
            self.legend_head.setObjectName("dim")
            self.legend_head.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
            self.legend_head.move(10, 5)
            self.legend_btn = self._small("-", "Fold the Districts legend")
            self.legend_btn.clicked.connect(self.toggle_legend)
            self.bar = self._frame()
            bl = QW.QHBoxLayout(self.bar)
            bl.setContentsMargins(8, 4, 8, 4)
            bl.setSpacing(10)
            self.chips = {}
            for mode in PLAN_RAIL:
                chip = QW.QLabel("<b>%s</b> %s" % (KEYS[mode].upper(), RAIL_LABELS[mode]))
                chip.setTextFormat(QtCore.Qt.RichText)
                bl.addWidget(chip)
                self.chips[mode] = chip
            self.pieces = [self.head, self.rail, self.card, self.legend, self.bar, self.info, self.legend_btn]
            for w in (self.head, self.rail, self.card, self.legend, self.bar):
                w.setStyleSheet(HUD_CSS)
            self.show(True)

        def _frame(self, mouse=False):
            frame = QtWidgets.QFrame(self.parent)
            frame.setObjectName("hud")
            if not mouse:
                frame.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
            return frame

        def _small(self, text, tip):
            button = QtWidgets.QPushButton(text, self.parent)
            button.setObjectName("small")
            button.setStyleSheet(HUD_CSS)
            button.setFixedSize(18, 18)
            button.setToolTip(tip)
            button.setFocusPolicy(QtCore.Qt.NoFocus)
            return button

        def pick(self, mode):
            if self.on_pick is not None:
                self.on_pick(mode)

        def alive(self):
            return widget_alive(self.head) and widget_alive(self.parent)

        def show(self, on):
            self.shown = bool(on)
            for w in self.pieces:
                has_legend = bool(self.legend_html) or w not in (self.legend, self.legend_btn)  # no legend before the first build
                w.setVisible(self.shown and has_legend)
            if self.shown:
                self.layout()

        def toggle(self):
            self.show(not self.shown)

        def toggle_compact(self):
            self.compact = not self.compact
            self.update(self.model, self.legend_html, force=True)

        def toggle_legend(self):
            self.legend_open = not self.legend_open
            self.update(self.model, self.legend_html, force=True)

        def update(self, model, legend_html="", force=False):
            """Redraw from a hud_model dict and the legend's HTML ('' hides the legend)."""
            if model is None or (not force and model == self.model and legend_html == self.legend_html):
                return
            self.model, self.legend_html = model, legend_html
            head, card = model["header"], model["card"]
            self.sub.setText("%s  \u00b7  %s" % (head["node"], head["version"]) if head["version"] else head["node"])
            self.badge.setText(head["tool"])
            for r in model["rail"]:
                button = self.buttons[r["mode"]]
                if button.property("active") != r["active"]:
                    self.glyphs[r["mode"]].setPixmap(hud_icon(ICONS[r["mode"]], ACCENT if r["active"] else "#e7eff1"))
                    button.setProperty("active", r["active"])
                    button.style().unpolish(button)
                    button.style().polish(button)
                self.chips[r["mode"]].setStyleSheet("color: %s;" % (ACCENT if r["active"] else "#cfd3da"))
            self.card_title.setText(card["title"])
            hints = "".join("<tr><td>%s&nbsp;&nbsp;</td><td align='right'><span style='color:%s'>%s</span></td></tr>" % (a, ACCENT, b)
                            for a, b in card["hints"])
            self.card_hints.setText("<table cellspacing='1'>%s</table>" % hints)
            self.card_hints.setVisible(not self.compact)
            values = "".join("<tr><td style='color:#aec1ca'>%s&nbsp;&nbsp;</td><td>%s</td></tr>" % (a, b) for a, b in card["values"])
            self.card_values.setText("<table cellspacing='1'>%s</table>" % values if values else "")
            self.card_values.setVisible(bool(values))
            self.card_foot.setText(card["footer"])
            self.legend_body.setText(legend_html if self.legend_open else "")
            self.legend_body.setVisible(self.legend_open)
            self.legend_btn.setText("-" if self.legend_open else "+")
            self.show(self.shown)

        def layout(self):
            """Place the pieces: header top left, the rail under it, the card beside the rail, the legend bottom left above the key
            bar, the key bar bottom centre (dropped when the viewport is too narrow for it)."""
            W, H = self.parent.width(), self.parent.height()
            row_h = min(29, max(20, (H-164)//len(self.buttons)-1))
            for button in self.buttons.values():
                if button.height() != row_h:
                    button.setFixedHeight(row_h)
            for w in (self.head, self.rail, self.card, self.legend, self.bar):
                w.layout().activate()
                w.adjustSize()
            self.head.move(14, 10)
            self.rail.move(14, max(118, self.head.y() + self.head.height() + 8))
            self.card.move(max(self.rail.geometry().right()+10, W-self.card.width()-14), self.rail.y())
            self.info.move(self.card.x() + self.card.width() - 24, self.card.y() + 6)
            low = H - 30  # the viewer's own help line sits at the bottom
            self.bar.move(max(12, (W - self.bar.width()) // 2), low - self.bar.height())
            self.bar.setVisible(self.shown and self.bar.width() <= W - 24)
            legend_y = low - (self.bar.height() + 8 if self.bar.isVisible() else 0) - self.legend.height()
            self.legend.move(14 if legend_y > self.rail.geometry().bottom()+6 else self.rail.geometry().right()+10, legend_y)
            self.legend_btn.move(self.legend.x() + self.legend.width() - 24, self.legend.y() + 4)

        def close(self):
            for w in self.pieces:
                if widget_alive(w):
                    w.hide()
                    w.deleteLater()
