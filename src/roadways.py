"""Procedural roads, loaded into City's PythonModule. Coordinates are (east, south,
height above terrain) until rw_resolve emits stage-space (east, height, south).
A control can append two tangent components for a mirrored cubic handle.
"""
RW_TYPES = ("Highway","Expressway","Viaduct","On ramp","Off ramp","Loop","Direct","Flyover","Bridge")
RW_BRIDGES = ("Girder","Arch","Truss","Suspension","Cable-stayed")
RW_PRESETS = ("Diamond","Cloverleaf","Partial cloverleaf","Trumpet","Turbine","Directional stack","Custom")
RW_SURFACES = ("Asphalt","Concrete","Weathered")
RW_DEFAULT = dict(kind="Highway",lanes=2,lane=3.6,shoulder=1.5,one_way=False,
                  elevation=10.,grade=7.,radius=55.,smooth=.65,bank=0.,merge=55.,angle=25.,
                  structure="Girder",span=140.,thickness=1.3,spacing=36.,support=25.,
                  rails=True,barrier=True,lights=True,signs=True,paint=True,surface="Asphalt",
                  clearance=5.,reach=800.,yaw=0.,turns=255,preset="Diamond",reverse=False)
RW_LIMITS = dict(lanes=(1,8),lane=(2.5,5),shoulder=(0,8),elevation=(0,60),grade=(1,30),radius=(5,600),
                 smooth=(0,1),bank=(-15,15),merge=(0,350),angle=(0,90),span=(10,1500),thickness=(.25,8),
                 spacing=(5,300),support=(2,150),clearance=(1,20),reach=(75,2000),yaw=(-360,360),turns=(0,255))
RW_MATS = dict(rwAsphalt=((.057,.060,.067),.83,0,None,None),
               rwWeathered=((.135,.122,.105),.92,0,None,None),
               rwWhite=((.86,.84,.74),.62,0,None,None),
               rwGold=((.98,.54,.045),.57,0,None,None),
               rwGreen=((.017,.165,.108),.53,.05,None,None),
               rwLamp=((.98,.83,.54),.32,.15,(1.,.83,.54),"sign"))


def rw_options(changes=None):
    o = dict(RW_DEFAULT,**(changes or {}))
    for k,opts in (("kind",RW_TYPES),("structure",RW_BRIDGES),("surface",RW_SURFACES),("preset",RW_PRESETS)):
        if o[k] not in opts:
            raise ValueError("Unknown roadway "+k)
    for k,(lo,hi) in RW_LIMITS.items():
        if not lo<=float(o[k])<=hi:
            raise ValueError("%s must be %g to %g"%(k,lo,hi))
        o[k] = float(o[k])
    o.update(lanes=int(o["lanes"]), turns=int(o["turns"]))
    if o["kind"] in RW_TYPES[3:8]:
        o["one_way"] = True
    return o


def rw_width(o):
    return (1 if o["one_way"] else 2)*o["lanes"]*o["lane"]+2*o["shoulder"]


def rw_unit(x,z):
    l = math.hypot(x,z) or 1.
    return x/l,z/l


def rw_lengths(points):
    out = [0.]
    for p,q in zip(points,points[1:]):
        out.append(out[-1]+math.dist(p[:2],q[:2]))
    return out


def rw_station(points,fraction):
    lengths = rw_lengths(points)
    s = max(0.,min(1.,fraction))*lengths[-1]
    i = max(0,min(len(points)-2,bisect.bisect_right(lengths,s)-1))
    p,q = points[i:i+2]
    u = (s-lengths[i])/max(.00001,lengths[i+1]-lengths[i])
    return [a+u*(b-a) for a,b in zip(p[:3],q[:3])],rw_unit(q[0]-p[0],q[1]-p[1]),i


def rw_curve(controls,o,profile="Manual",step=6.):
    """Cubic horizontal spline with monotone Hermite grades or eased abutments."""
    c = [list(map(float,p)) for p in controls]
    if len(c)<2 or any(len(p) not in (3,5) or not all(map(math.isfinite,p)) or not 0<=p[2]<=60 for p in c):
        raise ValueError("Use two or more controls with heights between 0 and 60 m")
    if any(math.dist(a[:2],b[:2])<.1 for a,b in zip(c,c[1:])):
        raise ValueError("Move coincident points apart")
    handles, slopes = [],[]
    for i,p in enumerate(c):
        a,b = c[max(0,i-1)],c[min(len(c)-1,i+1)]
        left,right = math.dist(p[:2],a[:2]),math.dist(p[:2],b[:2])
        dx,dz = rw_unit(b[0]-a[0],b[1]-a[1])
        arm = min(o["radius"]*.552,min(left or right,right or left)*.45)*o["smooth"]
        handles.append(p[3:5] if len(p)==5 else (arm*dx,arm*dz))
        m,n = (p[2]-a[2])/(left or 1),(b[2]-p[2])/(right or 1)
        slopes.append(2*m*n/(m+n) if m*n>0 else 0.)
    xy,knots = [],[0]
    for i,(p,q) in enumerate(zip(c,c[1:])):
        h,k = handles[i:i+2]
        n = max(2,int(math.ceil((math.dist(p[:2],q[:2])+math.hypot(*h)+math.hypot(*k))/step)))
        for j in range(n):
            t = j/n
            v = 1-t
            xy.append([v**3*p[a]+3*v*v*t*(p[a]+h[a])+3*v*t*t*(q[a]-k[a])+t**3*q[a] for a in (0,1)])
        knots.append(len(xy))
    xy.append(c[-1][:2])
    s = rw_lengths(xy)
    for i,(j,k) in enumerate(zip(knots,knots[1:])):
        L = max(.001,s[k]-s[j])
        for a in range(j,k+int(k==len(xy)-1)):
            t = (s[a]-s[j])/L
            y = c[i][2]+(c[i+1][2]-c[i][2])*t*t*(3-2*t)+L*t*(1-t)*((1-t)*slopes[i]-t*slopes[i+1])
            if profile=="Approaches":
                peak = min(o["elevation"],s[-1]*o["grade"]*.004)
                run = max(.001,125*peak/o["grade"])
                u = min(1.,s[a]/run,(s[-1]-s[a])/run)
                y = peak*((u*u/.4 if u<.2 else u-.1 if u<.8 else .8-(1-u)**2/.4)/.8)
            elif profile=="Level":
                y = o["elevation"]
            xy[a].append(round(max(0.,min(60.,y)),3))
    return [p for i,p in enumerate(xy) if not i or math.dist(xy[i-1][:2],p[:2])>.005]


