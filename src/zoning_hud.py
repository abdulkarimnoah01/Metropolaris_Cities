"""Parcel zoning workspace, appended to the interactive Solaris viewer state."""
import math
import zlib
from collections import Counter, defaultdict


class ParcelSelection:
    """No Houdini writes. A selection is a set of parcel IDs, never arbitrary screen pixels."""

    def __init__(self, module, ix):
        self.m, self.ix = module, ix
        self.data = ix["parcels"]
        self.ids = list(self.data)
        self.owner, self.groups, self.rows = {}, defaultdict(set), {}
        self.buckets, self.area, self.bounds, self.links = defaultdict(set), {}, {}, defaultdict(set)
        centers = []
        for key, rec in self.data.items():
            ring = rec["ring"]
            x, z = zip(*ring)
            self.area[key] = abs(module._area(ring))
            self.bounds[key] = min(x), min(z), max(x), max(z)
            center = sum(x)/len(x), sum(z)/len(z)
            centers.append(center if module._in_poly(center, ring) else rec["c"])
            self.groups[rec["block"]].add(key)
            for i in rec["ids"]:
                self.owner[i] = key
            self.rows[key] = [ix["row"][i] for i in rec["ids"] if i in ix["row"] and not ix["gone"][ix["row"][i]]]
            for bucket in self.cells(self.bounds[key]):
                self.buckets[bucket].add(key)
        self.xy = np.array(centers, float).reshape(-1, 2)
        self.roll = np.array([zlib.crc32(k.encode()) / 4294967296. for k in self.ids])
        self.valid = {k for k in self.ids if not self.data[k]["locked"]}

    @staticmethod
    def cells(bounds):
        x, z, r, b = [math.floor(v/64) for v in bounds]
        return ((i, j) for i in range(x, r+1) for j in range(z, b+1))

    def at(self, p):
        for k in sorted(self.buckets.get((math.floor(p[0]/64), math.floor(p[1]/64)), ())):
            if self.m._in_poly(p, self.data[k]["ring"]):
                return k

    def inside(self, ring):
        if len(ring) < 3:
            return set()
        return {self.ids[i] for i in np.flatnonzero(self.m._inside(ring, *self.xy.T))} & self.valid

    def brush(self, start, end, radius, softness):
        # Distance to the swept segment prevents holes even if the UI coalesces samples.
        a, d = np.asarray(start), np.subtract(end, start)
        dx, dz = (self.xy-a).T
        t = np.clip((dx*d[0]+dz*d[1])/max(1e-9, d.dot(d)), 0., 1.)
        dist = np.hypot(dx-t*d[0], dz-t*d[1])
        hit = {self.ids[i] for i in np.flatnonzero(dist <= radius*(1.-softness*self.roll))}
        return (hit | {self.at(end)}) & self.valid

    def neighbors(self, k):
        if k not in self.links:
            # Test edge proximity, including split edges at T junctions. Never jump a road.
            ring = self.data[k]["ring"]
            x, z, r, b = self.bounds[k]
            self.links[k] = set()
            near = set().union(*(self.buckets[cell] for cell in self.cells((x-4, z-4, r+4, b+4))))
            for j in (near & self.valid & self.groups[self.data[k]["block"]]) - {k}:
                other = self.data[j]["ring"]
                if any(self.m._seg_dist(p, line[i-1], q) < 3.5 for line, pts in ((ring, other), (other, ring))
                       for i, q in enumerate(line) for p in pts):
                    self.links[k].add(j)
        return self.links[k]

    def smart(self, k, tool):
        if k not in self.valid:
            return set()
        if tool == "Block":
            return self.groups[self.data[k]["block"]] & self.valid
        result = {k}
        if tool == "Connected":
            queue = [k]
            while queue:
                for j in self.neighbors(queue.pop()) - result:
                    if self.data[k]["zone"] == self.data[j]["zone"]:
                        result.add(j)
                        queue.append(j)
        return result

    @staticmethod
    def distribute(keys, weights):
        # Largest remainders give exact integer totals. Stable across undo and recooks.
        order = sorted(keys, key=lambda k: (zlib.crc32(("plan:"+k).encode()), k))
        total = sum(weights.values())
        if not total:
            return {}
        quotas = {k: v*len(order)/total for k, v in weights.items() if v}
        counts = {k: int(v) for k, v in quotas.items()}
        for k in sorted(quotas, key=lambda k: counts[k]-quotas[k])[:len(order)-sum(counts.values())]:
            counts[k] += 1
        return dict(zip(order, (k for k in counts for _ in range(counts[k]))))


