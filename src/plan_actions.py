"""Plan actions shared by the Solaris selection toolbar and parcel workspace."""


def plan_summary(a):
    groups = [(len(set(a["parcel_zones"]) | set(a["development"])), "parcels"),
              (len(set().union(*(a[k] for k in ("edit","overrides","locked","demolished","variations")))), "buildings"),
              (len(set().union(*(a[k] for k in ("zones","density","height","styles","reseed","ground")))), "painted cells"),
              (len(a["stamps"]), "stamps"), (len(a["roads"])+len(a["roads_removed"]), "roads"),
              (len(a["districts"]), "districts"), (len(a["removed"]), "removed props")]
    return "  ·  ".join("%d %s" % (v, label if v!=1 else label[:-1]) for v,label in groups if v)


def plan_edit_target(state):
    if len(state.plan_ids)==1:
        i = state.plan_ids[0]
        a = state._authored()
        if i not in a["locked"] and i not in a["demolished"] and i in state._index()["row"]:
            return i
    return ""


def plan_highlight(state, ix):
    rows = [ix["row"][i] for i in state.plan_ids if i in ix["row"]]
    state.sel = rows[-1] if rows else None
    if rows:
        state.sbox.setGeometry(boxes_geo(box_corners(state._edited(ix), rows[:MAX_BOXES])))
    state.sbox.show(bool(rows))


def plan_dialog(state, title):
    dlg = QtWidgets.QDialog(state.hud.parent)
    dlg.setWindowTitle("Metropolaris   /   " + title)
    dlg.setMinimumWidth(392)
    dlg.setStyleSheet("QDialog {background:#191511;color:#ffebc7;} QLabel {color:#ffe2b0;}" + ZCSS)
    form = QtWidgets.QFormLayout(dlg)
    form.setSpacing(9)
    return dlg, form


def plan_accept(dlg, form, label="Apply"):
    W = QtWidgets
    box = W.QDialogButtonBox(W.QDialogButtonBox.Ok | W.QDialogButtonBox.Cancel)
    box.button(W.QDialogButtonBox.Ok).setText(label)
    box.accepted.connect(dlg.accept)
    box.rejected.connect(dlg.reject)
    form.addRow(box)
    result = dlg.exec()
    dlg.deleteLater()
    return bool(result)


def plan_number(low, high, value, suffix="", real=False):
    field = QtWidgets.QDoubleSpinBox() if real else QtWidgets.QSpinBox()
    field.setRange(low, high)
    field.setValue(value)
    field.setSuffix(suffix)
    return field


def plan_properties(state, ix, ids):
    W, m = QtWidgets, state._m()
    dlg, f = plan_dialog(state,"Building properties")
    r = ix["row"][ids[0]]
    level = state.node.evalParm("level_height")
    measure = W.QComboBox()
    measure.addItems(["Keep height","Metres","Floors"])
    f.addRow("Height mode",measure)
    height = plan_number(.1,10000,float(ix["h"][r])," m",True)
    floors = plan_number(1,500,max(1,round(ix["h"][r]/level)))
    f.addRow("Height",height)
    f.addRow("Floors  ·  %g m each" % level,floors)
    def unit(index):
        height.setEnabled(index==1)
        floors.setEnabled(index==2)
    unit(0)
    measure.currentIndexChanged.connect(unit)
    menus = {}
    for k, label, choices in (("fam","Building type",m.STAMP_FAMS),("style","Architectural style",m.REGIONS)):
        b = menus[k] = W.QComboBox()
        b.addItem("Keep current",None)
        for v in choices:
            b.addItem(v.title(),v)
        f.addRow(label,b)
    if plan_accept(dlg,f,"Apply to %d" % len(ids)):
        h = [None,height.value(),floors.value()*level][measure.currentIndex()]
        return {k:v for k,v in dict(h=h, fam=menus["fam"].currentData(),style=menus["style"].currentData()).items() if v is not None}