def rw_design(controls,options=None,profile="Manual",links=None,group="",replace=""):
    o = rw_options(options)
    pts = rw_curve(controls,o,profile)
    return dict(controls=[list(p) for p in controls],options=o,profile=profile,links=links or [None,None],
                group=group,replace=replace,samples=pts)


def rw_apply(a,designs,editing=None):
    import copy
    ids = []
    for i,original in enumerate(designs):
        d = copy.deepcopy(original)
        update = d.pop("update",None)
        for port in d["links"]:
            if port and port[0].startswith("@"):
                port[0] = ids[int(port[0][1:])]
        # A preview may have already applied the lateral merge taper. Store
        # centreline samples only so re-editing never accumulates offsets.
        d.pop("samples")
        o = d["options"]
        pts = rw_curve(d["controls"],o,d["profile"])
        rid = update or (editing if i==0 and editing else None) or authored_add_road(a,[p[:2] for p in pts],"motorway")
        row = next(r for r in a["roads"] if r["id"]==rid)
        row.update(pts=[p[:2] for p in pts],ys=[round(p[2],2) for p in pts],kind="bridge" if o["kind"]=="Bridge" else "highway",
                   w=rw_width(o),rw=d)
        ids.append(rid)
    return ids


def rw_link(rid,frac,sign):
    return [rid,float(frac),1 if sign>=0 else -1]


def rw_connector(roads,start,end,options,group=""):
    """Keep both directions and fractional host stations after the ramp is edited."""
    o = rw_options(options)
    a,u,_ = rw_station(roads[start[0]],start[1])
    b,v,_ = rw_station(roads[end[0]],end[1])
    u,v = [[t*port[2] for t in d] for d,port in ((u,start),(v,end))]
    dist = math.dist(a[:2],b[:2])
    if dist<2:
        raise ValueError("Move ramp ports farther apart")
    run = min(dist*.45,max(3.,o["merge"]*.6))
    c = [a+[d*run for d in u]]
    if o["kind"]=="Loop":
        r = o["radius"]
        side = -1 if o["reverse"] else 1
        n = [-u[1]*side,u[0]*side]
        c[0][3:] = [d*.552*r for d in u]
        for i in (1,2):
            t = i*math.pi/2
            c.append([a[k]+r*(math.sin(t)*u[k]+(1-math.cos(t))*n[k]) for k in (0,1)]+
                     [a[2]+(b[2]-a[2])*i/3]+[.552*r*(math.cos(t)*u[k]+math.sin(t)*n[k]) for k in (0,1)])
        run = .552*r
    elif group and o["kind"]=="Direct":
        run = dist*.3905
        c[0][3:] = [d*run for d in u]
    else:
        sign = -1 if o["kind"]=="On ramp" else 1
        dx,dz = rw_unit(b[0]-a[0],b[1]-a[1])
        bend = sign*min(o["radius"],dist*.28)*math.sin(math.radians(o["angle"]))
        peak = max(o["elevation"],a[2],b[2]) if o["kind"] in ("Flyover","Bridge") else (a[2]+b[2])*.5
        c.append([.5*(a[0]+b[0])-dz*bend,.5*(a[1]+b[1])+dx*bend,peak])
    c.append(b+[d*run for d in v])
    return rw_design(c,o,"Manual",[start,end],group)


