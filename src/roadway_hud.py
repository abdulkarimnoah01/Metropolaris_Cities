"""Roads workspace inside the existing Plan viewer state. Drafts never touch a node parameter."""
import math
if QtCore is not None:
    class RoadCanvas(PlanningCanvas):
        def paintEvent(self, event):
            self.framing()
            panel = self.panel
            key = (self.width(),self.height(),self.pan,self.zoom,panel.view,panel.serial)
            if self.pix is None or key!=self.cache_key:
                self.cache_key = key
                self.pix = QtGui.QPixmap(self.size())
                self.pix.fill(QtGui.QColor("#1b2024"))
                q = QtGui.QPainter(self.pix)
                try:
                    q.setRenderHint(QtGui.QPainter.Antialiasing)
                    q.setPen(QtGui.QColor("#272d32"))
                    step = max(20,int(50*self.scale))
                    for x in range(int(self.ox)%step,self.width(),step):
                        q.drawLine(x,0,x,self.height())
                    for y in range(int(self.oy)%step,self.height(),step):
                        q.drawLine(0,y,self.width(),y)
                    ix = panel.ix
                    q.setPen(ZQ.NoPen)
                    for i,(x,z) in enumerate(ix["c"]):
                        if ix["gone"][i]:
                            continue
                        w,h = ix["wd"][i]*self.scale
                        c = self.pt((x,z))
                        y = min(45.,ix["h"][i]*.5)*self.scale*panel.view
                        q.setBrush(QtGui.QColor("#353e43"))
                        q.drawRect(QtCore.QRectF(c.x()-w*.44,c.y()-h*.4-y,w*.88,h*.8+y))
                        if y:
                            q.setBrush(QtGui.QColor("#526069"))
                            q.drawRect(QtCore.QRectF(c.x()-w*.44,c.y()-h*.4-y,w*.88,h*.8))
                    q.setBrush(ZQ.NoBrush)
                    for k,r in sorted(panel.roads.items(),key=lambda kv:max(p[2] for p in kv[1])):
                        line = self.line(r)
                        width = max(1.4,panel.widths[k]*self.scale)
                        q.setPen(QtGui.QPen(QtGui.QColor("#0f1316"),width+2))
                        q.drawPolyline(line)
                        q.setPen(QtGui.QPen(QtGui.QColor("#65747c" if k not in panel.rows else "#a68a59"),width))
                        q.drawPolyline(line)
                        if width>5:
                            q.setPen(QtGui.QPen(QtGui.QColor("#d2d5c6"),.85,ZQ.DashLine))
                            q.drawPolyline(line)
                finally:
                    q.end()
            q = QtGui.QPainter(self)
            try:
                q.drawPixmap(0,0,self.pix)
                q.setRenderHint(QtGui.QPainter.Antialiasing)
                for d in panel.preview:
                    line = self.line(d["samples"])
                    width = max(2.,panel.m.rw_width(d["options"])*self.scale)
                    for color,w in (("#ffbf4d",width+2),("#82531e",width)):
                        q.setPen(QtGui.QPen(QtGui.QColor(color),w,ZQ.SolidLine,ZQ.RoundCap,ZQ.RoundJoin))
                        q.drawPolyline(line)
                    q.setPen(QtGui.QPen(QtGui.QColor("#ffeac2"),1.3,ZQ.DashLine))
                    q.drawPolyline(line)
                    if d["options"]["one_way"]:
                        j = len(line)//2
                        v = line[j]-line[j-1]
                        q.save()
                        q.translate(line[j])
                        q.rotate(math.degrees(math.atan2(v.y(),v.x())))
                        q.drawLine(-5,-4,3,0)
                        q.drawLine(-5,4,3,0)
                        q.restore()
                for i,p in enumerate(panel.controls):
                    c = self.pt(p,p[2]*panel.view)
                    q.setPen(QtGui.QPen(QtGui.QColor("#ffe3a1"),1.5))
                    if len(p)==5:
                        q.drawLine(c,self.pt((p[0]+p[3],p[1]+p[4]),p[2]*panel.view))
                    q.setBrush(QtGui.QColor("#ffac27" if i==panel.active else "#26201a"))
                    q.drawEllipse(c,5.,5.)
                    if i==panel.active:
                        q.drawText(c+QtCore.QPointF(9,-8),"%g m"%round(p[2],2))
                for mark in panel.marks+([panel.snap] if panel.snap else []):
                    q.setBrush(ZQ.NoBrush)
                    q.setPen(QtGui.QPen(QtGui.QColor("#65ffdc" if mark is panel.snap else "#ff635c"),2))
                    q.drawEllipse(self.pt(mark,mark[2]*panel.view),9.,9.)
            finally:
                q.end()

        def line(self,points):
            return QtGui.QPolygonF([self.pt(p,p[2]*self.panel.view) for p in points])


    class RoadHud:
        """One editor for authored streets, plan conversions, bridges and editable ramp assemblies."""
        def __init__(self,state):
            self.state,self.m,self.parent = state,state._m(),state.hud.parent
            self.preview,self.marks,self.controls,self.snap,self.ground = [],[],[],None,None
            self.view,self.shown,self.busy,self.serial = 2,False,True,None
            self.ix = None
            self.rows,self.roads,self.widths,self.bounds = {},{},{},{}
            self.extent = (0.,0.,500.,500.)
            self.canvas = RoadCanvas(self)
            self.frame = ZW.QFrame(self.parent)
            self.frame.setObjectName("zside")
            self.frame.setStyleSheet(ZCSS+"""
                QPushButton {text-align:center; padding:4px 5px;}
                QLabel#metric {color:#ffc66c;font-weight:bold;}
                QTabWidget::pane {border:none;}
                QTabBar::tab {background:#2b2219;color:#ecd2a7;padding:5px;}
                QTabBar::tab:selected {background:#754918;color:#ffdd91;}
            """)
            v = ZW.QVBoxLayout(self.frame)
            v.setContentsMargins(10,9,10,9)
            v.setSpacing(5)
            def row():
                h = ZW.QHBoxLayout()
                h.setSpacing(4)
                v.addLayout(h)
                return h
            def button(h,text,fn):
                b = ZW.QPushButton(text)
                b.setFocusPolicy(ZQ.NoFocus)
                b.clicked.connect(lambda checked=False:fn())
                h.addWidget(b)
                return b
            h = row()
            title = ZW.QLabel("INFRASTRUCTURE")
            title.setObjectName("section")
            h.addWidget(title,1)
            button(h,"Streets",self.leave)
            h = row()
            self.views = [button(h,text,lambda i=i:self.switch(i)) for i,text in enumerate(("Plan","2.5D","3D"))]
            for b in self.views:
                b.setCheckable(True)
            button(h,"Fit",self.fit)
            self.actions = {}
            for labels in (("Draw","Connect","Junction"),("Edit","Reshape","Elevate","Convert")):
                h = row()
                for text in labels:
                    b = button(h,text,lambda t=text:self.tool(t))
                    self.actions[text] = b
                    b.setCheckable(True)
            self.selector = ZW.QComboBox()
            self.selector.setSizeAdjustPolicy(ZW.QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.selector.activated.connect(self.select_road)
            v.addWidget(self.selector)
            self.help = ZW.QLabel()
            self.help.setWordWrap(True)
            v.addWidget(self.help)
            self.fields = {}
            tabs = ZW.QTabWidget()
            v.addWidget(tabs,1)
            def page(label):
                scroll = ZW.QScrollArea()
                scroll.setWidgetResizable(True)
                scroll.setHorizontalScrollBarPolicy(ZQ.ScrollBarAlwaysOff)
                body = ZW.QWidget()
                body.setObjectName("zcontent")
                layout = ZW.QFormLayout(body)
                layout.setContentsMargins(2,6,6,4)
                layout.setFieldGrowthPolicy(ZW.QFormLayout.AllNonFixedFieldsGrow)
                scroll.setWidget(body)
                tabs.addTab(scroll,label)
                return layout
            def field(k,label,choices=None,value=None,limits=None):
                if value is None:
                    value = self.m.RW_DEFAULT[k]
                if choices:
                    ctrl = ZW.QComboBox()
                    ctrl.addItems(choices)
                    ctrl.setCurrentText(value)
                    signal = ctrl.currentTextChanged
                elif isinstance(value,bool):
                    ctrl = ZW.QCheckBox()
                    ctrl.setChecked(value)
                    signal = ctrl.toggled
                else:
                    ctrl = ZW.QSpinBox() if isinstance(value,int) else ZW.QDoubleSpinBox()
                    ctrl.setRange(*(limits or self.m.RW_LIMITS[k]))
                    ctrl.setValue(value)
                    ctrl.setKeyboardTracking(False)
                    if not isinstance(value,int):
                        ctrl.setSingleStep(.1 if k in ("lane","bank","smooth","thickness","shoulder") else 1.)
                    signal = ctrl.valueChanged
                signal.connect(lambda val,key=k:self.change(key,val))
                ctrl.setMinimumWidth(95)
                layout.addRow(label,ctrl)
                self.fields[k] = ctrl
            layout = page("Road")
            field("kind","Section",self.m.RW_TYPES)
            field("profile","Height profile",("Manual","Approaches","Level"),"Manual")
            for k,t in (("lanes","Lanes per direction"),("one_way","One way"),("lane","Lane width · m"),("shoulder","Shoulder · m"),
                        ("elevation","Deck height · m"),("grade","Target grade · %"),("radius","Turn radius · m"),
                        ("smooth","Smoothing"),("bank","Bank · °"),("clearance","Min clearance · m")):
                field(k,t)
            field("snap","Snap · m",value=12.,limits=(0.,200.))
            layout = page("Links")
            field("preset","Interchange",self.m.RW_PRESETS)
            field("existing","Use two roads",value=False)
            for k,t in (("reach","Arm length · m"),("yaw","Rotation · °"),("angle","Entry angle · °"),("merge","Merge length · m"),
                        ("reverse","Reverse loop")):
                field(k,t)
            for k in ("Entry","Exit"):
                field(k,k+" station · %",value=50.,limits=(0.,100.))
                field(k+"Back",k+" reverse",value=False)
            self.turns = []
            for i,label in enumerate(("East","South","West","North")):
                h = ZW.QHBoxLayout()
                for turn in ("Right","Left"):
                    check = ZW.QCheckBox(turn)
                    check.setChecked(True)
                    check.toggled.connect(lambda *_:self.refresh())
                    self.turns.append(check)
                    h.addWidget(check)
                layout.addRow(label+" · custom",h)
            layout = page("Bridge")
            field("structure","Structure",self.m.RW_BRIDGES)
            for k,t in (("span","Main span · m"),("thickness","Deck depth · m"),("spacing","Pier spacing · m"),
                        ("support","Tower / rise · m")):
                field(k,t)
            layout.addRow(ZW.QLabel("Pier bases follow the terrain."))
            layout = page("Finish")
            field("surface","Surface",self.m.RW_SURFACES)
            for k,t in (("rails","Guardrails"),("barrier","Median barrier"),("lights","Lighting"),("signs","Overhead signs"),("paint","Markings")):
                field(k,t)
            layout = page("Point")
            field("index","Control point",value=1,limits=(1,5000))
            for k,t in (("x","East · m"),("z","South · m"),("y","Height · m"),("tx","Tangent X"),("tz","Tangent Z")):
                field(k,t,value=0.,limits=(0.,60.) if k=="y" else (-1000000.,1000000.))
            button(layout,"Automatic tangent",self.auto)
            button(layout,"Insert midpoint",self.insert)
            button(layout,"Remove point",self.pop)
            button(layout,"Detach selected end",self.detach)
            self.tabs = tabs
            self.stats = ZW.QLabel()
            self.stats.setWordWrap(True)
            self.stats.setObjectName("metric")
            v.addWidget(self.stats)
            h = row()
            button(h,"Reset",self.reset)
            self.remove = button(h,"Remove",self.delete)
            self.apply = button(h,"Apply",self.commit)
            self.apply.setObjectName("apply")
            self.busy = False
            self.sync(state._index())
            self.switch(2)
            self.tool("Draw")

        def val(self,k):
            f = self.fields[k]
            if isinstance(f,ZW.QComboBox):
                return f.currentText()
            return f.isChecked() if isinstance(f,ZW.QCheckBox) else f.value()

        def set(self,k,v):
            f = self.fields[k]
            old = f.blockSignals(True)
            if isinstance(f,ZW.QComboBox):
                f.setCurrentText(v)
            elif isinstance(f,ZW.QCheckBox):
                f.setChecked(v)
            else:
                f.setValue(v)
            f.blockSignals(old)

        def sync(self,ix):
            if ix is None or ix["serial"]==self.serial:
                return
            self.ix,self.serial = ix,ix["serial"]
            self.rows = {r["id"]:r for r in self.state._authored()["roads"]}
            self.roads,self.widths,self.bounds = {},{},{}
            for k,pts,w,*_ in ix["roads"]:
                if k not in ix["road_profiles"]:
                    continue
                ys,world,handles,lanes = ix["road_profiles"][k]
                line = [[p[0],p[2],y] for p,y in zip(world,ys)]
                if len(line)<2:
                    continue
                self.roads[k],self.widths[k] = line,w
                xy = np.array(line)[:,:2]
                self.bounds[k] = (*xy.min(0),*xy.max(0))
            self.selector.clear()
            self.selector.addItem("Pick a road or select a deck...")
            for k,r in self.rows.items():
                if k in self.roads:
                    self.selector.addItem(k+"   "+r.get("rw",{}).get("options",{}).get("kind",r.get("cls","")),k)
            bounds = list(self.bounds.values()) or [(-250,-250,250,250)]
            x,z = np.min(bounds,axis=0)[:2]
            r,b = np.max(bounds,axis=0)[2:]
            self.extent = ((x+r)/2,(z+b)/2,max(100,r-x),max(100,b-z))
            self.canvas.reset()

        def layout(self):
            w,h = self.parent.width(),self.parent.height()
            top = 116 if h>590 else 58
            self.frame.setGeometry(max(0,w-321),top,310,max(240,min(h-top-32,690)))
            self.canvas.setGeometry(self.parent.rect())

        def show(self,on):
            self.shown = on
            self.layout()
            self.frame.setVisible(on)
            self.canvas.setVisible(on and self.view!=2)
            if on:
                hud = self.state.hud
                hud.card.hide()
                hud.info.hide()
                hud.legend.hide()
                hud.legend_btn.hide()
                for part in hud.pieces:
                    if part.isVisible():
                        part.raise_()
                if self.state.shud:
                    for part in getattr(self.state.shud,"pieces",()):
                        if part.isVisible():
                            part.raise_()
                self.frame.raise_()
            self.native()

        def close(self):
            self.show(False)
            for w in (self.canvas,self.frame):
                w.deleteLater()

        def leave(self):
            self.state.node.parm("ia_road_type").set("road")
            self.state._hud()

        def switch(self,i):
            self.view = i
            for j,b in enumerate(self.views):
                b.setChecked(i==j)
            self.canvas.reset()
            self.show(self.shown)

        def fit(self):
            if self.view==2:
                self.switch(1)
            self.canvas.zoom,self.canvas.pan = 1.,(0.,0.)
            self.canvas.reset()

        def adjust(self,delta,soft):
            self.fields["snap"].stepBy(1 if delta>0 else -1)

        def reset(self):
            self.selector.setCurrentIndex(0)
            self.controls,self.preview,self.ports,self.marks = [],[],[None,None],[]
            self.active,self.editing,self.replace,self.group = -1,None,"",""
            self.drag,self.center,self.snap = None,None,None
            self.refresh()

        def tool(self,name):
            self.op = name
            for k,b in self.actions.items():
                b.setChecked(k==name)
            self.help.setText({"Draw":"Click points · drag tangents · Enter to apply",
                "Connect":"Pick departure, then arrival. Set direction and stations in Links.",
                "Junction":"Click to place · drag to turn. Or enable Use two roads.",
                "Edit":"Pick a road. Adjust its section or drag handles.",
                "Reshape":"Pick a road · drag points · Shift-drag a tangent.",
                "Elevate":"Pick a road · drag a point vertically or type a height.",
                "Convert":"Pick a street and choose its new section. Remove to restore the plan."}[name])
            if name=="Junction":
                self.set("lanes",2)
                self.set("kind","Highway")
                self.set("one_way",False)
            if name=="Draw" and self.val("kind") in self.m.RW_TYPES[3:8]:
                self.set("kind","Highway")
                self.set("one_way",False)
                self.set("lanes",2)
            if name in ("Connect","Junction"):
                self.tabs.setCurrentIndex(1)
                if name=="Connect" and self.val("kind") not in self.m.RW_TYPES[3:]:
                    self.set("kind","Direct")
                    self.set("lanes",1)
            else:
                self.tabs.setCurrentIndex(0)
            if name in ("Edit","Elevate","Reshape") and (getattr(self,"editing",None) or getattr(self,"replace",None)):
                self.refresh()
            else:
                self.reset()


        def pick(self,p,limit):
            best = limit
            found = None
            for k,(x,z,r,b) in self.bounds.items():
                if k in (self.editing,self.replace) or not (x-best<=p[0]<=r+best and z-best<=p[1]<=b+best):
                    continue
                line = self.roads[k]
                s = self.m.rw_lengths(line)
                for i,(a,c) in enumerate(zip(line,line[1:])):
                    dx,dz = c[0]-a[0],c[1]-a[1]
                    t = min(1.,max(0.,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/max(.00001,dx*dx+dz*dz)))
                    q = [a[j]+(c[j]-a[j])*t for j in range(3)]
                    dist = math.dist(q[:2],p)
                    if dist<best:
                        best = dist
                        found = (k,(s[i]+t*(s[i+1]-s[i]))/max(.0001,s[-1]),q)
            return found

        def ray_pick(self,ray,p):
            if ray is None:
                return self.pick(p,max(18,self.val("snap")))
            origin,direction = ray
            best,result = float("inf"),None
            for k,(_,world,_,_) in self.ix["road_profiles"].items():
                if k not in self.roads or k in (self.editing,self.replace):
                    continue
                v = np.asarray(world)-origin
                proj = v-(v@direction)[:,None]*direction
                delta = np.diff(proj,axis=0)
                t = np.clip(-(proj[:-1]*delta).sum(1)/np.maximum(.0001,(delta*delta).sum(1)),0.,1.)
                errors = np.linalg.norm(proj[:-1]+t[:,None]*delta,axis=1)
                j = int(np.argmin(errors))
                if errors[j]>=best or errors[j]>max(self.widths[k]*.5,self.val("snap")):
                    continue
                s = self.m.rw_lengths(self.roads[k])
                frac = (s[j]+t[j]*(s[j+1]-s[j]))/max(.0001,s[-1])
                best,result = errors[j],(k,frac,self.m.rw_station(self.roads[k],frac)[0])
            return result

        def select_road(self,i):
            k = self.selector.itemData(i)
            if k in self.roads:
                self.tool("Edit")
                self.load(k)

        def load(self,k):
            self.reset()
            self.selector.setCurrentIndex(max(0,self.selector.findData(k)))
            row = self.rows.get(k,{})
            data = row.get("rw")
            self.editing = k if row else None
            self.replace = data["replace"] if data else "" if row else k
            if data:
                self.group = data["group"]
                self.ports = [list(p) if p else None for p in data["links"]]
                self.controls = [list(p) for p in (self.ix["road_profiles"][k][2] or data["controls"])]
                self.set("profile",data["profile"])
                for key,v in data["options"].items():
                    if key in self.fields:
                        self.set(key,v)
                for i,link in enumerate(self.ports):
                    if link:
                        key = ("Entry","Exit")[i]
                        self.set(key,link[1]*100)
                        self.set(key+"Back",link[2]<0)
            else:
                self.controls = [list(p) for p in self.roads[k]]
                if self.op!="Convert":
                    back,forward,pitch,*_ = self.ix["road_profiles"][k][3]
                    self.set("lanes",max(back,forward))
                    self.set("one_way",not (back and forward))
                    self.set("lane",pitch)
                    self.set("shoulder",max(0,(self.widths[k]-pitch*(back+forward))*.5))
                    self.set("profile","Manual")
                    self.set("kind","Highway")
                    if not forward:
                        self.controls.reverse()
            self.point(0)
            self.refresh()

        def point(self,i):
            self.active = i
            if 0<=i<len(self.controls):
                self.set("index",i+1)
                for key,v in zip(("x","z","y","tx","tz"),self.controls[i]+[0.,0.]):
                    self.set(key,v)

        def manual(self):
            if self.val("profile")!="Manual":
                if self.preview and self.controls:
                    samples = self.preview[0]["samples"]
                    for p in self.controls:
                        p[2] = min(samples,key=lambda q:math.dist(q[:2],p[:2]))[2]
                self.set("profile","Manual")

        def change(self,k,v):
            if self.busy:
                return
            if k=="kind":
                self.set("profile","Approaches" if v in ("Bridge","Expressway") else "Level" if v=="Viaduct" else "Manual")
                self.set("one_way",v in self.m.RW_TYPES[3:8])
                if v in self.m.RW_TYPES[3:8]:
                    self.set("lanes",1)
            if k=="index" and self.controls:
                self.point(min(len(self.controls)-1,v-1))
            if k in ("x","z","y","tx","tz") and self.active>=0:
                self.manual()
                p = self.controls[self.active]
                if len(p)==3 and k in ("tx","tz"):
                    p.extend([0.,0.])
                p[("x","z","y","tx","tz").index(k)] = v
            for j,label in enumerate(("Entry","Exit")):
                port = self.ports[j]
                if port and k in (label,label+"Back") and port[0] in self.roads:
                    port[1:] = [self.val(label)*.01,-1 if self.val(label+"Back") else 1]
                    if self.controls:
                        self.controls[-j][:3] = self.m.rw_station(self.roads[port[0]],port[1])[0]
            if k=="existing":
                self.reset()
            self.refresh()

        def auto(self):
            if self.active>=0:
                del self.controls[self.active][3:]
                self.point(self.active)
                self.refresh()

        def insert(self):
            if len(self.controls)>1:
                i = min(self.active,len(self.controls)-2)
                p,q = self.controls[i:i+2]
                self.controls.insert(i+1,[(a+b)*.5 for a,b in zip(p[:3],q[:3])])
                self.point(i+1)
                self.refresh()

        def detach(self):
            if self.controls and self.active in (0,len(self.controls)-1):
                self.ports[int(self.active>0)] = None
                self.refresh()

        def pop(self):
            if self.controls:
                self.detach()
                self.controls.pop(self.active)
                self.point(len(self.controls)-1)
                self.refresh()

        def mouse(self,phase,p,mods=0,screen=None,ray=None):
            if not self.shown:
                return
            if screen is None:
                screen = -p[1]*self.canvas.scale*self.canvas.squeeze
            start = phase=="start"
            shift = bool(mods & ZQ.ShiftModifier) if mods else False
            if start:
                self.sync(self.state._index())
            if not start and not self.drag:
                if phase=="hover" and self.op in ("Draw","Connect","Junction"):
                    hit = self.pick(p,self.val("snap"))
                    self.snap = hit[2] if hit else None
                    if self.op=="Draw" and self.controls:
                        self.refresh(self.snap or [*p,0.])
                    elif self.op=="Junction" and not self.val("existing") and not self.center:
                        self.refresh([*p,0.])
                    else:
                        self.native()
                        self.canvas.update()
                return
            if start and self.op in ("Edit","Elevate","Reshape","Convert"):
                def dist(q):
                    if ray is not None:
                        a,b = ray
                        x,y,z = self.world(q)
                        return np.linalg.norm(np.cross(np.asarray((x,y,z))-a,b))
                    return math.hypot(q[0]-p[0],q[1]-p[1]-q[2]*self.view/self.canvas.squeeze)
                idx = min(range(len(self.controls)),key=lambda i:dist(self.controls[i]),default=-1)
                if idx<0 or dist(self.controls[idx])>(8 if self.view==2 else 12/self.canvas.scale):
                    self.editing,self.replace = None,""
                    hit = self.ray_pick(ray,p)
                    if hit:
                        self.load(hit[0])
                    else:
                        self.reset()
                    return
                self.point(idx)
                if self.op=="Elevate":
                    self.manual()
                self.drag = ("height" if self.op=="Elevate" else "handle" if shift else "move",screen,self.controls[idx][2])
            elif start and (self.op=="Connect" or self.op=="Junction" and self.val("existing")):
                hit = self.ray_pick(ray,p)
                if not hit:
                    self.help.setText("Click near an existing road centerline.")
                    return
                if self.ports[1]:
                    self.reset()
                j = int(bool(self.ports[0]))
                label = ("Entry","Exit")[j]
                k,t,q = hit
                self.set(label,t*100)
                back,forward = self.ix["road_profiles"][k][3][:2]
                if not back or not forward:
                    self.set(label+"Back",not forward)
                self.ports[j] = self.m.rw_link(k,t,-1 if self.val(label+"Back") else 1)
                self.snap = q
                self.refresh()
                return
            elif start and self.op=="Junction":
                self.center = p
                self.drag = ("turn",screen,0.)
            elif start:
                hit = self.ray_pick(ray,p) if ray is not None and self.val("snap") else self.pick(p,self.val("snap"))
                q = hit[2] if hit else [*p,0.]
                j = int(bool(self.controls))
                label = ("Entry","Exit")[j]
                if hit:
                    self.set(label,hit[1]*100)
                self.ports[j] = self.m.rw_link(hit[0],hit[1],-1 if self.val(label+"Back") else 1) if hit else None
                self.controls.append(q)
                self.point(len(self.controls)-1)
                self.drag = ("handle",screen,q[2])
            if self.drag and phase=="drag":
                kind,y,h = self.drag
                if kind=="turn":
                    self.set("yaw",math.degrees(math.atan2(p[1]-self.center[1],p[0]-self.center[0])))
                else:
                    q = self.controls[self.active]
                    if kind=="height":
                        q[2] = round(max(0.,min(60.,h+(screen-y)*.2)),2)
                    elif kind=="handle":
                        q[3:] = [p[0]-q[0],p[1]-q[1]]
                    else:
                        if self.active in (0,len(self.controls)-1):
                            self.ports[int(self.active>0)] = None
                        q[:2] = p
                        if self.view==1:
                            q[1] += h/self.canvas.squeeze
                    self.point(self.active)
            if phase=="end":
                self.drag = None
            self.refresh()

        def refresh(self,hover=None):
            if self.busy:
                return
            self.preview,self.marks = [],[]
            m = self.m
            o = {k:self.val(k) for k in m.RW_DEFAULT if k in self.fields}
            o["turns"] = sum(1<<i for i,b in enumerate(self.turns) if b.isChecked())
            self.remove.setEnabled(bool(self.editing))
            self.apply.setEnabled(False)
            self.stats.setText("Awaiting selection" if not self.ports[0] else "Entry  ·  "+self.ports[0][0])
            try:
                if self.op=="Connect" and all(self.ports):
                    self.preview = [m.rw_connector(self.roads,*self.ports,o)]
                elif self.op=="Junction":
                    if self.val("existing") and all(self.ports):
                        self.preview = m.rw_on_hosts(self.roads,self.rows,self.ports,o)
                    elif not self.val("existing") and (self.center or hover):
                        self.preview = m.rw_junction(*(self.center or hover[:2]),o)
                else:
                    c = self.controls+([hover] if hover else [])
                    if len(c)>1:
                        self.preview = [m.rw_design(c,o,self.val("profile"),self.ports,self.group,self.replace)]
                if self.preview:
                    hosts,widths = dict(self.roads),dict(self.widths)
                    for i,d in enumerate(self.preview):
                        if d["options"]["kind"] in m.RW_TYPES[3:8]:
                            d["samples"] = m.rw_taper(d["samples"],d["links"],hosts,widths,d["options"]["merge"])
                        hosts["@"+str(i)] = d["samples"]
                        widths["@"+str(i)] = m.rw_width(d["options"])
                    samples = [p for d in self.preview for p in d["samples"]]
                    xy = np.array(samples)[:,:2]
                    x,z = xy.min(0)
                    r,b = xy.max(0)
                    existing = [(k,self.roads[k],self.rows.get(k,{}).get("rw",{}).get("options",{}).get("thickness",.5))
                                for k,(a,c,e,f) in self.bounds.items() if k!=self.editing and a<=r and c<=b and e>=x and f>=z]
                    test = m.rw_checks(self.preview,existing,self.ix)
                    self.marks = test["marks"]
                    gap = test["clearance"]
                    self.stats.setText("%s   %.1f m wide   ·   %.1f%% grade\nClearance  %s   %s"%(
                        self.editing or self.replace or "",m.rw_width(self.preview[0]["options"]),test["grade"],
                        "—" if gap is None else "%.1f m"%gap," · ".join(test["warnings"])))
                    self.apply.setEnabled(hover is None or len(self.controls)>1)
            except (ValueError,KeyError) as error:
                self.stats.setText(str(error))
            self.canvas.update()
            self.native()

        def world(self,p):
            return (p[0],p[2]+.35+(self.ground(p[0],p[1]) if self.ground else 0.),p[1])

        def native(self):
            state = self.state
            if not hasattr(state,"snapmark"):
                return
            visible = self.shown and self.view==2
            for drawable in (state.ghost,state.snapmark,state.loose):
                drawable.show(False)
            if not visible:
                return
            if getattr(self,"terrain_serial",None)!=self.serial:
                self.ground = state._terrain()
                self.terrain_serial = self.serial
            geo = hou.Geometry()
            for d in self.preview:
                line = d["samples"]
                for samples in (line,*self.m.rw_envelope(line,self.m.rw_width(d["options"]))):
                    poly = geo.createPolygon(is_closed=False)
                    for pt in geo.createPoints([self.world(p) for p in samples]):
                        poly.addVertex(pt)
            for p in self.controls:
                x,y,z = self.world(p)
                poly = geo.createPolygon(is_closed=False)
                for pt in geo.createPoints([(x,y-p[2],z),(x,y,z),(x+p[3],y,z+p[4]) if len(p)==5 else (x,y+2,z)]):
                    poly.addVertex(pt)
            state.ghost.setParams({"color1":hou.Vector4((1.,.57,.08,1.)),"line_width":2.})
            state.ghost.setGeometry(geo)
            state.ghost.show(True)
            for drawable,pts,col in ((state.snapmark,self.controls+([self.snap] if self.snap else []),(1.,.81,.37,1.)),
                                     (state.loose,self.marks,(1.,.15,.06,1.))):
                if pts:
                    drawable.setParams({"color1":hou.Vector4(col),"radius":7.})
                    drawable.setGeometry(points_geo([self.world(p) for p in pts]))
                    drawable.show(True)
            state._redraw()

        def commit(self):
            self.refresh()
            if not self.preview:
                return
            a = self.state._authored()
            try:
                self.m.rw_apply(a,self.preview,self.editing)
                self.m.authored_load(self.m.authored_dump(a))
                self.state._write(a,"Apply road design")
            except (ValueError,StopIteration) as err:
                self.stats.setText("Check connection  "+str(err))
                return
            self.reset()
            self.sync(self.state._index())
            self.state._redraw()

        def delete(self):
            if self.editing:
                a = self.state._authored()
                self.m.authored_remove_road(a,self.editing)
                self.state._write(a,"Remove roadway")
                self.reset()
                self.sync(self.state._index())
