"""Shot-local lane traffic for the Metropolaris city. Embedded in the HDA PythonModule."""
import bisect
import collections
import hashlib
import json
import math
import os
import random
import re
import tempfile

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, Vt


def _road_key(point):
    return tuple(round(v, 2) for v in point)


class TrafficLane:
    def __init__(self, points, end, road, direction, number):
        self.points = points
        self.end = end
        self.road = road
        self.direction = direction
        self.number = number
        self.dist = [0.]
        for a, b in zip(points, points[1:]):
            self.dist.append(self.dist[-1] + math.dist(a, b))
        self.length = self.dist[-1]
        self.next = []
        self.signal = None
        self.crossing = False
        self.stop_margin = .1

    def pose(self, distance):
        i = min(len(self.points) - 2, max(0, bisect.bisect_right(self.dist, distance) - 1))
        a, b = self.points[i:i+2]
        u = min(1., max(0., (distance - self.dist[i]) / max(.0001, self.dist[i+1] - self.dist[i])))
        return tuple(x + u*(y-x) for x, y in zip(a, b)), math.atan2(a[2]-b[2], b[0]-a[0])

    def project(self, pos):
        best = (float("inf"), 0.)
        for i, (a, b) in enumerate(zip(self.points, self.points[1:])):
            v = tuple(y-x for x, y in zip(a, b))
            length = self.dist[i+1] - self.dist[i]
            u = min(1., max(0., sum((p-x)*d for p, x, d in zip(pos, a, v)) / max(.00001, length**2)))
            error = sum((p-x-u*d)**2 for p, x, d in zip(pos, a, v))
            best = min(best, (error, self.dist[i] + u*length))
        return best