def rw_junction(x,z,options,hosts=None):
    """Editable spines and directed turns. Optional hosts are [(id, plan samples, station), ...]."""
    o = rw_options(options)
    preset = o["preset"]
    reach,h = o["reach"],o["elevation"]
    group = "J%.3f_%.3f"%(x,z)
    out,roads,centres = [],{},[]
    if not hosts:
        for i in range(2):
            t = math.radians(o["yaw"])+i*math.pi/2
            half = preset=="Trumpet" and i==1
            approach = min(o["radius"],reach*.129)+3 if half else reach
            controls = [[x+s*math.cos(t),z+s*math.sin(t),0.] for s in (-approach,reach)]
            d = rw_design(controls,dict(o,kind="Highway",one_way=False),"Manual" if i else "Approaches",group=group)
            out.append(d)
            roads["@"+str(i)] = d["samples"]
            centres.append(approach/(reach+approach))
    else:
        for rid,pts,station in hosts:
            roads[rid] = pts
            centres.append(station)
    ids = list(roads)
    if len(ids)!=2:
        raise ValueError("Select two different roads")
    def port(index,s,sign):
        rid = ids[index]
        f = centres[index]+s/max(.001,rw_lengths(roads[rid])[-1])
        return rw_link(rid,max(.005,min(.995,f)),sign)
    for i in range(4):
        axis,sg = i%2,1 if i<2 else -1
        for left in (0,1):
            bit = 2*i+left
            turn = (i+(-1 if left else 1))%4
            to = 1 if turn<2 else -1
            if preset=="Diamond" and left or preset=="Trumpet" and (i==1 or turn==3):
                continue
            if preset=="Custom" and not o["turns"] & (1<<bit):
                continue
            loop = left and (preset=="Cloverleaf" or preset=="Partial cloverleaf" and axis==0 or
                             preset=="Trumpet" and i==3)
            r = min(o["radius"],reach*.129)
            # Outer quarter sweeps must enclose the loops in the same quadrant.
            offset = min(.93*reach,max(6.9*r,.90*reach,o["merge"]*2))
            s,t = (r,-r) if loop else (-offset,offset)
            if left and not loop:
                s,t = s*.80,t*.80
            fly = left and not loop
            a,b = port(axis,sg*s,sg),port(1-axis,to*t,to)
            ro = dict(o,kind="Loop" if loop else "Flyover" if fly else "Direct",
                      lanes=1,shoulder=min(1.,o["shoulder"]),barrier=False,one_way=True,reverse=False,
                      radius=r,angle=0 if preset=="Directional stack" else 68 if preset=="Turbine" else o["angle"],
                      elevation=min(60.,h+o["clearance"]+o["thickness"]+1.5+axis*(o["clearance"]+o["thickness"]+1)) if fly else h)
            ramp = rw_connector(roads,a,b,ro,group)
            if fly:
                # Carry the diverging lane past the nose before turning over the spines.
                # Offset opposing decks to opposite sides of the centre, on two tiers.
                c = ramp["controls"]
                beg,end = c[0],c[-1]
                u,v = rw_unit(*beg[3:]),rw_unit(*end[3:])
                run = min(abs(s),math.dist(beg[:2],end[:2])*.7)
                arm = run*.25
                beg[3:] = [q*arm for q in u]
                end[3:] = [q*arm for q in v]
                peak = ro["elevation"]
                delta = run*(-.066 if preset=="Turbine" else -.08)
                centre = [(beg[j]+run*u[j]+end[j]-run*v[j])*.5+delta*(u[j]-v[j]) for j in (0,1)]
                tangent = [arm*.68*(u[j]+v[j]) for j in (0,1)]
                c = [beg,centre+[peak]+tangent,end]
                ramp = rw_design(c,ro,links=[a,b],group=group)
            out.append(ramp)
    return out




def rw_taper(points,links,roads,widths,run):
    # At the nose, start on the outside travel lane. Sweep over the shoulder
    # into an auxiliary lane, easing back to the free spline over the merge length.
    pts = [list(q) for q in points]
    s = rw_lengths(pts)
    for i,link in enumerate(links):
        if not link or link[0] not in roads:
            continue
        key,t,sign = link
        _,(dx,dz),_ = rw_station(roads[key],t)
        width = widths[key]
        reach = min(max(6.,run),s[-1]*.45)
        for j,p in enumerate(pts):
            u = abs(s[j]-s[-i])/reach
            if u>=1:
                continue
            shift = sign*(max(0.,width*.5-2.9)*(1-u*u*(3-2*u))+min(1.3,width*.12)*math.sin(math.pi*u)**2)
            p[0] -= dz*shift
            p[1] += dx*shift
    return pts


def rw_on_hosts(roads,rows,ports,options):
    """Adapt an existing crossing without deleting either source. Lift the first if needed."""
    o = rw_options(options)
    if ports[0][0]==ports[1][0]:
        raise ValueError("Select two different roads")
    hosts = [(k,roads[k],t) for k,t,_ in ports]
    rid,pts,t = hosts[0]
    x,z,h = rw_station(pts,t)[0]
    _,_,y = rw_station(hosts[1][1],hosts[1][2])[0]
    edits = []
    if abs(h-y)<o["clearance"]+o["thickness"]:
        peak = max(o["elevation"],y+o["clearance"]+o["thickness"]+.4)
        if peak>60:
            raise ValueError("Insufficient height range at this crossing")
        old = rows.get(rid,{}).get("rw",{})
        # Peak stays over the chosen station even on an asymmetric street.
        lengths = rw_lengths(pts)
        reach = 125*peak/o["grade"]
        controls = []
        for dist in sorted(set(lengths+[t*lengths[-1],max(0.,t*lengths[-1]-reach),min(lengths[-1],t*lengths[-1]+reach)])):
            point = rw_station(pts,dist/lengths[-1])[0]
            if controls and math.dist(controls[-1][:2],point[:2])<.1:
                continue
            u = min(1.,abs(dist-t*lengths[-1])/max(.01,reach))
            point[2] = max(point[2],peak*(1-u*u*(3-2*u)))
            controls.append(point)
        d = rw_design(controls,dict(o,kind="Expressway",one_way=False,smooth=0.),
                      links=old.get("links"),replace=old.get("replace","") if rid in rows else rid)
        if rid in rows:
            d["update"] = rid
        hosts[0] = ("@0",d["samples"],t)
        edits.append(d)
    return edits+rw_junction(x,z,o,hosts)