def plan_replace(state):
    W, m = QtWidgets, state._m()
    dlg,f = plan_dialog(state,"Replace from Asset Library")
    search,items = W.QLineEdit(),W.QListWidget()
    search.setPlaceholderText("Filter name, category or tag")
    f.addRow(search)
    f.addRow(items)
    ml = m.library_module()
    items.setIconSize(QtCore.QSize(48,48))
    items.setMinimumHeight(280)
    for a in ml.load_library()["assets"]:
        if a["category"] in (ml.KEYZONE, ml.STREET, "Park") or not os.path.isfile(a["file"]):
            continue
        row = W.QListWidgetItem(QtGui.QIcon(os.path.join(ml.library_dir(),a.get("thumb",""))),
                                a["name"]+"  ·  "+a["category"],items)
        row.setData(QtCore.Qt.UserRole,a["file"])
        row.setToolTip(" ".join(a.get("tags",[])))
    def search_rows(text):
        items.setCurrentRow(-1)
        for i in range(items.count()):
            row = items.item(i)
            row.setHidden(text.casefold() not in (row.text()+" "+row.toolTip()).casefold())
    search.textChanged.connect(search_rows)
    f.addRow(W.QLabel("Keep proportions and shrink to fit each lot."))
    if plan_accept(dlg,f,"Replace") and items.currentItem() and not items.currentItem().isHidden():
        return items.currentItem().data(QtCore.Qt.UserRole)


def plan_randomize(state, a, ids, ix):
    """Only the miniature preview changes while tuning. Commit seeds, never sampled geometry."""
    W,m = QtWidgets,state._m()
    ids = sorted((set(ids) & set(ix["preview_rules"])) - m.edited_ids(a))
    if not ids:
        state.scene_viewer.setPromptMessage("Randomize needs unprotected generated lots with zoning enabled.")
        return False
    dlg,f = plan_dialog(state,"Randomize  ·  %d lots" % len(ids))
    seed = plan_number(1,999999,getattr(state,"plan_seed",0)%999999+1)
    f.addRow("Seed",seed)
    boxes = {}
    for key,title in (("model","Building models"),("height","Heights"),("style","Architectural styles"),("occupancy","Occupancy")):
        b = boxes[key] = W.QCheckBox(title)
        b.setChecked(key in ("model","height"))
        f.addRow(b)
    boxes["occupancy"].setEnabled(ix["zoning"])
    all_button = W.QPushButton("All variations")
    all_button.clicked.connect(lambda:[b.setChecked(True) for b in boxes.values() if b.isEnabled()])
    f.addRow(all_button)
    note = W.QLabel()
    note.setWordWrap(True)
    f.addRow(note)
    table = W.QTableWidget()
    table.setColumnCount(5)
    table.setHorizontalHeaderLabels(["Lot","Family","Height","Style","Occupied"])
    table.verticalHeader().hide()
    table.setEditTriggers(W.QAbstractItemView.NoEditTriggers)
    table.setRowCount(min(40,len(ids)))
    table.setMinimumSize(510,192)
    table.horizontalHeader().setSectionResizeMode(W.QHeaderView.Stretch)
    f.addRow(table)
    reset = W.QCheckBox("Reset variations for these lots")
    f.addRow(reset)
    def active():
        return [k for k,b in boxes.items() if b.isChecked() and b.isEnabled()]
    def preview(*_):
        channels = [] if reset.isChecked() else active()
        note.setText("First 40 lots shown. Model fit follows the new seed on Apply. "
                     "Occupancy keeps the district share. A full block stays full.")
        for r,i in enumerate(ids[:40]):
            v = m.plan_variation(i,channels,seed.value())
            rid,zs,share,families,bounds = ix["preview_rules"][i]
            family = m.plan_family_pick(families,i,v) if "model" in v else "—"
            height = "—"
            if "height" in v:
                height = ("%d floors" % m.plan_floors(bounds,v) if bounds else "%+.0f%%" % ((v["height"]-1)*100))
            occupied = "—"
            if "occupancy" in v or reset.isChecked():
                occupied = "Yes" if m.plan_chance(rid,zs,v)<share else "No"
            vals = (i[-12:], family, height, v.get("style","—"), occupied)
            for col,value in enumerate(vals):
                cell = W.QTableWidgetItem(value)
                cell.setToolTip(i)
                table.setItem(r,col,cell)
    for b in list(boxes.values())+[reset]:
        b.toggled.connect(preview)
    seed.valueChanged.connect(preview)
    preview()
    if not plan_accept(dlg,f):
        return False
    state.plan_seed = seed.value()
    for i in ids:
        if reset.isChecked():
            a["variations"].pop(i,None)
        elif active():
            a["variations"].setdefault(i,{}).update(m.plan_variation(i,active(),seed.value()))
    return True