if QtCore is not None:
    ZQ = QtCore.Qt
    ZW = QtWidgets
    ZCSS = HUD_CSS + """
    QFrame#zside {background: rgba(20,16,13,235);border: 1px solid #97682d;border-radius:10px;}
    QScrollArea, QWidget#zcontent {background:transparent;border:none;}
    QScrollBar:vertical {background:#20190f;width:6px;}
    QScrollBar::handle:vertical {background:#98682b;border-radius:3px;min-height:12px;}
    QLabel#section {color:#ffc56b;font-size:11px;font-weight:bold;letter-spacing:1px;padding-top:3px;}
    QPushButton {text-align:left; padding:5px 8px;min-height:16px;}
    QPushButton:checked {background:rgba(255,160,21,58);color:#ffe5b0;border:1px solid #ffb737;}
    QPushButton#apply {background:#ffb53d;color:#241605;font-weight:bold;text-align:center;}
    QPushButton:disabled {color:#95897a;}
    QSlider::groove:horizontal {height:4px;background:#57442c;border-radius:2px;}
    QSlider::sub-page:horizontal {background:#ee9f26;}
    QSlider::handle:horizontal {background:#ffbe58;width:12px;margin:-5px 0;border-radius:6px;}
    QSpinBox,QDoubleSpinBox,QComboBox,QLineEdit,QListWidget {color:#ffebc7;background:#28211a;padding:3px;border:1px solid #745633;}
    QComboBox QAbstractItemView {background:#28211a;color:#ffebc7;selection-background-color:#996524;}
    QCheckBox {color:#ffebc7;}
    """

    def zone_point(ev):
        q = ev.position() if hasattr(ev, "position") else ev.pos()
        return q.x(), q.y()


    class PlanningCanvas(ZW.QWidget):
        """A cached, orthographic drafting surface in the viewport. Does not move a shot camera."""
        def __init__(self, panel):
            super().__init__(panel.parent)
            self.panel, self.pan, self.zoom = panel, (0., 0.), 1.
            self.pix, self.drag = None, None
            self.setMouseTracking(True)
            self.setFocusPolicy(ZQ.NoFocus)
            self.setCursor(ZQ.CrossCursor)
            self.setAttribute(ZQ.WA_OpaquePaintEvent)

        def framing(self):
            w, h = self.width(), self.height()
            x, z, dx, dz = self.panel.extent
            self.squeeze = .74 if self.panel.view == 1 else 1.
            self.scale = max(.0001, self.zoom*min(max(100, w-505)/dx, max(100,h-235)/(dz*self.squeeze)))
            self.ox = w*.5-14 - x*self.scale+self.pan[0]
            self.oy = h*.5+38 - z*self.scale*self.squeeze+self.pan[1]

        def pt(self, p, elev=0):
            return QtCore.QPointF(self.ox+p[0]*self.scale, self.oy+(p[1]*self.squeeze-elev)*self.scale)

        def world(self, q):
            return ((q[0]-self.ox)/self.scale, (q[1]-self.oy)/self.scale/self.squeeze)

        def polygon(self, ring, dy=0.):
            return QtGui.QPolygonF([self.pt(p, dy) for p in ring])

        def reset(self):
            self.pix = None
            self.framing()
            self.update()

        def wheelEvent(self, ev):
            q = zone_point(ev)
            if ev.modifiers() & (ZQ.ShiftModifier | ZQ.ControlModifier):
                self.panel.adjust(ev.angleDelta().y(), bool(ev.modifiers() & ZQ.ControlModifier))
                return
            anchor = self.world(q)
            self.zoom = min(45., max(.35, self.zoom*(1.2 if ev.angleDelta().y()>0 else 1/1.2)))
            self.framing()
            after = self.pt(anchor)
            self.pan = self.pan[0]+q[0]-after.x(), self.pan[1]+q[1]-after.y()
            self.reset()

        def mousePressEvent(self, ev):
            q = zone_point(ev)
            if ev.button() == ZQ.MiddleButton:
                self.drag = q, self.pan
            elif ev.button() == ZQ.LeftButton:
                self.panel.mouse("start", self.world(q), ev.modifiers())

        def mouseMoveEvent(self, ev):
            q = zone_point(ev)
            if self.drag:
                a, p = self.drag
                self.pan = p[0]+q[0]-a[0], p[1]+q[1]-a[1]
                self.update()
            else:
                self.panel.mouse("drag" if ev.buttons() & ZQ.LeftButton else "hover", self.world(q), ev.modifiers())

        def mouseReleaseEvent(self, ev):
            if self.drag:
                self.drag = None
                self.reset()
            if ev.button() == ZQ.LeftButton:
                self.panel.mouse("end", self.world(zone_point(ev)), ev.modifiers())

        def background(self):
            h = self.panel
            self.framing()
            self.pix = QtGui.QPixmap(self.size())
            self.pix.fill(QtGui.QColor("#171b1f" if h.view else "#112332"))
            p = QtGui.QPainter(self.pix)
            try:
                p.setPen(QtGui.QColor(188,218,247,15))
                step = max(18, int(self.scale*50))
                for i in range(int(self.ox)%step, self.width(), step):
                    p.drawLine(i,0,i,self.height())
                for i in range(int(self.oy)%step, self.height(), step):
                    p.drawLine(0,i,self.width(),i)
                p.setRenderHint(QtGui.QPainter.Antialiasing)
                for ring in h.ix.get("water", []):
                    p.setBrush(QtGui.QColor("#194664"))
                    p.drawPolygon(self.polygon(ring))
                if h.flags["Roads"]:
                    for _, line, width, *_ in h.ix["roads"]:
                        path = self.polygon(line)
                        p.setPen(QtGui.QPen(QtGui.QColor("#77808a"), max(1.,width*self.scale+1.5)))
                        p.drawPolyline(path)
                        p.setPen(QtGui.QPen(QtGui.QColor("#383d45"), max(.6,width*self.scale)))
                        p.drawPolyline(path)
                self.shapes, self.roofs = {}, defaultdict(list)
                edges = QtGui.QPen(QtGui.QColor(245,232,193,125), .7)
                buildings = []
                visible = QtCore.QRectF(self.rect()).adjusted(-8,-8,8,100)
                for k, v in h.index.data.items():
                    poly = self.polygon(v["ring"])
                    if not visible.intersects(poly.boundingRect()):
                        continue
                    self.shapes[k] = poly
                    col = h.color(v["zone"]) if not v["locked"] else QtGui.QColor("#676767")
                    p.setPen(edges if h.flags["Boundaries"] else ZQ.NoPen)
                    p.setBrush(col)
                    p.drawPolygon(poly)
                    if h.flags["Buildings"]:
                        for i in h.index.rows[k]:
                            buildings.append((h.ix["c"][i,1], i, k, col))
                for _, i, k, col in sorted(buildings):
                    rise = min(55., h.ix["h"][i]*.33) if h.view else 0.
                    ring = h.boxes[i]
                    roof = self.polygon(ring, rise)
                    self.roofs[k].append(roof)
                    p.setPen(ZQ.NoPen)
                    if rise:
                        p.setBrush(col.darker(160))
                        p.drawPolygon(self.polygon(ring))
                        for j, q in enumerate(ring):
                            a = ring[j-1]
                            p.drawPolygon(QtGui.QPolygonF([self.pt(a),self.pt(q),self.pt(q,rise),self.pt(a,rise)]))
                    p.setPen(QtGui.QPen(QtGui.QColor(255,247,212,145), .6))
                    p.setBrush(col.lighter(132))
                    p.drawPolygon(roof)
            finally:
                p.end()

        def paintEvent(self, ev):
            h = self.panel
            if self.pix is None or self.pix.size()!=self.size():
                self.background()
            p = QtGui.QPainter(self)
            try:
                if self.drag:
                    p.fillRect(self.rect(),QtGui.QColor("#171b1f"))
                    p.translate(self.pan[0]-self.drag[1][0],self.pan[1]-self.drag[1][1])
                p.drawPixmap(0,0,self.pix)
                p.setRenderHint(QtGui.QPainter.Antialiasing)
                for k, label in h.preview.items():
                    if k in self.shapes:
                        c = h.color(label or h.index.data[k]["original"], 225)
                        p.setPen(QtGui.QPen(QtGui.QColor("#fff4ce"),1.45))
                        p.setBrush(c)
                        p.drawPolygon(self.shapes[k])
                        p.setBrush(c.lighter(125))
                        for poly in self.roofs.get(k, ()):
                            p.drawPolygon(poly)
                p.setPen(QtGui.QPen(QtGui.QColor("#ffbc50"), 2., ZQ.DashLine))
                p.setBrush(QtGui.QColor(255,166,33,35))
                if h.path:
                    p.drawPolygon(self.polygon(h.path))
                    if h.tool == "Polygon":
                        p.setBrush(QtGui.QColor("#ffca6c"))
                        for q in h.path:
                            p.drawEllipse(self.pt(q),4.,4.)
                if h.cursor is not None:
                    if h.tool == "Brush":
                        r = h.radius.value()*self.scale
                        for f in (1., 1.-h.soft.value()/100.):
                            p.drawEllipse(self.pt(h.cursor),r*f,r*f*self.squeeze)
                    elif h.tool in h.smart_tools:
                        k = h.index.at(h.cursor)
                        if k in self.shapes:
                            p.drawPolygon(self.shapes[k])
            finally:
                p.end()


    class ZoningHud:
        smart_tools = ("Parcel", "Block", "Connected")

        def __init__(self, state, parent, ix):
            self.state, self.parent = state, parent
            self.m = state._m()
            self.view, self.tool, self.op = 1, "Brush", "New"
            self.action, self.target = "Fill", "residential"
            self.cursor, self.start, self.vertex = None, None, None
            self.path, self.undo, self.redo = [], [], []
            self.pending = {}
            self.selection, self.preview, self.weights = set(), {}, {}
            self.faces, self.highlight, self.boundary = {}, None, None
            self.active, self.closed = True, False
            self.flags = dict(Buildings=True, Roads=True, Boundaries=True)
            self.layers = {}
            self.data(ix)
            self.canvas = PlanningCanvas(self)
            self.left, a = self.side()
            self.right, b = self.side()
            self.header(a, "ZONING", "district")
            self.button(a, "‹   Back to layout", lambda: state._switch("inspect"))
            self.label(a, "SELECT")
            self.tools = {}
            for pair in (("Freehand","Polygon"),("Brush","Parcel"),("Block","Connected")):
                row = self.row(a)
                for name in pair:
                    self.tools[name] = self.button(row, name, lambda t=name: self.choose_tool(t), True)
            self.label(a, "ZONE PALETTE")
            self.swatches = ZW.QVBoxLayout()
            self.swatches.setSpacing(3)
            a.addLayout(self.swatches)
            self.button(a, "+   Custom zone", lambda: self.edit_type(None))
            self.discard = self.button(a, "Revert palette", self.revert)
            self.header(b, "ZONING TOOL", "zone")
            self.label(b, "SELECTION")
            row = self.row(b)
            self.ops = {name:self.button(row, name, lambda t=name:self.set_op(t), True)
                        for name in ("New","Add","Subtract")}
            self.help = ZW.QLabel()
            self.help.setObjectName("dim")
            self.help.setWordWrap(True)
            self.help.setMinimumHeight(38)
            b.addWidget(self.help)
            self.brush_box = ZW.QWidget()
            brush = ZW.QVBoxLayout(self.brush_box)
            brush.setContentsMargins(0,0,0,0)
            b.addWidget(self.brush_box)
            self.radius = self.slider(brush,"Radius",1,500,int(state.node.evalParm("ia_radius"))," m")
            self.soft = self.slider(brush,"Falloff",0,100,20,"%")
            self.finish = self.button(b, "Finish polygon   ↵", self.finish_polygon)
            self.label(b,"DEVELOPMENT")
            row = self.row(b)
            self.dev_button = self.button(row,"Develop…",self.develop)
            self.random_button = self.button(row,"Randomize…",self.randomize)
            row = self.row(b)
            self.build_button = self.button(row,"Buildings",self.buildings)
            self.button(row,"Height brush",lambda:self.state._switch("height"))
            self.dev_button.setToolTip("Set occupancy, coverage, subdivision and floors without changing the zone")
            self.random_button.setToolTip("Preview variations on selected lots without changing the zone")
            self.build_button.setToolTip("Transfer buildings to the selection toolbar without applying zoning")
            self.label(b, "ASSIGNMENT")
            self.actions = {}
            for pair in (("Fill","Replace"),("Redistribute","Erase")):
                row = self.row(b)
                for name in pair:
                    self.actions[name] = self.button(row,name,lambda t=name:self.assign(t),True)
            self.source = ZW.QComboBox()
            self.source.setFocusPolicy(ZQ.NoFocus)
            self.source.currentIndexChanged.connect(lambda *_:self.refresh())
            b.addWidget(self.source)
            self.mix = self.button(b,"Edit percentages…",self.percentages)
            self.label(b,"OVERLAY")
            self.alpha = self.slider(b,"Zone colors",0,100,78,"%")
            for k in self.flags:
                self.layers[k] = self.button(b, k, lambda t=k:self.toggle(t), True)
                self.layers[k].setChecked(True)
            a.addStretch()
            b.addStretch()
            self.feedback = ZW.QLabel()
            self.feedback.setWordWrap(True)
            self.feedback.setObjectName("dim")
            self.feedback.setMinimumHeight(38)
            b.addWidget(self.feedback)
            row = self.row(b)
            self.back = self.button(row,"Undo",lambda:self.history(False))
            self.forward = self.button(row,"Redo",lambda:self.history(True))
            self.button(row,"Clear",lambda:self.select(set()))
            self.apply = self.button(b,"Apply",self.commit)
            self.apply.setObjectName("apply")
            self.top = self.frame()
            row = ZW.QHBoxLayout(self.top)
            row.setContentsMargins(5,4,5,4)
            self.views = [self.button(row,t,lambda i=i:self.switch(i), True) for i,t in
                          enumerate(("2D   Blueprint","2.5D   Planning","3D   City"))]
            self.button(row,"Fit",self.fit)
            self.footer = self.frame()
            row = ZW.QVBoxLayout(self.footer)
            row.setContentsMargins(12,7,12,7)
            self.summary, self.stats = ZW.QLabel(), ZW.QLabel()
            row.addWidget(self.summary)
            row.addWidget(self.stats)
            self.all_widgets = [self.canvas,self.left,self.right,self.top,self.footer]
            self.palette()
            self.switch(1)
            self.choose_tool("Brush")
            self.set_op("New")
            self.assign("Fill")
            self.show(True)

        def data(self, ix):
            self.ix, self.index = ix, ParcelSelection(self.m,ix)
            self.types = self.m.plan_types(self.state._authored())
            self.types.update(self.pending)
            self.selection &= self.index.valid
            if self.target not in self.types:
                self.target = "residential"
            self.boxes = box_corners(ix, list(range(len(ix["ids"]))))[:,[0,1,5,4]][:,:,[0,2]].tolist()
            bounds = np.array(list(self.index.bounds.values()) or [(0,0,200,200)])
            x,z = bounds[:,:2].min(axis=0)
            r,b = bounds[:,2:].max(axis=0)
            self.extent = (x+r)/2,(z+b)/2,max(1.,r-x),max(1.,b-z)
            self.native_cache = {}

        def sync(self, ix):
            if ix is None or self.ix is ix:
                return
            self.data(ix)
            self.undo.clear()
            self.redo.clear()
            self.palette()
            self.redraw()
            self.refresh()

        def frame(self):
            f = ZW.QFrame(self.parent)
            f.setObjectName("zside")
            f.setStyleSheet(ZCSS)
            return f

        def side(self):
            f = self.frame()
            root = ZW.QVBoxLayout(f)
            root.setContentsMargins(3,5,3,5)
            scroll = ZW.QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setHorizontalScrollBarPolicy(ZQ.ScrollBarAlwaysOff)
            content = ZW.QWidget()
            content.setObjectName("zcontent")
            layout = ZW.QVBoxLayout(content)
            layout.setSpacing(5)
            scroll.setWidget(content)
            root.addWidget(scroll)
            return f, layout

        def row(self, layout):
            row = ZW.QHBoxLayout()
            row.setSpacing(4)
            layout.addLayout(row)
            return row

        def label(self, layout, text):
            title = ZW.QLabel(text)
            title.setObjectName("section")
            layout.addWidget(title)
            return title

        def header(self, layout, text, icon):
            row = self.row(layout)
            label = ZW.QLabel()
            label.setPixmap(hud_icon(icon, ACCENT).scaled(23,23,ZQ.KeepAspectRatio,ZQ.SmoothTransformation))
            row.addWidget(label)
            self.label(row,text).setStyleSheet("font-size:14px;")
            row.addStretch()

        def button(self, layout, text, fn, toggle=False):
            b = ZW.QPushButton(text)
            b.setFocusPolicy(ZQ.NoFocus)
            b.setAccessibleName(text)
            b.setCursor(ZQ.PointingHandCursor)
            b.setCheckable(toggle)
            b.clicked.connect(lambda checked=False:fn())
            layout.addWidget(b)
            return b

        def slider(self, layout, title, low, high, value, suffix):
            row = self.row(layout)
            label = ZW.QLabel()
            row.addWidget(label)
            slider = ZW.QSlider(ZQ.Horizontal)
            slider.setRange(low,high)
            slider.setValue(value)
            slider.setFocusPolicy(ZQ.NoFocus)
            slider.setAccessibleName(title)
            layout.addWidget(slider)
            def display(v):
                label.setText("%s    %d%s" % (title,v,suffix))
            display(slider.value())
            slider.valueChanged.connect(display)
            slider.valueChanged.connect(lambda *_:self.redraw() if title=="Zone colors" else self.canvas.update())
            return slider

        def palette(self):
            while self.swatches.count():
                w = self.swatches.takeAt(0).widget()
                w.hide()
                w.deleteLater()
            self.colors = {}
            old = self.source.currentData()
            self.source.blockSignals(True)
            self.source.clear()
            for i, (k, rule) in enumerate(self.types.items()):
                self.source.addItem("From   "+rule["name"],k)
                line = ZW.QWidget()
                row = ZW.QHBoxLayout(line)
                row.setSpacing(3)
                row.setContentsMargins(0,0,0,0)
                pix = QtGui.QPixmap(15,15)
                pix.fill(QtGui.QColor(rule["color"]))
                text = rule["name"][:15]
                b = self.button(row," "+text,lambda t=k:self.choose(t),True)
                b.setIcon(QtGui.QIcon(pix))
                b.setToolTip(rule["name"] + ("   ·   %d"%(i+1) if i<7 else ""))
                b.setChecked(k==self.target)
                self.colors[k] = b
                edit = self.button(row,"…",lambda t=k:self.edit_type(t))
                edit.setFixedWidth(29)
                edit.setAccessibleName("Edit "+rule["name"])
                edit.setToolTip("Color and generation rules")
                self.swatches.addWidget(line)
            self.source.setCurrentIndex(max(0,self.source.findData(old)))
            self.source.blockSignals(False)

        def color(self, label, alpha=None):
            col = QtGui.QColor(self.types.get(label,{}).get("color","#9ba1a5"))
            col.setAlpha(int(2.55*self.alpha.value()) if alpha is None else alpha)
            return col

        def fit(self):
            self.canvas.zoom, self.canvas.pan = 1., (0.,0.)
            if self.view==2:
                self.state.scene_viewer.curViewport().homeAll()
            self.canvas.reset()

        def layout(self):
            w,h = self.parent.width(),self.parent.height()
            dims = (w,h)
            if getattr(self,"dims",None)==dims:
                return
            self.dims = dims
            self.canvas.setGeometry(self.parent.rect())
            self.canvas.reset()
            self.top.adjustSize()
            self.top.move(max(10,(w-self.top.width())//2),115)
            height = max(125,h-222)
            self.left.setGeometry(10,119,213,height)
            self.right.setGeometry(w-252,119,242,height)
            self.footer.setGeometry(10,h-94,max(240,w-20),60)
            if w < 950:
                self.top.move(max(0,w-self.top.width()-10),8)
            if w < 745:
                self.left.resize(196,height)
                self.right.resize(222,height)

        def show(self, on):
            self.active = on
            for w in self.all_widgets:
                if widget_alive(w):
                    w.setVisible(on and (w!=self.canvas or self.view!=2))
                    if on:
                        w.raise_()
            if on:
                self.layout()
                self.state.hud.head.show()
                self.state.hud.head.raise_()
                if self.state.shud:
                    self.state.shud.switch.raise_()
            self.native_update()

        def close(self):
            self.closed = True
            self.show(False)
            for w in self.all_widgets:
                if widget_alive(w):
                    w.deleteLater()
            self.faces.clear()

        def toggle(self, name):
            self.flags[name] = not self.flags[name]
            self.redraw()

        def switch(self, i):
            self.view = i
            self.layers["Roads"].setVisible(i!=2)
            self.layers["Buildings"].setText("Building colors" if i==2 else "Buildings")
            for j, b in enumerate(self.views):
                b.setChecked(i==j)
            self.cursor = self.start = None
            self.canvas.setVisible(self.active and i!=2)
            self.redraw()
            self.refresh()

        def redraw(self):
            self.canvas.reset()
            self.native_update()

        def set_op(self, name):
            self.op = name
            for k,b in self.ops.items():
                b.setChecked(k==name)

        def choose_tool(self, name):
            if self.path or self.start:
                self.cancel()
            self.tool, self.path, self.start, self.vertex = name, [], None, None
            for k,b in self.tools.items():
                b.setChecked(k==name)
            self.brush_box.setVisible(name=="Brush")
            self.finish.setVisible(name=="Polygon")
            self.help.setText({"Brush":"Drag to paint. Shift adds, Ctrl subtracts. Shift + wheel resizes.",
                               "Polygon":"Click corners, drag vertices. Enter closes. Backspace removes.",
                               "Freehand":"Drag a boundary. Release to preview.",
                               "Parcel":"Click a lot or an empty parcel.",
                               "Connected":"Pick adjoining parcels of the same type within a block.",
                               "Block":"Pick a parcel to select its street block."}[name])
            self.state.ring.show(False)
            self.refresh()

        def choose(self, key):
            self.target = key
            for k,b in self.colors.items():
                b.setChecked(k==key)
            self.assign(self.action if self.action=="Replace" else "Fill")

        def assign(self, name):
            self.action = name
            for k,b in self.actions.items():
                b.setChecked(k==name)
            self.source.setVisible(name=="Replace")
            self.mix.setVisible(name=="Redistribute")
            if name=="Redistribute" and not self.weights:
                self.weights = dict(residential=60,commercial=40)
            self.refresh()

        def refresh(self):
            keys = self.selection
            data = self.index.data
            self.dev_button.setEnabled(bool(keys) and self.ix["zoning"])
            self.random_button.setEnabled(bool(keys) and self.ix["zoning"])
            self.build_button.setEnabled(any(self.index.rows[k] for k in keys))
            if self.action=="Redistribute":
                self.preview = self.index.distribute(keys,{k:v for k,v in self.weights.items() if k in self.types})
            else:
                self.preview = {k:None if self.action=="Erase" else self.target for k in keys
                                if self.action!="Replace" or data[k]["zone"]==self.source.currentData()}
            self.discard.setVisible(bool(self.pending))
            self.apply.setText("Apply zoning   ·   %d" % len(self.preview))
            if self.pending and not self.preview:
                self.apply.setText("Save palette")
            self.apply.setEnabled(bool(self.preview or self.pending))
            if not self.ix["zoning"]:
                self.apply.setText("Enable Automatic zoning")
                self.apply.setEnabled(True)
            self.back.setEnabled(bool(self.undo))
            self.forward.setEnabled(bool(self.redo))
            self.finish.setEnabled(len(self.path)>=3)
            shown = keys or data.keys()
            counts = Counter(data[k]["zone"] for k in shown)
            area = sum(self.index.area[k] for k in shown)
            buildings = sum(len(self.index.rows[k]) for k in shown)
            title = "SELECTION" if keys else "CITY"
            size = "%.2f km²"%(area/1e6) if area>=1e6 else "{:,.0f} m²".format(area)
            self.summary.setText("%s     %s     ·     %s parcels     ·     %s buildings     ·     %d protected" %
                                 (title,size,format(len(shown),","),format(buildings,","),len(data)-len(self.index.valid)))
            from html import escape
            self.stats.setText("   &nbsp; ".join('<span style="color:%s">■</span> %s  %d (%d%%)' %
                               (self.color(k).name(),escape(self.types.get(k,{}).get("name",k)),v,round(100*v/max(1,len(shown))))
                               for k,v in counts.most_common()))
            self.stats.setToolTip(self.stats.text())
            future = Counter(v or data[k]["original"] for k,v in self.preview.items())
            hint = "  ·  ".join("%s  %d"%(self.types.get(k,{}).get("name",k),num) for k,num in future.most_common())
            self.feedback.setTextFormat(ZQ.PlainText)
            self.feedback.setText(("Preview   "+hint if hint else "Select parcels to preview") +
                                  ("\nPalette changes pending" if self.pending else ""))
            self.canvas.update()
            self.native_preview()

        def select(self, keys, record=True):
            keys = keys & self.index.valid
            if record and keys!=self.selection:
                self.undo = (self.undo + [self.selection])[-32:]
                self.redo.clear()
            self.selection = keys
            self.refresh()

        def history(self, redo):
            src,dst = (self.redo,self.undo) if redo else (self.undo,self.redo)
            if src:
                dst.append(self.selection)
                self.select(src.pop(),False)

        def adjust(self, delta, soft):
            slider = self.soft if soft else self.radius
            inc = 5 if soft else max(1,round(slider.value()*.12))
            slider.setValue(slider.value()+(inc if delta>0 else -inc))

        def combine(self, hits):
            return self.base | hits if self.operation=="Add" else self.base-hits if self.operation=="Subtract" else hits

        def mouse(self, phase, point, mods, picked=None):
            self.cursor = point
            if phase=="start":
                self.start, self.last = point, point
                if not self.path:
                    self.base, self.hits = self.selection, set()
                    self.operation = "Subtract" if mods & ZQ.ControlModifier else "Add" if mods & ZQ.ShiftModifier else self.op
                if self.tool=="Polygon":
                    tol = 9./self.canvas.scale if self.view!=2 else 5.
                    self.vertex = next((i for i,q in enumerate(self.path) if math.dist(q,point)<tol),None)
                    if self.vertex is None:
                        self.vertex = len(self.path)
                        self.path.append(point)
                elif self.tool=="Freehand":
                    self.path = [point]
                elif self.tool in self.smart_tools:
                    self.hits = self.index.smart(picked or self.index.at(point),self.tool)
            if phase=="hover" or self.start is None:
                self.canvas.update()
                return
            if self.tool=="Polygon":
                self.path[self.vertex] = point
            elif self.tool=="Brush":
                self.hits.update(self.index.brush(self.last,point,self.radius.value(),self.soft.value()/100.))
            elif self.tool=="Freehand" and math.dist(point,self.path[-1])>max(.4,1.6/self.canvas.scale if self.view!=2 else .8):
                self.path.append(point)
            self.last = point
            if self.tool in ("Freehand","Polygon"):
                self.hits = self.index.inside(self.path)
            done = phase=="end" and self.tool!="Polygon"
            if done:
                self.path = []
                self.selection = self.base
            if phase=="end":
                self.start = self.vertex = None
            self.select(self.combine(self.hits),done)

        def finish_polygon(self):
            if len(self.path)>=3:
                keys = self.combine(self.index.inside(self.path))
                self.selection, self.path, self.vertex, self.start = self.base, [], None, None
                self.select(keys)

        def cancel(self):
            if self.path or self.start:
                self.path, self.start, self.vertex = [], None, None
                self.select(self.base,False)
            else:
                self.select(set())

        def revert(self):
            self.pending.clear()
            self.types = self.m.plan_types(self.state._authored())
            if self.target not in self.types:
                self.target = "residential"
            self.palette()
            self.redraw()
            self.refresh()

        def buildings(self):
            self.state.plan_ids = [self.ix["ids"][r] for k in sorted(self.selection) for r in self.index.rows[k]]
            self.state._switch("edit")

        def randomize(self):
            a = self.state._authored()
            ids = [i for k in self.selection for i in self.index.data[k]["ids"]]
            if plan_randomize(self.state,a,ids,self.ix):
                self.state._write(a,"Randomize lots")
                self.state._redraw()

        def develop(self):
            a = self.state._authored()
            options = development_dialog(self,a)
            if options is not None:
                self.apply_development(a,options)

        def apply_development(self,a,options):
            """One local edit. Never commit the palette preview as a side effect."""
            protected = self.m.edited_ids(a)
            for k in self.selection & self.index.valid:
                if protected.intersection(self.index.data[k]["ids"]):
                    continue
                if options:
                    a["development"].setdefault(k,{}).update(options)
                else:
                    a["development"].pop(k,None)
            self.state._write(a,"Develop parcels")
            self.state._redraw()

        def commit(self):
            if self.path:
                self.finish_polygon()
            if not self.ix["zoning"]:
                self.state.node.parm("zone_mode").set("auto")
                return
            if not self.preview and not self.pending:
                return
            a = self.state._authored()
            a["zone_types"].update(self.pending)
            protected = self.m.edited_ids(a)
            for k,label in self.preview.items():
                if k in self.index.valid and not protected.intersection(self.index.data[k]["ids"]):
                    if label:
                        a["parcel_zones"][k] = label
                    else:
                        a["parcel_zones"].pop(k,None)
            self.state._write(a,"Apply zoning")
            self.pending.clear()
            self.undo.clear()
            self.redo.clear()
            self.select(set(),False)
            self.state._redraw()

        def dialog(self, title):
            dlg = ZW.QDialog(self.parent)
            dlg.setWindowTitle(title)
            dlg.setStyleSheet("QDialog {background:#191511;}"+ZCSS)
            dlg.setMinimumWidth(345)
            form = ZW.QFormLayout(dlg)
            return dlg,form

        def accepted(self, dlg, form):
            box = ZW.QDialogButtonBox(ZW.QDialogButtonBox.Ok | ZW.QDialogButtonBox.Cancel)
            box.accepted.connect(dlg.accept)
            box.rejected.connect(dlg.reject)
            form.addRow(box)
            return dlg.exec() if hasattr(dlg,"exec") else dlg.exec_()

        def percentages(self):
            dlg,form = self.dialog("Redistribute by parcel count")
            fields = {}
            total = ZW.QLabel()
            def update(*_):
                v = sum(f.value() for f in fields.values())
                total.setText("Total   %d%%   ·   normalized to 100%% on preview" % v)
            for k,v in self.types.items():
                fields[k] = f = ZW.QSpinBox()
                f.setRange(0,100)
                f.setSuffix(" %")
                f.setValue(self.weights.get(k,0))
                f.valueChanged.connect(update)
                form.addRow(v["name"],f)
            update()
            form.addRow(total)
            if self.accepted(dlg,form):
                self.weights = {k:f.value() for k,f in fields.items() if f.value()}
                self.refresh()
            dlg.deleteLater()

        def edit_type(self,key):
            dlg,form = self.dialog("Edit zone" if key else "New custom zone")
            mode = key not in self.m.PLAN_TYPES
            rule = self.types.get(key,dict(color="#5cceba",name="Custom",base="residential")).copy()
            name = ZW.QLineEdit(rule["name"])
            name.setMaxLength(30)
            form.addRow("Name",name)
            chip = ZW.QPushButton()
            def recolor(*_):
                c = ZW.QColorDialog.getColor(QtGui.QColor(rule["color"]),dlg)
                if c.isValid():
                    rule["color"] = c.name()
                    color()
            def color():
                chip.setText(rule["color"])
                chip.setStyleSheet("border-left:32px solid "+rule["color"]+";")
            chip.clicked.connect(recolor)
            color()
            form.addRow("Overlay color",chip)
            fields = {}
            if mode or key=="civic":
                base = ZW.QComboBox()
                for t in self.m.ZONES:
                    if t!="park":
                        base.addItem(self.types[t]["name"],t)
                base.setCurrentIndex(base.findData(rule["base"]))
                form.addRow("Building family",base)
                for k,label,default in (("height","Height target (m)",25),("coverage","Footprint share",.85),("density","Build probability",1)):
                    f = fields[k] = ZW.QDoubleSpinBox()
                    f.setRange(*((3.,1500.) if k=="height" else (.0 if k=="density" else .1,1.)))
                    f.setSingleStep(1. if k=="height" else .05)
                    f.setValue(rule.get(k,default))
                    form.addRow(label,f)
            if key=="mixed":
                f = fields["mix"] = ZW.QDoubleSpinBox()
                f.setRange(0.,1.)
                f.setSingleStep(.05)
                f.setValue(rule["mix"])
                form.addRow("Residential share",f)
            if key!="park":
                models = ZW.QListWidget()
                models.setSelectionMode(ZW.QAbstractItemView.NoSelection)
                chosen = set(rule.get("models",[]))
                for model in sorted(set(self.ix["plan_models"])|chosen):
                    item = ZW.QListWidgetItem(model,models)
                    item.setCheckState(ZQ.Checked if model in chosen else ZQ.Unchecked)
                form.addRow("City library  ·  leave unchecked for automatic Match")
                form.addRow(models)
            if self.accepted(dlg,form):
                rule["name"] = name.text().strip() or rule["name"]
                if mode or key=="civic":
                    rule["base"] = base.currentData()
                rule.update({k:f.value() for k,f in fields.items()})
                if key!="park":
                    rule["models"] = [models.item(i).text() for i in range(models.count())
                                      if models.item(i).checkState()==ZQ.Checked]
                if not key:
                    key = next("custom_%d"%i for i in range(1,len(self.types)+2) if "custom_%d"%i not in self.types)
                self.pending[key] = rule
                self.types[key] = rule
                self.palette()
                self.choose(key)
                self.redraw()
            dlg.deleteLater()

        def geometry(self, keys, buildings, lines=False):
            points, faces = [], []
            ix = self.ix
            rows = []
            for k in keys:
                ring = self.index.data[k]["ring"]
                off = len(points)
                rows.extend(self.index.rows[k])
                y = self.index.rows[k]
                height = float(ix["y0"][y[0]]) if y else 0.
                points.extend((float(x),height+.33,float(z)) for x,z in ring)
                if lines:
                    faces.append(list(range(off,off+len(ring)))+[off])
                else:
                    faces.extend([off+j for j in tri] for tri in self.m._earclip(ring))
            if buildings and rows:
                corners = box_corners(ix,rows)
                corners[:,[2,3,6,7],1] += .4
                quads = np.array([[2,3,7,6],[0,1,3,2],[4,6,7,5],[0,2,6,4],[1,5,7,3]])
                topology = EDGES if lines else quads
                faces.extend((topology[None]+len(points)+8*np.arange(len(rows))[:,None,None]).reshape(-1,topology.shape[1]).tolist())
                points.extend(tuple(q) for q in corners.reshape(-1,3).tolist())
            geo = hou.Geometry()
            if points and faces:
                geo.createPoints(points)
                geo.createPolygons(faces,not lines)
            return geo

        def native_update(self):
            for d in self.faces.values():
                d.show(False)
            if not self.active or self.view!=2:
                self.state.ring.show(False)
                self.state.ghost.show(False)
                return
            groups = defaultdict(list)
            for k,rec in self.index.data.items():
                groups[rec["zone"]].append(k)
            for label, keys in groups.items():
                color = self.color(label)
                self.drawable(label,keys,color.getRgbF())
            if self.flags["Boundaries"]:
                self.drawable("_edges",self.index.ids,(1.,.82,.48,.6),True)
            self.native_preview()

        def drawable(self,key,keys,rgba,lines=False):
            draw = self.faces.get(key)
            if draw is None:
                kind = hou.drawableGeometryType.Line if lines else hou.drawableGeometryType.Face
                draw = hou.GeometryDrawable(self.state.scene_viewer,kind,"planning_"+key)
                self.faces[key] = draw
            params = {"color1":hou.Vector4(rgba)}
            if lines:
                params["line_width"] = 2.6 if key=="_selection" else 1.
            draw.setParams(params)
            cache_key = key,self.flags["Buildings"]
            if key.startswith("_preview") or key=="_selection":
                geo = self.geometry(keys,self.flags["Buildings"],lines)
            else:
                if cache_key not in self.native_cache:
                    self.native_cache[cache_key] = self.geometry(keys,self.flags["Buildings"],lines)
                geo = self.native_cache[cache_key]
            draw.setGeometry(geo)
            draw.show(bool(keys))

        def native_preview(self):
            if not self.active or self.view!=2:
                return
            groups = defaultdict(list)
            for k,v in self.preview.items():
                groups[v or self.index.data[k]["original"]].append(k)
            for k,d in self.faces.items():
                if k.startswith("_preview"):
                    d.show(False)
            for k,keys in groups.items():
                self.drawable("_preview_"+k,keys,self.color(k,225).getRgbF())
            self.drawable("_selection",self.preview,(1.,.97,.74,1.),True)
            self.state.ghost.show(bool(self.path))
            if self.path:
                self.state.ghost.setGeometry(outline_geo([self.path]))
            self.state._redraw()

        def native_mouse(self, reason, dev, p, o, d):
            if self.view!=2 or p is None:
                return False
            r = hou.uiEventReason
            q = float(p[0]),float(p[2])
            mods = ZQ.NoModifier
            if dev.isCtrlKey():
                mods |= ZQ.ControlModifier
            if dev.isShiftKey():
                mods |= ZQ.ShiftModifier
            if self.tool=="Brush":
                self.state.ring.setParams({"color1":hou.Vector4(self.color(self.target,255).getRgbF()),"line_width":2.5})
                self.state.ring.setGeometry(self.state._ring_at(p,self.radius.value()))
                self.state.ring.show(True)
            if reason in (r.Start,r.Picked) and dev.isLeftButton() and self.start is None:
                row = pick_lot(self.ix,o,d) if self.tool in self.smart_tools else None
                self.mouse("start",q,mods,self.index.owner.get(self.ix["ids"][row]) if row is not None else None)
            if self.start is not None:
                if reason in (r.Changed,r.Picked):
                    self.mouse("end",q,mods)
                elif reason==r.Active:
                    self.mouse("drag",q,mods)
                return True
            return False