def rw_resolve(lines):
    """Resolve ports before terrain. Snap both sides to one XYZ vertex without planarizing flyovers."""
    by = {f["id"]:f for f in lines}
    aliases = {f["rw"]["replace"]:f["id"] for f in lines if f.get("rw") and f["rw"].get("replace")}
    state,split = {},collections.defaultdict(dict)
    def visit(f):
        rid = f["id"]
        if state.get(rid)==1:
            raise ValueError("Circular road attachment at "+rid)
        if rid in state:
            return state[rid]
        state[rid] = 1
        d = f.get("rw")
        if d:
            controls = [list(p) for p in d["controls"]]
            f["ports"] = [None,None]
            for j,link in enumerate(d["links"]):
                if not link:
                    continue
                name,frac,direction = link
                host = by.get(aliases.get(name,name))
                if not host:
                    continue
                hostpts = visit(host)
                p,t,k = rw_station(hostpts,frac)
                i = -j
                if len(controls[i])==5 and d["options"]["kind"] in RW_TYPES[3:8]:
                    arm = math.hypot(*controls[i][3:])
                    controls[i][3:] = [x*direction*arm for x in t]
                controls[i][:3] = p
                split[host["id"]][frac] = (k,p)
                f["ports"][j] = [host["id"],direction]
                host.setdefault("openings",[]).append((p[0],p[1],d["options"]["merge"],direction))
            pts = rw_curve(controls,d["options"],d["profile"])
            if d["profile"]!="Manual" and any(f["ports"]):
                stations = rw_lengths(pts)
                for j,port in enumerate(f["ports"]):
                    if port:
                        correction = controls[-j][2]-pts[-j][2]
                        run = min(stations[-1]*.5,max(10.,150*abs(correction)/d["options"]["grade"]))
                        for point,at in zip(pts,stations):
                            u = min(1.,abs(at-stations[-j])/run)
                            point[2] = min(60.,max(0.,point[2]+correction*(1-u*u*(3-2*u))))
            for j,port in enumerate(f["ports"]):
                if port:
                    pts[-j] = controls[-j][:3]
            f["sockets"] = [p[:2] if port else None for p,port in zip((pts[0],pts[-1]),f["ports"])]
            if d["options"]["kind"] in RW_TYPES[3:8]:
                links = [[port[0],link[1],port[1]] if port else None for port,link in zip(f["ports"],d["links"])]
                pts = rw_taper(pts,links,state,{p[0]:by[p[0]]["width"] for p in f["ports"] if p},d["options"]["merge"])
            f["pts"] = [(x,y,z) for x,z,y in pts]
            f["elevated"] = max(p[2] for p in pts)>.5
            f["handles"] = controls
        else:
            pts = [[x,z,y] for x,y,z in f["pts"]]
        state[rid] = pts
        return pts
    for f in lines:
        if f.get("rw"):
            visit(f)
    for rid,values in split.items():
        pts = list(state[rid])
        for _,(k,p) in sorted(values.items(),reverse=True):
            if min(math.dist(p[:2],q[:2]) for q in pts[k:k+2])>.001:
                pts.insert(k+1,p)
        by[rid]["pts"] = [(x,y,z) for x,z,y in pts]


RW_FINISH = ("surface","lights","signs","rails","barrier","paint","support","spacing","structure","span")


def rw_layout_key(text):
    if not text:
        return text
    data = json.loads(text)
    for row in data.get("roads",()):
        if not row.get("rw"):
            continue
        # Resolved world-space points and widths are already in tile_key.
        # Ignore serialization precision and redundant compatibility samples.
        for field in ("pts","ys"):
            row.pop(field,None)
        row["rw"].pop("controls",None)
        opts = row["rw"]["options"]
        for k in RW_FINISH:
            opts.pop(k,None)
    return json.dumps(data,sort_keys=True,separators=(",",":"))


def rw_lane_key(f):
    return tuple((k,v) for k,v in sorted(f["rw"]["options"].items()) if k not in RW_FINISH)


def rw_layout(f):
    o = f["rw"]["options"]
    a,b = (0,o["lanes"]) if o["one_way"] else (o["lanes"],)*2
    return a,b,o["lane"],(a-b)*o["lane"]/2,0.


def rw_traffic(f):
    # Optional sixth entry preserves the legacy 5-field lane layout for existing streets.
    o = f["rw"]["options"]
    return rw_layout(f)+(dict(converted=bool(f["rw"].get("replace")),ports=f["ports"],sockets=f.get("socket_xyz",[None,None]),bank=o["bank"],merge=o["merge"],ramp=o["kind"] in RW_TYPES[3:8]),)


