
# ---- 1.35 HUD overlay (src/hud_overlay.py): the Interactive Mode's heads-up display, drawn by Qt on the Scene Viewer instead of
# Houdini's native HUD table. Appended to the ViewerStateModule section, so it uses its imports and hud_model. Pieces, all children
# of the viewer's drawable (RE_WindowDrawable): the header (logo, node, version, the current tool), the tool rail (a button per
# tool, a click switches the tool), the current tool's card (hints, live values, authored counter), the Districts legend and the
# selection actions along the bottom. Only the rail, the card's "i" button and the legend's header button take the mouse; the rest lets it
# through to the viewport. CityState owns one while the state runs (and falls back to the native HUD without Qt or a drawable).
ICONS = {key: key for key in PLAN_RAIL}
ICONS.update(emitter="atmosphere", veg="vegetation", kz="keyzones", traffic="traffic", crowds="crowds")
ACCENT = "#ffb543"
HUD_CSS = """
QFrame#hud {
    background: qlineargradient(x1:0,y1:0,x2:0.7,y2:1,stop:0 rgba(36,23,13,241),stop:0.52 rgba(14,11,8,235),stop:1 rgba(26,18,10,230));
    border: 1px solid #c68a42; border-radius: 10px;
}
QLabel, QPushButton, QLineEdit, QComboBox {
    color: #fff0d4; font-family: "Segoe UI"; font-size: 13px;
}
QLabel { background: transparent; border: none; }
QLabel#dim { color: #e1c69d; font-size: 12px; }
QLabel#chip { color: #ffe3ac; background: rgba(255,164,49,22); border: 1px solid rgba(255,170,56,74);
    border-radius: 4px; padding: 1px 6px; font-size: 12px; }
QLabel#badge { color: #ffe2a7; background: rgba(255,154,30,32); border: 1px solid #c88428;
    border-radius: 5px; padding: 4px 10px; font-weight: 600; text-transform: uppercase; }
QLabel#sectionTitle { color: #ffe2a7; font-size: 16px; font-weight: 600; }
QFrame#divider { background-color: rgba(255,182,75,103); border: none; }
QPushButton { background-color: rgba(255,190,104,14); border: 1px solid rgba(245,180,93,87);
    border-radius: 5px; padding: 4px 9px; }
QPushButton#tool { text-align: left; border: 1px solid transparent; border-bottom-color: rgba(252,193,107,31); background: transparent; padding: 0px; }
QPushButton#seg { padding: 5px 10px; }
QPushButton#nav { border: 1px solid transparent; background: transparent; padding: 7px 10px; font-size: 14px; }
QPushButton#mini { font-size: 12px; padding: 2px 5px; border-radius: 5px; }
QPushButton#small { color: #ffca70; border: 1px solid #d99b45; background: #251907; border-radius: 9px; padding: 0px; font-size: 11px; }
QPushButton#cell { padding: 2px; font-size: 12px; }
QPushButton:hover, QPushButton#tool:hover, QPushButton#nav:hover { background: rgba(255,171,51,38); border-color: #c58635; }
QPushButton[active="true"], QPushButton#nav[active="true"], QPushButton#seg[active="true"], QPushButton#mini[active="true"] {
    color: #211104; border-color: #ffd686; font-weight: 600;
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 #ffda8a,stop:0.48 #ffb442,stop:1 #e59935);
}
QPushButton#tool[active="true"], QPushButton#cell[ticked="true"], QPushButton#network[active="true"] {
    color: %(a)s; background: rgba(255,156,28,35); border: 1px solid %(a)s;
}
QPushButton#tool[active="true"] QLabel { color: %(a)s; }
QPushButton:disabled, QPushButton#cell:disabled, QPushButton#seg:disabled { color: #b3a184; }
QFrame#row { background: rgba(240,187,106,13); border: 1px solid rgba(255,182,75,51); border-radius: 6px; }
QFrame#row[open="true"] { border-color: #b2782d; }
QLineEdit, QComboBox { background: #21190f; border: 1px solid #75552c; border-radius: 4px; padding: 3px; }
QLineEdit:focus, QComboBox:focus { border-color: %(a)s; }
""" % {"a": ACCENT}


if QtCore is not None:
    class HudFrame(QtWidgets.QFrame):
        """Paint the drafting grid on the HUD itself, without extra viewport widgets."""
        def paintEvent(self, event):
            super().paintEvent(event)
            w, h = self.width(), self.height()
            if h < 80:
                return
            p = QtGui.QPainter(self)
            try:
                p.setPen(QtGui.QColor(255, 183, 73, 11))
                for x in range(w-12, 8, -20):
                    p.drawLine(x, 8, x, h-8)
                for y in range(11, h-8, 20):
                    p.drawLine(8, y, w-8, y)
                p.setPen(QtGui.QColor(255, 181, 67, 182))
                for x in (7, w-8):
                    for y in (7, h-8):
                        p.drawLine(x-3, y, x+3, y)
                        p.drawLine(x, y-3, x, y+3)
            finally:
                p.end()