def plan_action(state, action):
    ix,m,a = state._index(),state._m(),state._authored()
    if not ix:
        return
    ids = [i for i in state.plan_ids if i in ix["row"]]
    editable = [i for i in ids if i not in a["locked"]]
    if action == "clear":
        state.plan_ids = []
        state.link_serial = m.select_linked(state.node.evalParm("city_root"), None, None)
    elif action == "copy" and len(ids)==1:
        r = ix["row"][ids[0]]
        state.plan_copy = dict(h=float(ix["h"][r]),style=ix["style"][r] or state.node.parm("region").evalAsString())
        if ix["fam"][r] in m.STAMP_FAMS:
            state.plan_copy["fam"] = ix["fam"][r]
    elif action == "lock":
        if editable:
            m.authored_set(a,"locked",editable,True,ix)
        else:
            m.authored_set(a,"locked",ids,False,ix)
    elif action == "reset":
        m.authored_set(a,"demolished",editable,False)
        for i in state.plan_ids:
            if i not in a["locked"]:
                for group in ("edit","variations","overrides"):
                    a[group].pop(i,None)
    elif not editable:
        state.scene_viewer.setPromptMessage("Unlock the selection before editing.")
        return
    elif action == "delete":
        m.authored_set(a,"demolished",editable,True)
    elif action == "replace":
        path = plan_replace(state)
        if not path:
            return
        for i in editable:
            m.authored_edit(a,i,model=path,fit="keep")
    elif action == "random":
        if not plan_randomize(state,a,editable,ix):
            return
    elif action in ("properties","paste"):
        values = state.plan_copy if action=="paste" else plan_properties(state,ix,editable)
        if not values:
            return
        m.authored_override(a,editable,**values)
    else:
        return
    if action not in ("copy","clear"):
        state._write(a,action.title())
    if state._mode()=="edit":
        m.edit_select(state.node,plan_edit_target(state))
        state._handle(force=True)
    state.hud_vals = None
    state._overlays(force=True)
    state._hud()
    state._redraw()



def development_dialog(hud, a):
    W = QtWidgets
    dlg,form = plan_dialog(hud.state,"Development  ·  %d parcels" % len(hud.selection))
    existing = [a["development"].get(k,{}) for k in sorted(hud.selection)]
    common = existing[0] if existing and all(v==existing[0] for v in existing) else {}
    fields = {}
    def field(key,title,lo,hi,value,suffix=""):
        check = W.QCheckBox(title)
        spin = plan_number(lo,hi,value,suffix)
        check.setChecked(key in common)
        spin.valueChanged.connect(lambda *_:check.setChecked(True))
        form.addRow(check,spin)
        fields[key]=(check,spin)
    field("occupancy","Occupancy",0,100,round(100*common.get("occupancy",1))," %")
    field("coverage","Footprint coverage",5,100,round(100*common.get("coverage",.75))," %")
    field("parts","Subdivision",1,8,common.get("parts",1)," per lot")
    lo,hi = common.get("floors",[2,8])
    field("floors","Minimum floors",1,250,lo)
    upper = plan_number(1,250,hi)
    upper.valueChanged.connect(lambda *_:fields["floors"][0].setChecked(True))
    form.addRow("Maximum floors",upper)
    reset = W.QCheckBox("Restore procedural development")
    form.addRow(reset)
    note = W.QLabel()
    note.setWordWrap(True)
    form.addRow(note)
    def options():
        if reset.isChecked():
            return {}
        out = {k:spin.value() for k,(check,spin) in fields.items() if check.isChecked()}
        for k in ("occupancy","coverage"):
            if k in out:
                out[k] /= 100.
        if "floors" in out:
            out["floors"] = sorted((out["floors"],upper.value()))
        return out or None
    def preview(*_):
        patch = options() or {}
        total = 0
        for k in hud.selection:
            rec = hud.index.data[k]
            if rec["zone"]=="park":
                continue
            parts = 1 if reset.isChecked() else patch.get("parts",a["development"].get(k,{}).get("parts",1))
            total += sum(1 if poly else min(parts,max(1,int(w/4.))) for _,w,poly in rec["frontages"])
        info = "%d potential lots" % total
        if "occupancy" in patch:
            info += "  ·  about %d occupied" % round(total*patch["occupancy"])
        if "floors" in patch:
            info += "  ·  %d–%d floors" % tuple(patch["floors"])
        note.setText(info+"\nOnly checked rules change. Current zones stay. Splits need 4 m of frontage per part. Parks and irregular footprints stay intact.")
    for check,spin in fields.values():
        check.toggled.connect(preview)
        spin.valueChanged.connect(preview)
    upper.valueChanged.connect(preview)
    reset.toggled.connect(preview)
    preview()
    return options() if plan_accept(dlg,form,"Apply development") else None