def rw_vehicles(street,routes,P,choice):
    if not P["lay_vehicles"] or not P["lay_roads"]:
        return
    for f in routes:
        rid = f["id"]
        rng = random.Random("roadway:%s:%s"%(P["seed_dressing"],rid))
        graph = traffic_graph([(rid,f["width"],rw_traffic(f),f["pts"])])
        for (_,d,k),lanes in graph.items():
            for n,l in enumerate(lanes):
                s = rng.uniform(6,28)
                while s<l.length-6 and P["dens_vehicles"]>0:
                    pos,yaw = l.pose(s)
                    car = rng.choice(choice["car"]) if choice.get("car") else "car%d"%rng.randrange(4)
                    street["vehicles"].append(("%s_%d_v%d_%d_%d"%(rid,n,d,k,int(s)),car,pos,
                                               yaw+(LIB_YAW if choice.get("car") else 0.),(1,1,1)))
                    s += max(9.,rng.uniform(24,63)/P["dens_vehicles"])


def rw_filter(street,routes):
    """Cull generated street dressing under low decks. Preserve authored edits applied downstream."""
    out = dict(street)
    for layer,items in street.items():
        if not items or not (layer in ("trees","people","lights","furniture","micro","signals","utilities","promenade") or
                             layer.startswith(("veg:","kz:"))):
            continue
        p = np.asarray([it[2] for it in items],float)
        keep = np.ones(len(p),bool)
        height = 9. if layer in ("trees","lights","utilities") or layer.startswith(("veg:","kz:")) else 3.
        for f in routes:
            pts = np.asarray(f["pts"])
            w = f["width"]*.5+1.
            ids = np.where(keep & (p[:,0]>pts[:,0].min()-w)&(p[:,0]<pts[:,0].max()+w)&
                           (p[:,2]>pts[:,2].min()-w)&(p[:,2]<pts[:,2].max()+w))[0]
            if not len(ids):
                continue
            q = p[ids]
            for a,b in zip(pts,pts[1:]):
                ab = b-a
                u = np.clip(((q[:,::2]-a[::2]) @ ab[::2])/max(.001,ab[::2]@ab[::2]),0.,1.)
                diff = a+ab*u[:,None]-q
                keep[ids] &= (np.hypot(diff[:,0],diff[:,2])>w)|(diff[:,1]>height+f["rw"]["options"]["thickness"])
        out[layer] = [it for it,ok in zip(items,keep) if ok]
    return out


def rw_envelope(pts,width):
    left,right = [],[]
    for i,(x,z,h) in enumerate(pts):
        a,b = pts[max(i-1,0)],pts[min(i+1,len(pts)-1)]
        dx,dz = rw_unit(b[0]-a[0],b[1]-a[1])
        left.append([x+dz*width/2,z-dx*width/2,h])
        right.append([x-dz*width/2,z+dx*width/2,h])
    return left,right


def rw_checks(designs,existing=(),buildings=None):
    """Interactive design diagnostics. Test actual centreline crossings using interpolated heights."""
    warnings,marks,grade,clear = set(),[],0.,None
    existing = list(existing)
    others = list(existing)
    for d in designs:
        o,pts = d["options"],d["samples"]
        p = np.array(pts)
        v = np.diff(p,axis=0)
        l = np.maximum(.001,np.hypot(v[:,0],v[:,1]))
        g = float(np.max(np.abs(v[:,2])/l))*100
        grade = max(g,grade)
        if g>o["grade"]+.1:
            warnings.add("Grade above target")
        if len(v)>1:
            ang = np.arccos(np.clip((v[1:,:2]*v[:-1,:2]).sum(1)/l[1:]/l[:-1],-1,1))
            if ((l[1:]+l[:-1])*.5/np.maximum(ang,.00001)).min()<o["radius"]*.75:
                warnings.add("Tight bend")
        hosts = {a[0] for a in d["links"] if a}
        lo,hi = p[:,:2].min(0),p[:,:2].max(0)
        for key,q,thick in others:
            if key==d.get("replace") or len(q)<2:
                continue
            q = np.asarray(q)
            if np.any(q[:,:2].min(0)>hi) or np.any(q[:,:2].max(0)<lo):
                continue
            # Reject non-overlapping segment boxes before interpolating the two elevations.
            start,end = q[:-1],q[1:]
            take = (np.minimum(start[:,:2],end[:,:2])<=hi).all(1) & (np.maximum(start[:,:2],end[:,:2])>=lo).all(1)
            for a,b in zip(start[take],end[take]):
                dx,dz,dy = b-a
                det = v[:,0]*dz-v[:,1]*dx
                x,z = (a[:2]-p[:-1,:2]).T
                t = np.where(abs(det)>.000001,det,1.)
                u,r = (x*dz-z*dx)/t,(x*v[:,1]-z*v[:,0])/t
                for j in np.where((abs(det)>.000001)&(u>=0)&(u<=1)&(r>=0)&(r<=1))[0]:
                    hit = p[j]+v[j]*u[j]
                    if min(math.dist(hit[:2],pt[:2]) for pt in (p[0],p[-1]))<1 and (key in hosts or d.get("group")):
                        continue
                    delta = hit[2]-a[2]-r[j]*dy
                    gap = abs(delta)-(o["thickness"] if delta>=0 else thick)
                    clear = gap if clear is None else min(clear,gap)
                    if gap<o["clearance"]:
                        warnings.add("Check crossing")
                        marks.append(hit.tolist())
        if buildings is not None and len(buildings["c"]):
            c = buildings["c"]
            radii = np.linalg.norm(buildings["wd"],axis=1)*.5+rw_width(o)*.5
            ids = np.where((~buildings["gone"]) & (c+radii[:,None]>=lo).all(1)&(c-radii[:,None]<=hi).all(1))[0]
            if len(ids):
                for i,ab in enumerate(v):
                    u = np.clip((c[ids]-p[i,:2])@ab[:2]/l[i]**2,0,1)
                    h = p[i,2]+u*ab[2]
                    hit = (np.linalg.norm(c[ids]-p[i,:2]-u[:,None]*ab[:2],axis=1)<radii[ids]) & (h<buildings["h"][ids]+o["thickness"])
                    if hit.any():
                        warnings.add("Building envelope")
                        marks.append((p[i]+u[np.argmax(hit)]*ab).tolist())
                        break
        others.append(("@"+str(len(others)-len(existing)),p,o["thickness"]))
    return dict(grade=grade,clearance=clear,marks=marks,warnings=sorted(warnings))