def traffic_graph(roads, sidewalk=3., street_info=None):
    """Split polylines at shared XYZ vertices, then connect matching directional lanes."""
    meta = {r:layout[5] for r,_,layout,_ in roads if len(layout)>5}
    layouts = {r:layout for r,_,layout,_ in roads}
    ports = collections.defaultdict(set)
    for r,_,layout,pts in roads:
        for j,port in enumerate(meta.get(r,{}).get("ports",())):
            if port:
                at = _road_key(meta[r]["sockets"][j] or pts[-j])
                ports[at].update((port[0],r))
    vertices = collections.Counter()
    for road_id, _, _, pts in roads:
        # Only ground streets and explicitly linked ports generate junctions.
        if road_id not in meta or meta[road_id].get("converted"):
            vertices.update(set(map(_road_key, pts)))
    arms = collections.defaultdict(set)
    starts = collections.defaultdict(list)
    by_road = collections.defaultdict(list)
    lanes = []
    widths = {road: width for road, width, _, _ in roads}
    # Match the zebra and stop paint even on oblique streets of unequal width.
    spans = {}
    cuts_by_road = {}
    ground = []
    for r, w, layout, pts in roads:
        _, seam, elevated = (street_info or {}).get(r, ("", "", False))
        if r not in meta and not elevated:
            ground.append(dict(id=r, width=w, pts=pts, kind="road", elevated=False,
                               src=seam + "@" if seam else ""))
    for g,n,cum,s0,s1,j0,j1 in _road_spans(ground,sidewalk,cuts_by_road):
        i,j = cuts_by_road[g["id"]][n:n+2]
        for d,k,trim in ((1,j,cum[j]-s1),(-1,i,s0-cum[i])):
            spans[g["id"], d, k] = (n,trim)
    for road, width, layout, pts in roads:
        back, forward, pitch, split, parking = layout[:5]
        spec = meta.get(road,{})
        bank = math.tan(math.radians(spec.get("bank",0)))
        cuts = [i for i, p in enumerate(pts) if i in (0, len(pts)-1) or (road in ports.get(_road_key(p),()) or ((not spec or spec.get("converted")) and vertices[_road_key(p)]>1))]
        for first, last in zip(cuts, cuts[1:]):
            # Count physical approaches even when OSM allows only two exits.
            arms[_road_key(pts[first])].add(_road_key(pts[first+1]))
            arms[_road_key(pts[last])].add(_road_key(pts[last-1]))
            for direction, lane_count in ((1, forward), (-1, back)):
                path = pts[first:last+1][::direction]
                start, end = _road_key(path[0]), _road_key(path[-1])
                entry = (first==0 if direction==1 else last==len(pts)-1)
                exit_port = (last==len(pts)-1 if direction==1 else first==0)
                sockets = spec.get("sockets",(None,None))[::direction]
                if entry and sockets[0]:
                    start = _road_key(sockets[0])
                if exit_port and sockets[-1]:
                    end = _road_key(sockets[-1])
                # Inset both lane ends to leave room for a tangent-continuous junction curve.
                for number in range(lane_count):
                    offset = direction * split + pitch * (number + .5)
                    points = []
                    for i, (x, y, z) in enumerate(path):
                        a, b = path[max(0, i-1)], path[min(len(path)-1, i+1)]
                        length = math.hypot(b[0]-a[0], b[2]-a[2])
                        if length < .001:
                            continue
                        dx, dz = (b[0]-a[0])/length, (b[2]-a[2])/length
                        inset = min(width*.55, length*.23) if i in (0, len(path)-1) else 0.
                        if i == len(path)-1:
                            inset = -inset
                        lift = (.095 if spec["ramp"] else .073)+direction*bank*offset if spec else .06+min(.02,width*.0005)
                        points.append((x-dz*offset+dx*inset, y+lift+(b[1]-a[1])*inset/length, z+dx*offset+dz*inset))
                    if len(points)<2:
                        continue
                    lane = TrafficLane(points, end, road, direction, number)
                    lane.span, lane.trim = spans.get((road,direction,last if direction==1 else first), (None,None))
                    lane.start = start
                    lane.entry = spec.get("ports",[None,None])[0 if direction==1 else 1] if entry else None
                    lane.exit = spec.get("ports",[None,None])[1 if direction==1 else 0] if exit_port else None
                    if direction<0:
                        lane.entry,lane.exit = ([p[0],-p[1]] if p else None for p in (lane.entry,lane.exit))
                    starts[start].append(lane)
                    lanes.append(lane)
                    by_road[road, direction, number].append(lane)
    for lane in lanes:
        outgoing = starts[lane.end]
        groups = collections.defaultdict(list)
        for target in outgoing:
            # A deck can only turn at an explicit port. Merge to/from the outer lane.
            if target.road != lane.road and (target.road in meta or lane.road in meta):
                street_link = all(r not in meta or meta[r].get("converted") for r in (lane.road,target.road))
                if not (lane.exit or target.entry or street_link):
                    continue
                if lane.exit:
                    if (tuple(lane.exit)!=(target.road,target.direction) or
                            meta[lane.road]["ramp"] and target.number!=layouts[target.road][int(target.direction>0)]-1):
                        continue
                if target.entry:
                    if (tuple(target.entry)!=(lane.road,lane.direction) or
                            meta[target.road]["ramp"] and lane.number!=layouts[lane.road][int(lane.direction>0)]-1):
                        continue
            groups[target.road, target.direction, target.end].append(target)
        options = [min(group, key=lambda t:abs(t.number-lane.number)) for group in groups.values()]
        # Opposite direction of the same road is a U-turn, allowed only at a dead end.
        lane.next = [t for t in options if (t.road, t.direction)!=(lane.road, -lane.direction)] or options
        if (lane.road not in meta or meta[lane.road].get("converted")) and lane.end not in ports and (len(groups)>=3 or len(arms[lane.end]) >= 3):
            lane.crossing = True
            _, yaw = lane.pose(lane.length)
            lane.signal = int(abs(math.sin(yaw)) > abs(math.cos(yaw)))
            # Keep the front bumper behind the painted bar and the crossing.
            curb = max((widths[t.road] for t in options), default=widths[lane.road]) / 2
            end = lane.points[-1]
            inset = abs((end[0] - lane.end[0]) * math.cos(yaw) - (end[2] - lane.end[2]) * math.sin(yaw))
            trim = lane.trim if lane.trim is not None else curb + sidewalk
            # 1.2 m to the stripe center, .2 m half-stripe, 2.35 m half-car and .45 m buffer.
            lane.stop_margin = min(lane.length * .85, max(.1, trim + 4.2 - inset))
    return by_road