def hud_icon(name, color="#ffd585"):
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
    elif name == "lookdev":  # 1.59: a street lamp
        line(7,22,7,4,16,4,16,7)
        line(12,11,16,7,20,11,12,11)
        line(16,13,16,15)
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
    brand = HudFrame(parent)
    brand.setObjectName("hud")
    brand.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
    brand.setStyleSheet(HUD_CSS)
    row = QtWidgets.QHBoxLayout(brand)
    row.setContentsMargins(10,5,12,5)
    mark = QtWidgets.QLabel()
    mark.setPixmap(hud_icon("skyline", ACCENT))
    row.addWidget(mark)
    title = QtWidgets.QLabel("METROPOLARIS")
    title.setStyleSheet("font-size: 15px; font-weight: 600; letter-spacing: 2px;")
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
            self.logo.setPixmap(hud_icon("skyline", ACCENT))
            self.sub.setObjectName("dim")
            self.badge.setObjectName("badge")
            self.title.setStyleSheet("font-weight: bold; font-size: 15px; letter-spacing: 2px;")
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
            lay.setContentsMargins(8, 10, 8, 10)
            lay.setSpacing(1)
            self.buttons, self.glyphs = {}, {}
            for mode in PLAN_RAIL:
                button = QW.QPushButton(self.rail)
                button.setObjectName("tool")
                button.setFocusPolicy(QtCore.Qt.NoFocus)  # keys stay with the viewport
                button.setCursor(QtCore.Qt.PointingHandCursor)
                inner = QW.QHBoxLayout(button)
                inner.setContentsMargins(9, 0, 7, 0)
                inner.setSpacing(10)
                glyph, name, key = QW.QLabel(), QW.QLabel(RAIL_LABELS[mode].upper()), QW.QLabel(KEYS[mode])
                glyph.setFixedSize(18,18)
                glyph.setScaledContents(True)
                self.glyphs[mode] = glyph
                key.setObjectName("chip")
                key.setAlignment(QtCore.Qt.AlignCenter)
                key.setFixedSize(29, 21)
                for w in (glyph, name, key):
                    w.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)  # the click goes to the button under them
                inner.addWidget(glyph)
                inner.addWidget(name, 1)
                inner.addWidget(key, 0, QtCore.Qt.AlignVCenter)
                button.setFixedSize(216, 29)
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
                w.setWordWrap(True)
            cl = QW.QVBoxLayout(self.card)
            cl.setContentsMargins(16, 10, 32, 12)
            cl.setSpacing(4)
            for w in (self.card_title, self.card_hints, self.card_values, self.card_foot):
                cl.addWidget(w)
                if w is self.card_title:
                    hud_divider(cl)
            self.info = self._small("i", "Show or hide the key hints of the tool")
            self.info.clicked.connect(self.toggle_compact)
            self.legend = self._frame()
            self.legend_body = QW.QLabel()
            self.legend_body.setTextFormat(QtCore.Qt.RichText)
            ll = QW.QVBoxLayout(self.legend)
            ll.setContentsMargins(12, 27, 12, 10)
            ll.addWidget(self.legend_body)
            self.legend_head = QW.QLabel("DISTRICTS", self.legend)
            self.legend_head.setObjectName("dim")
            self.legend_head.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
            self.legend_head.move(16, 6)
            self.legend_head.setStyleSheet("font-weight: bold; letter-spacing: 1px; color: #ffda94;")
            self.legend_head.adjustSize()
            self.legend_btn = self._small("-", "Fold the Districts legend")
            self.legend_btn.clicked.connect(self.toggle_legend)
            self.bar = self._frame(mouse=True)
            bl = QW.QGridLayout(self.bar)
            bl.setContentsMargins(10,7,10,7)
            bl.setSpacing(5)
            self.count = QW.QLabel()
            self.count.setObjectName("sectionTitle")
            self.actions = {}
            for key, title in (("properties","Properties"),("copy","Copy"),("paste","Paste"),
                               ("lock","Lock"),("random","Randomize"),("replace","Replace"),
                               ("delete","Delete"),("reset","Reset"),("clear","×")):
                b = QW.QPushButton(title)
                b.setFocusPolicy(QtCore.Qt.NoFocus)
                b.setCursor(QtCore.Qt.PointingHandCursor)
                b.clicked.connect(lambda checked=False,k=key:self.pick("action/"+k))
                self.actions[key] = b
            self.actions["clear"].setToolTip("Clear selection")
            self.actions["copy"].setToolTip("Copy height, family and style from one building")
            self.actions["reset"].setToolTip("Restore selected buildings and remove local edits")
            self.columns = None
            self.card_foot.setWordWrap(True)
            self.pieces = [self.head, self.rail, self.card, self.legend, self.bar, self.info, self.legend_btn]
            for w in (self.head, self.rail, self.card, self.legend, self.bar):
                w.setStyleSheet(HUD_CSS)
            self.show(True)

        def _frame(self, mouse=False):
            frame = HudFrame(self.parent)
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
                    self.glyphs[r["mode"]].setPixmap(hud_icon(ICONS[r["mode"]], ACCENT if r["active"] else "#ffd585"))
                    button.setProperty("active", r["active"])
                    button.style().unpolish(button)
                    button.style().polish(button)
            count = model.get("selection",0)
            self.count.setText("%d selected" % count)
            self.actions["lock"].setText("Unlock" if model.get("locked") else "Lock")
            self.actions["copy"].setEnabled(count==1)
            self.actions["paste"].setEnabled(bool(model.get("copied")))
            self.card_title.setText(card["title"].upper())
            from html import escape
            hints = "".join("<tr><td>%s&nbsp;&nbsp;</td><td align='right'><span style='color:%s'>%s</span></td></tr>" % (escape(str(a)), ACCENT, escape(str(b)))
                            for a, b in card["hints"])
            self.card_hints.setText("<table width='100%%' cellspacing='2'>%s</table>" % hints)
            self.card_hints.setVisible(not self.compact)
            def wrap_id(text):
                # Long lot IDs have no spaces. Let Qt wrap them within the available column.
                import re
                return escape(re.sub(r"([^\s]{15})(?=\S)", r"\1"+chr(8203), str(text)))
            values = "".join("<tr><td style='color:#e1c69d'>%s&nbsp;&nbsp;</td><td>%s</td></tr>" % (escape(str(a)), wrap_id(b)) for a, b in card["values"])
            self.card_values.setText("<table width='100%%' cellspacing='2'>%s</table>" % values if values else "")
            self.card_values.setVisible(bool(values))
            self.card_foot.setText(card["footer"])
            self.legend_body.setText(legend_html if self.legend_open else "")
            self.legend_body.setVisible(self.legend_open)
            self.legend_btn.setText("-" if self.legend_open else "+")
            self.show(self.shown)

        def layout(self):
            """Place the pieces: header top left, the rail under it, the card beside the rail, the legend bottom left above the key
            bar, selection actions centred at the bottom."""
            W, H = self.parent.width(), self.parent.height()
            row_h = min(35, max(19, (H-185)//len(self.buttons)-1))
            width = min(330,max(190,W-self.rail.sizeHint().width()-52))
            self.card.setFixedWidth(width)
            for label in (self.card_values, self.card_hints, self.card_foot):
                label.setFixedWidth(width-54)
                label.setToolTip(label.text())
                label.setMinimumHeight(max(0,label.heightForWidth(width-54)))
            cols = 10 if W>=1050 else 5 if W>=560 else 3
            if self.columns != cols:
                self.columns = cols
                bl = self.bar.layout()
                while bl.count():
                    bl.takeAt(0)
                for i, item in enumerate([self.count]+list(self.actions.values())):
                    bl.addWidget(item,i//cols,i%cols)
            for button in self.buttons.values():
                if button.height() != row_h:
                    button.setFixedHeight(row_h)
            for w in (self.head, self.rail, self.card, self.legend, self.bar):
                w.layout().activate()
                w.adjustSize()
            self.head.move(14, 10)
            self.rail.move(14, max(122, self.head.y() + self.head.height() + 8))
            self.card.move(max(self.rail.geometry().right()+10, W-self.card.width()-14), self.rail.y())
            self.info.move(self.card.x() + self.card.width() - 24, self.card.y() + 6)
            low = H - 30  # the viewer's own help line sits at the bottom
            self.bar.move(max(12, (W - self.bar.width()) // 2), low - self.bar.height())
            self.bar.setVisible(self.shown and bool((self.model or {}).get("selection")))
            self.card.setVisible(self.shown and self.card.geometry().bottom() < (self.bar.y() if self.bar.isVisible() else low)
                                 and self.card.geometry().right() < W)
            self.info.setVisible(not self.card.isHidden())
            legend_y = low - (self.bar.height() + 8 if self.bar.isVisible() else 0) - self.legend.height()
            self.legend.move(self.rail.geometry().right()+12 if W > self.rail.width()+self.legend.width()+46 else 14, legend_y)
            room = not self.legend.geometry().intersects(self.rail.geometry()) and not self.legend.geometry().intersects(self.card.geometry())
            for w in self.legend, self.legend_btn:
                w.setVisible(self.shown and bool(self.legend_html) and room)
            self.legend_head.adjustSize()
            self.legend_btn.move(self.legend.x() + self.legend.width() - 24, self.legend.y() + 4)

        def close(self):
            for w in self.pieces:
                if widget_alive(w):
                    w.hide()
                    w.deleteLater()