_RW_CACHE = collections.OrderedDict()
RW_STATS = dict(built=0,reused=0)


def rw_build(stage,path,f,root,lines,ground):
    """Road-granular USD cache, including terrain contact and conflicts at each pier."""
    pts = f["pts"]
    o = f["rw"]["options"]
    w = f["width"]
    s = rw_lengths([(p[0],p[2]) for p in pts])
    length = s[-1]
    if length<.1:
        return
    thickness = o["thickness"]
    left,right = rw_envelope([(x,z,y) for x,y,z in pts],2.)
    normals = [(b[0]-a[0],b[1]-a[1]) for a,b in zip(left,right)]
    bank = math.tan(math.radians(o["bank"]))
    lift = .095 if o["kind"] in RW_TYPES[3:8] else .073

    def at(d,lateral=0.,height=0.):
        j = max(0,min(len(s)-2,bisect.bisect_right(s,d)-1))
        u = (d-s[j])/max(.00001,s[j+1]-s[j])
        x,y,z = (a+(b-a)*u for a,b in zip(pts[j],pts[j+1]))
        nx,nz = rw_unit(*(a+(b-a)*u for a,b in zip(normals[j],normals[j+1])))
        return (x+lateral*nx,y+height+lift+lateral*bank,z+lateral*nz)

    # Support locations follow the span rather than each tessellation vertex.
    bridge = o["kind"]=="Bridge"
    span = min(length,o["span"])
    u0,u1 = .5*(length-span),.5*(length+span)
    stations = list(np.arange(o["spacing"]*.5,length,o["spacing"])) if f["elevated"] else []
    if bridge:
        stations = [v for v in stations if v<u0-4 or v>u1+4]+[u0,u1]
    piers = []
    xmin,xmax = min(p[0] for p in pts),max(p[0] for p in pts)
    zmin,zmax = min(p[2] for p in pts),max(p[2] for p in pts)
    nearby = [other for other in lines if other is not f and
              max(p[0] for p in other["pts"])+other["width"]>=xmin and
              min(p[0] for p in other["pts"])-other["width"]<=xmax and
              max(p[2] for p in other["pts"])+other["width"]>=zmin and
              min(p[2] for p in other["pts"])-other["width"]<=zmax] if stations else []
    for d in stations:
        x,y,z = at(d,0,-thickness)
        base = float(ground(x,z)) if ground else 0.
        if y-base<1.1:
            continue
        if any(min(a[1],b[1])<y and _seg_dist((x,z),a[::2],b[::2])<other["width"]/2+1.8
               for other in nearby for a,b in zip(other["pts"],other["pts"][1:])):
            continue
        piers.append((d,base))
    key = (path,root,tuple(pts),repr(o),repr(f.get("ports")),repr(f.get("openings")),tuple(piers),f["rw"].get("group"))
    layer = stage.GetEditTarget().GetLayer()
    UsdGeom.Scope.Define(stage,str(Sdf.Path(path).GetParentPath()))
    if key in _RW_CACHE:
        _RW_CACHE.move_to_end(key)
        Sdf.CreatePrimInLayer(layer,Sdf.Path(path).GetParentPath())
        Sdf.CopySpec(_RW_CACHE[key],path,layer,path)
        RW_STATS["reused"] += 1
        return
    RW_STATS["built"] += 1
    def material(where,name):
        UsdShade.MaterialBindingAPI.Apply(stage.GetPrimAtPath(where)).Bind(UsdShade.Material.Get(stage,root+"/Looks/"+name))

    prim = UsdGeom.Xform.Define(stage,path).GetPrim()
    prim.SetCustomDataByKey("metropolaris",dict(id=f["id"],kind=o["kind"],width=w,lanes=o["lanes"],
                                               group=f["rw"].get("group",""),structure=o["structure"]))
    half = w*.5
    # One continuous banked deck, with a modelling-purpose version for the viewport.
    def strip(name,lo,hi,y,mat,purpose=None,solid=False,stride=1):
        st = s[:-1:stride]+[length]
        vertices = [at(d,t,y) for d in st for t in (lo,hi)]
        ids = [i+k for i in range(0,len(vertices)-2,2) for k in (0,1,3,2)]
        if solid:
            n = len(vertices)
            vertices.extend([at(d,t,y-thickness) for d in st for t in (lo,hi)])
            ids += [k+n for k in reversed(ids)]
            for j in range(0,n-2,2):
                ids.extend([j,j+2,j+n+2,j+n,j+1,j+n+1,j+n+3,j+3])
            ids.extend([0,n,n+1,1,n-2,n-1,2*n-1,2*n-2])
        sub = path+"/"+name
        mesh = _mesh(stage,sub,vertices,[4]*(len(ids)//4),ids)
        if purpose:
            UsdGeom.Imageable(mesh).CreatePurposeAttr(purpose)
        material(sub,mat)
    mat = dict(Asphalt="rwAsphalt",Concrete="concrete",Weathered="rwWeathered")[o["surface"]]
    strip("Deck",-half,half,0,mat,"render",True)
    strip("Preview",-half,half,0,mat,"proxy",True,3)
    # Individual members are transforms of shared unit-box prototypes.
    members = collections.defaultdict(list)
    def beam(name,mat,a,b,depth=.18,width=None,detail=False):
        x,y,z = (j-i for i,j in zip(a,b))
        L = math.dist(a,b)
        if L<.001:
            return
        yaw = math.atan2(-z,x)
        roll = math.atan2(y,math.hypot(x,z))
        # The library cube has a base pivot. Place it on the rotated lower face.
        r = .5*depth*math.sin(roll)
        origin = ((a[0]+b[0])*.5+r*math.cos(yaw),(a[1]+b[1])*.5-.5*depth*math.cos(roll),
                  (a[2]+b[2])*.5-r*math.sin(yaw))
        items = members[name,mat,detail]
        items.append(("%s_%s_%d"%(f["id"],name,len(items)),0,origin,yaw,(L,depth,width or depth),(0.,roll)))
    for d,base in piers:
        x,y,z = at(d,0,-thickness-.42)
        # A two-stage pier allows a distinct support height without floating the deck.
        shaft = min(y,base+o["support"])
        beam("Piers","concrete",(x,base-.25,z),(x,shaft,z),1.65,2.35)
        if shaft<y:
            beam("Piers","concrete",(x,shaft,z),(x,y,z),1.35,1.85)
        beam("Caps","concrete",at(d,-half*.84,-thickness-.39),at(d,half*.84,-thickness-.39),.82,2.55)
    if o["paint"]:
        for side in (-1,1):
            off = side*(half-o["shoulder"]-.1)
            strip("Edge"+str(side+1),off-.07,off+.07,.026,"rwWhite","render")
        if not o["one_way"]:
            strip("Divider",-.12,.12,.027,"rwGold","render")
        for j in range(1,o["lanes"]):
            for side in ([1] if o["one_way"] else [-1,1]):
                off = side*(j*o["lane"]-(o["lanes"]*o["lane"]*.5 if o["one_way"] else 0.))
                for d in np.arange(2,length-3,10):
                    beam("Dashes","rwWhite",at(d,off,.03),at(d+3,off,.03),.018,.14,True)
    def opening(d,side):
        if any(p and abs(d-end)<o["merge"]*.65 for p,end in zip(f["ports"],(0,length))):
            return True
        x,_,z = at(d)
        return any(sign==side and math.hypot(x-p,z-q)<max(14,run) for p,q,run,sign in f.get("openings",()))
    for a,b in zip(s,s[1:]):
        if o["barrier"] and not o["one_way"]:
            beam("Median","concrete",at(a,0,.43),at(b,0,.43),.86,.44)
        for side in (-1,1):
            offset = side*(half-.17)
            if f["elevated"]:
                beam("Fascia","concrete",at(a,offset,-thickness*.54),at(b,offset,-thickness*.54),thickness,.42)
            if o["rails"] and not opening(.5*(a+b),side):
                beam("Guard","metal",at(a,offset,.81),at(b,offset,.81),.26,.18,True)
                beam("Posts","metal",at(a,offset),at(a,offset,.8),.115,.13,True)
    if o["lights"]:
        for j,d in enumerate(np.arange(19,length-3,45)):
            off = (half-.32)*(-1 if j%2 else 1)
            if opening(d,1 if off>0 else -1):
                continue
            beam("Lighting","metal",at(d,off),at(d,off,8),.16,detail=True)
            beam("Lighting","metal",at(d,off,8),at(d,off*.55,8.45),.12,detail=True)
            beam("Luminaires","rwLamp",at(d,off*.55,8.35),at(d,off*.55,8.5),.52,1.1,True)
    if o["signs"] and length>50:
        for d in np.arange(min(50,length*.33),length-10,350):
            for side in (-1,1):
                beam("Gantry","metal",at(d,side*(half-.42)),at(d,side*(half-.42),7.8),.23,detail=True)
            beam("Gantry","metal",at(d,-half,7.75),at(d,half,7.75),.27,detail=True)
            beam("Panels","rwGreen",at(d,-.32*half,7.3),at(d,.86*half,7.3),2.,.25,True)
            for k in (.08,.44):
                for j in (-1,1):
                    beam("Arrows","rwWhite",at(d-.17,k*half,6.78),at(d-.17,k*half+j*.4,7.24),.115,.09,True)
    if bridge:
        style = o["structure"]
        high = o["support"]
        for side in (-1,1):
            edge = side*(half-.22)
            def pt(t,y):
                return at(u0+span*t,edge,y)
            if style in ("Suspension","Cable-stayed"):
                for t in (0.,1.):
                    beam("Pylons","concrete",pt(t,-thickness),pt(t,high),1.45,1.65)
                    if side==1:
                        beam("Crossbeam","concrete",pt(t,high*.87),at(u0+span*t,-edge,high*.87),1.4)
                    if style=="Suspension":
                        anchor = u0-span*.29 if not t else u1+span*.29
                        beam("Backstay","metal",pt(t,high),at(max(0,min(length,anchor)),edge),.32)
            n = max(10,min(96,int(span/7)))
            for j in range(n):
                a,b = j/n,(j+1)/n
                if style=="Girder":
                    for offset in (.35,.81):
                        beam("Girders","metal",at(u0+a*span,edge*offset,-thickness-.49),
                             at(u0+b*span,edge*offset,-thickness-.49),1.,.56)
                elif style=="Truss":
                    y = min(high,span*.08)
                    beam("Chord","metal",pt(a,y),pt(b,y),.42)
                    beam("Web","metal",pt(a,y*(j%2)),pt(b,y*(1-j%2)),.28)
                    beam("Web","metal",pt(a,0),pt(a,y),.22)
                elif style in ("Arch","Suspension"):
                    def rise(t):
                        return high*(4*t*(1-t) if style=="Arch" else .19+.81*(2*t-1)**2)
                    beam("Rib","metal",pt(a,rise(a)),pt(b,rise(b)),.82 if style=="Arch" else .38)
                    beam("Hangers","metal",pt(a,0),pt(a,rise(a)),.12)
                else:
                    t = (j+.5)/n
                    beam("Stays","rwWhite",pt(t,0),pt(round(t),high*(.61+.78*min(t,1-t))),.155)
    for (name,mat,detail),items in members.items():
        sub = path+"/"+name
        inst = _cube_instancer(stage,sub,items)
        material(sub,mat)
        if detail:
            UsdGeom.Imageable(inst).CreatePurposeAttr("render")
    snapshot = Sdf.Layer.CreateAnonymous("road.usda")
    Sdf.CreatePrimInLayer(snapshot,Sdf.Path(path).GetParentPath())
    Sdf.CopySpec(layer,path,snapshot,path)
    _RW_CACHE[key] = snapshot
    if len(_RW_CACHE)>192:
        _RW_CACHE.popitem(last=False)



def rw_grade_ground(routes,X,Y,Z):
    """Feather cut and fill under low, banked carriageways without raising riverbeds to viaducts."""
    xx,zz = X.ravel(),Z.ravel()
    extent = X.min(),Z.min(),X.max(),Z.max()
    for f in routes:
        w = f["width"]*.5
        bank = math.tan(math.radians(f["rw"]["options"]["bank"]))
        pad = w+9.
        for i,(p,q) in enumerate(zip(f["pts"],f["pts"][1:])):
            if min(f["profile_y"][i:i+2])>1.5:
                continue
            if (max(p[0],q[0])+pad<extent[0] or min(p[0],q[0])-pad>extent[2] or
                max(p[2],q[2])+pad<extent[1] or min(p[2],q[2])-pad>extent[3]):
                continue
            dx,dz = q[0]-p[0],q[2]-p[2]
            L = max(.001,math.hypot(dx,dz))
            x,z = xx-p[0],zz-p[2]
            t = np.clip((x*dx+z*dz)/L**2,0,1)
            fall = np.clip((pad-np.hypot(x-t*dx,z-t*dz))/9,0,1)
            high = p[1]+t*(q[1]-p[1])+bank*(z*dx-x*dz)/L
            Y.flat[:] = Y.ravel()+fall*np.minimum(.0,high-Y.ravel())


def rw_walks(items,routes,width):
    """Break the basic sidewalk ribbons at low approaches. Detailed paving uses the same corridors."""
    low = [(a,b,g["width"]*.5+width*.5) for g in routes
           for a,b,ya,yb in zip(g["pts"],g["pts"][1:],g["profile_y"],g["profile_y"][1:]) if min(ya,yb)<2.5]
    if not low or not items:
        return items
    a,b,w = (np.asarray(values) for values in zip(*low))
    lo,hi = np.minimum(a,b)[:,::2]-w[:,None],np.maximum(a,b)[:,::2]+w[:,None]
    out = []
    for sid,line in items:
        xy = np.asarray(line)[:,::2]
        mask = (lo<=xy.max(0)).all(1)&(hi>=xy.min(0)).all(1)
        if not mask.any():
            out.append((sid,line))
            continue
        q = np.asarray(_densify3(line,1.))
        delta = q[:,None,::2]-a[mask,::2]
        v = (b[mask]-a[mask])[:,::2]
        t = np.clip((delta*v).sum(2)/np.maximum(.0001,(v*v).sum(1)),0,1)
        ok = (np.linalg.norm(delta-t[:,:,None]*v,axis=2)>w[mask]).all(1)
        for i,j in np.flatnonzero(np.diff(np.r_[False,ok,False])).reshape(-1,2):
            if j-i>=2:
                out.append((sid,q[i:j].tolist()))
    return out