def _traffic_turn(source, target):
    a, yaw = source.pose(source.length)
    b, end_yaw = target.pose(0)
    arm = max(1., math.dist(a, b)*.5)
    p = (a[0]+arm*math.cos(yaw), a[1], a[2]-arm*math.sin(yaw))
    q = (b[0]-arm*math.cos(end_yaw), b[1], b[2]+arm*math.sin(end_yaw))
    points = []
    for i in range(13):
        u = i/12
        v = 1-u
        points.append(tuple(v**3*x+3*v*v*u*y+3*v*u*u*z+u**3*w for x, y, z, w in zip(a, p, q, b)))
    curve = TrafficLane(points, source.end, source.road, source.direction, source.number)
    curve.next = [target]
    return curve


def traffic_light(group, seconds, phase):
    """0 red, 1 amber, 2 green. One second of all-red at each handover."""
    t = (seconds + group*phase) % (2*phase)
    return 2 if t < phase-3 else 1 if t < phase-1 else 0


class TrafficDriver:
    def __init__(self, name, lane, distance, speed, seed):
        self.name, self.lane, self.s = name, lane, distance
        self.rng = random.Random("%s:traffic:%s" % (seed, name))
        self.cruise = speed*self.rng.uniform(.85, 1.0)
        self.speed = self.cruise
        self.target = None
        self.turning = False
        self.committed = False


def traffic_step(drivers, dt, seconds, standard, phase, turns):
    queues = collections.defaultdict(list)
    busy = set()
    merging = set()
    for car in drivers:
        queues[car.lane].append(car)
        if car.turning or car.committed:
            busy.add(car.lane.end)
            merging.add(car.lane.next[0] if car.turning else car.target)
    gaps = {}
    entrance = {}
    for queue in queues.values():
        queue.sort(key=lambda c:c.s)
        entrance[queue[0].lane] = queue[0].s
        for follower, leader in zip(queue, queue[1:]):
            gaps[follower] = max(0., leader.s-follower.s-6.5)
    for car in drivers:
        lane = car.lane
        if car.target is None and lane.next:
            car.target = car.rng.choice(lane.next)
        left = lane.length-car.s
        gap = gaps.get(car, float("inf")) if standard else float("inf")
        blocked = car.target is None
        if standard and not car.turning and car.target and not car.committed:
            state = 2 if lane.signal is None else traffic_light(lane.signal, seconds, phase)
            room = left - lane.stop_margin
            # Decide once at amber. A driver unable to brake comfortably clears the junction.
            dilemma = (state == 1 and car.speed > 1. and room < .45*car.speed + car.speed**2/7.
                       and room < 1.8*car.speed)
            blocked = (state == 0 or (state == 1 and not dilemma) or car.target in merging
                       or (lane.crossing and lane.end in busy) or entrance.get(car.target, float("inf")) < 7)
            if lane.crossing and not blocked and (dilemma or room <= min(gap, car.speed*dt + 2*dt*dt)):
                car.committed = True
                busy.add(lane.end)
                merging.add(car.target)
        if blocked:
            gap = min(gap, max(0., left-lane.stop_margin))
        desired = min(car.cruise, math.sqrt(5.*gap), gap/1.1)
        if blocked and gap < .08:
            desired = 0.
        car.speed = max(car.speed-4.*dt, min(car.speed+2.*dt, desired))
        step = min(gap, car.speed*dt)
        if step < car.speed*dt:
            car.speed = step/dt
        car.s += step
        if car.s >= lane.length and car.target and not blocked:
            target = car.target
            if car.turning:
                car.lane = target
                entrance[target] = 0.
            else:
                key = (lane, target)
                if key not in turns:
                    turns[key] = _traffic_turn(lane, target)
                car.lane = turns[key]
                busy.add(lane.end)
                merging.add(target)
            car.s = min(car.lane.length, car.s-lane.length)
            car.turning = not car.turning
            car.committed = False
            car.target = None

def traffic_pick_positions(node, frame):
    """Displayed positions for ray tests. Author edits against the stable scatter positions."""
    stage = node.stage()
    root = node.evalParm("city_root").rstrip("/")
    cache_key = (node.cookCount(), frame)
    cached = node.cachedUserData("traffic_pick")
    if cached and cached[0] == cache_key:
        return cached[1]
    positions = {}
    tiles = stage.GetPrimAtPath(root + "/Tiles")
    paths = [t.GetPath().AppendPath("Dressing/Vehicles") for t in tiles.GetChildren()] if tiles else []
    paths.append(root + "/Merged/Vehicles")
    xf = UsdGeom.XformCache(frame)
    for path in paths:
        prim = stage.GetPrimAtPath(path)
        if not prim or not prim.IsActive() or UsdGeom.Imageable(prim).ComputeVisibility(frame) == "invisible":
            continue
        pi = UsdGeom.PointInstancer(prim)
        hidden = set(pi.GetInvisibleIdsAttr().Get(frame) or ())
        matrix = xf.GetLocalToWorldTransform(prim)
        positions.update((name, tuple(matrix.Transform(Gf.Vec3d(point))))
                         for name, ident, point in zip(prim.GetAttribute("metropolaris:instanceIds").Get(),
                                                       pi.GetIdsAttr().Get(), pi.GetPositionsAttr().Get(frame))
                         if ident not in hidden)
    node.setCachedUserData("traffic_pick", (cache_key, positions))
    return positions


def cook_traffic(lop):
    import hou
    import loputils
    node = lop.parent()
    mode = node.parm("traffic_mode").evalAsString()
    if mode == "off":
        return
    start, end = (node.evalParm(k) for k in ("traffic_start", "traffic_end"))
    if end < start or end-start > 2400:
        raise hou.NodeError("Traffic shot range must span 0 to 2400 frames.")
    root = node.evalParm("city_root").rstrip("/")
    speed = max(.1, min(70., node.evalParm("traffic_speed")/3.6))
    phase = max(5., node.evalParm("traffic_phase"))
    seed = node.evalParm("traffic_seed")
    stride = max(1, min(12, node.evalParm("traffic_stride")))
    fps = hou.fps()
    stage = lop.editableStage()
    city = stage.GetPrimAtPath(root)
    if not city:
        return
    data = city.GetAttribute("metropolaris:trafficRoads").Get()
    if not data:
        return
    # Hash only lane and placement inputs. A lighting or building edit can reuse the shot.
    cache_dir = node.evalParm("traffic_cache").strip()
    sidewalk = node.evalParm("sidewalk")
    info = json.loads(city.GetAttribute("metropolaris:streetInfo").Get() or "{}")
    geometry = sorted((k, seam, elev) for k, (_, seam, elev) in info.items() if seam or elev)
    signature = hashlib.sha256(repr((9, geometry, root, mode, start, end, speed, phase, seed, stride, fps, sidewalk)).encode())
    signature.update(data.encode())
    sources = []
    tiles = city.GetChild("Tiles")
    merged = city.GetChild("Merged")
    parents = [t.GetChild("Dressing") for t in tiles.GetChildren()] if tiles else []
    parents.append(merged)
    xforms = UsdGeom.XformCache()
    for parent in parents:
        if not parent or not parent.IsActive():
            continue
        prim = parent.GetChild("Vehicles")
        if not prim or not prim.IsActive() or not prim.IsA(UsdGeom.PointInstancer):
            continue
        if UsdGeom.Imageable(prim).ComputeVisibility() == "invisible":
            continue
        pi = UsdGeom.PointInstancer(prim)
        xf = xforms.GetLocalToWorldTransform(prim)
        names = list(prim.GetAttribute("metropolaris:instanceIds").Get() or ())
        signature.update(repr((str(prim.GetPath()), names, xf)).encode())
        for attr in (pi.GetPositionsAttr(), pi.GetOrientationsAttr(), pi.GetScalesAttr(),
                     pi.GetIdsAttr(), pi.GetInvisibleIdsAttr()):
            value = attr.Get()
            if value:
                signature.update(np.asarray(value).tobytes())
        sources.append((prim, pi, names, xf))
    key = signature.hexdigest()
    filename = os.path.join(cache_dir, "traffic_"+key+".usdc") if cache_dir else None
    if filename and os.path.isfile(filename):
        cached_layer = Sdf.Layer.FindOrOpen(filename)
        if cached_layer:
            lop.addSubLayer(cached_layer.identifier)
            return
    cached = node.cachedUserData("traffic_shot")
    if not filename and cached and cached[0] == key:
        lop.addSubLayer(cached[1].identifier)
        return
    graph = traffic_graph(json.loads(data), sidewalk, info)
    layer = loputils.createPythonLayer(lop)
    shot = Usd.Stage.Open(layer)
    # Otherwise USD rescales frame numbers from the default 24 fps on composition.
    shot.SetTimeCodesPerSecond(fps)
    batches, drivers = [], []
    for prim, pi, names, xf in sources:
        positions = pi.GetPositionsAttr().Get()
        rotations = pi.GetOrientationsAttr().Get()
        hidden = set(pi.GetInvisibleIdsAttr().Get() or ())
        ids = pi.GetIdsAttr().Get()
        inv = xf.GetInverse()
        entries = []
        for i, name in enumerate(names):
            if hidden and ids[i] in hidden:
                continue
            match = re.fullmatch(r"(.+)_\d+_v(-?1)_(\d+)_\d+", name)
            if not match:
                continue
            rid, direction = match.group(1), int(match.group(2))
            lanes = graph.get((rid, direction, int(match.group(3))))
            if not lanes:
                continue
            world = xf.Transform(Gf.Vec3d(positions[i]))
            _, distance, lane = min(((*l.project(world), l) for l in lanes), key=lambda r:r[0])
            car = TrafficDriver(name, lane, distance, speed, seed)
            yaw = lane.pose(distance)[1]
            entries.append((i, car, yaw, rotations[i]))
            drivers.append(car)
        if entries:
            pad = Gf.Vec3f(10.*max((max(v) for v in pi.GetScalesAttr().Get()), default=1.))
            animated = UsdGeom.PointInstancer(shot.OverridePrim(prim.GetPath()))
            batches.append((animated, positions, rotations, inv, entries, pad))
    shot.OverridePrim(root).SetCustomDataByKey("metropolaris:traffic",
        dict(mode=mode, first=start, last=end, drivers=len(drivers), sampleEvery=stride))
    # The last LOP reads this compact table. Model and sign changes never resimulate the shot.
    if mode == "standard":
        shot.OverridePrim(root).CreateAttribute("metropolaris:approaches", Sdf.ValueTypeNames.String).Set(
            json.dumps(signal_approaches(graph),separators=(",",":")))
    drivers.sort(key=lambda c:c.name)
    turns = {}
    tick = 0
    previous = {}
    for frame in (list(range(start, end, stride))+[end] if drivers else []):
        seconds = (frame-start)/fps
        sample_tick = seconds * 12.
        target_tick = math.ceil(sample_tick - 1e-9)
        while tick < target_tick:
            if tick + 1 == target_tick:
                previous = {car: car.lane.pose(car.s) for car in drivers}
            traffic_step(drivers, 1./12, tick/12., mode == "standard", phase, turns)
            tick += 1
        for pi, positions, rotations, inv, entries, pad in batches:
            for i, car, initial, orient in entries:
                pos, yaw = car.lane.pose(car.s)
                rewind = tick - sample_tick
                if rewind > 1e-8:
                    last, heading = previous[car]
                    pos = tuple(b + rewind * (a-b) for a,b in zip(last,pos))
                    yaw += rewind * math.remainder(heading - yaw, 2*math.pi)
                positions[i] = Gf.Vec3f(inv.Transform(Gf.Vec3d(*pos)))
                half = (yaw-initial)*.5
                rotations[i] = Gf.Quath(math.cos(half), Gf.Vec3h(0, math.sin(half), 0))*orient
            pi.CreatePositionsAttr().Set(positions, frame)
            pi.CreateOrientationsAttr().Set(rotations, frame)
            # Keep bounds valid even when an initially tiled driver crosses the whole city.
            extent = UsdGeom.PointBased.ComputeExtent(positions)
            pi.CreateExtentAttr().Set([extent[0]-pad, extent[1]+pad], frame)
    if filename:
        os.makedirs(cache_dir, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=cache_dir, suffix=".usdc", delete=False) as temp:
            temp_path = temp.name
        try:
            if not layer.Export(temp_path):
                raise hou.NodeError("Could not write traffic shot cache.")
            if not os.path.exists(filename):
                os.replace(temp_path, filename)
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
        lop.addSubLayer(filename)
    else:
        node.setCachedUserData("traffic_shot", (key, layer))
        lop.addSubLayer(layer.identifier)
