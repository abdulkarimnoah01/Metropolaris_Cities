"""OSM ground network planner. Runs outside Houdini in the bundled GEOS worker."""
import collections
import hashlib
import json
import math
import sys

import numpy as np
import shapely as geo


def point(p):
    return tuple(round(float(v), 3) for v in p)


def split(roads):
    """Node crossings and overlaps, then restore the source direction, tags and stable way IDs."""
    parts = []
    owners = []
    for i, (_, coords) in enumerate(roads):
        for a, b in zip(coords, coords[1:]):
            if a != b:
                parts.append([a, b])
                owners.append(i)
    if not parts:
        return []
    segments = geo.linestrings(parts)
    network = geo.node(geo.multilinestrings(segments))
    vertices = geo.extract_unique_points(network)
    vi, si = geo.STRtree(segments).query(geo.get_parts(vertices), predicate="dwithin", distance=.0008)
    coords = geo.get_coordinates(vertices)
    offset = geo.line_locate_point(segments[si], geo.points(coords[vi]))
    seen = set()
    result = []
    prev = None
    for n in np.lexsort((vi, offset, si)):
        idx, q = int(si[n]), point(coords[vi[n]])
        if prev is None or prev[0] != idx:
            prev = idx, q
            continue
        a = prev[1]
        if q == a:
            continue
        prev = idx, q
        edge = tuple(sorted((a, q)))
        if edge in seen:
            continue
        seen.add(edge)
        owner = owners[idx]
        if not result or owner != result[-1][0] or a != result[-1][1][-1]:
            result.append((owner, [a]))
        result[-1][1].append(q)
    return [(roads[i][0], line) for i, line in result]


def graph(roads):
    adj = collections.defaultdict(set)
    for _, coords in roads:
        for a, b in zip(coords, coords[1:]):
            adj[a].add(b)
            adj[b].add(a)
    component = {}
    count = 0
    for start in adj:
        if start in component:
            continue
        count += 1
        todo = [start]
        while todo:
            p = todo.pop()
            if p not in component:
                component[p] = count
                todo.extend(adj[p])
    return adj, component, count


def links(roads, reach, barriers, limit, blocked):
    """Prefer along-heading repairs. Never jump a closer road, water, rail or retained building."""
    if not roads or reach <= 0:
        return []
    adj, component, _ = graph(roads)
    lines = [geo.LineString(c) for _, c in roads]
    tree = geo.STRtree(lines)
    obstacles = geo.STRtree(barriers)
    added = []
    taken = set()
    for p in sorted(k for k in adj if len(adj[k]) == 1 and k not in blocked):
        if p in taken:
            continue
        origin = geo.Point(p)
        last = next(iter(adj[p]))
        heading = np.subtract(p, last) / math.dist(p, last)
        choices = []
        for i in tree.query(origin, predicate="dwithin", distance=reach):
            target = lines[i]
            if target.distance(origin) < .001:
                continue
            q = point(target.interpolate(target.project(origin)).coords[0])
            # Prefer exact junctions over leaving a tiny street fragment beside them.
            near = min(target.coords, key=lambda v: math.dist(v, q))
            if math.dist(near, q) < 1.5 and math.dist(near, p) <= reach:
                q = near
            length = math.dist(p, q)
            if length < .001 or length > reach or q == last or q in taken:
                continue
            dot = float(np.dot(np.subtract(q, p), heading)) / length
            separate = component[p] != component[target.coords[0]]
            if dot < -.65 or (not separate and dot < -.18 and length > 8):
                continue
            score = length * (1.65 - dot) * (.6 if separate else 1.)
            choices.append((score, q, i))
        for _, q, i in sorted(choices):
            line = geo.LineString([p, q])
            if limit is not None and not limit.covers(line):
                continue
            if len(obstacles.query(line, predicate="intersects")):
                continue
            if any(line.crosses(s) or line.overlaps(s) for _, s in added):
                continue
            if any(j != i and (line.crosses(lines[j]) or line.overlaps(lines[j]))
                   for j in tree.query(line)):
                continue
            if line.overlaps(lines[i]):
                continue
            taken.update((p, q))
            key = hashlib.sha1(repr((p, q)).encode()).hexdigest()[:12]
            added.append((dict(id="gis_link_" + key, src="adapt:" + key, kind="road",
                               props={"highway": "residential", "parking:both": "no"}), line))
            break
    return [(f, list(line.coords)) for f, line in added]


def join_components(roads, reach, barriers, limit, blocked):
    """Link disconnected loops even when neither component has a dangling endpoint."""
    _, component, count = graph(roads)
    if count < 2 or reach <= 0:
        return []
    lines = [geo.LineString(c) for _, c in roads]
    ids = [component[c[0]] for _, c in roads]
    tree, avoid = geo.STRtree(lines), geo.STRtree(barriers)
    options = []
    for i, line in enumerate(lines):
        for j in tree.query(line, predicate="dwithin", distance=reach):
            if j <= i or ids[i] == ids[j]:
                continue
            a, b = map(point, geo.shortest_line(line, lines[j]).coords)
            if a != b and a not in blocked and b not in blocked and math.dist(a, b) <= reach:
                options.append((math.dist(a, b), a, b, ids[i], ids[j]))
    parent = list(range(count + 1))

    def find(n):
        while n != parent[n]:
            parent[n] = parent[parent[n]]
            n = parent[n]
        return n

    added = []
    for _, a, b, i, j in sorted(options):
        if find(i) == find(j):
            continue
        line = geo.LineString([a, b])
        if limit is not None and not limit.covers(line):
            continue
        if len(avoid.query(line, predicate="intersects")):
            continue
        parent[find(i)] = find(j)
        key = hashlib.sha1(repr((a, b)).encode()).hexdigest()[:12]
        added.append((dict(id="gis_link_" + key, src="adapt:" + key, kind="road",
                           props={"highway": "residential", "parking:both": "no"}), [a, b]))
    return added


def street_sections(roads, adj):
    """Expose shared junctions as street ends while retaining source order and direction."""
    for feature, coords in roads:
        start = 0
        for i in range(1, len(coords)):
            if i == len(coords) - 1 or len(adj[coords[i]]) > 2:
                yield feature, coords[start:i+1]
                start = i


def secondary_streets(roads, size, barriers, limit, blocked):
    """Bisect oversized enclosed blocks along local axes. Every cut must meet two streets."""
    if size <= 0:
        return roads, 0
    size = max(65., size)
    avoid = geo.STRtree(barriers)
    total = 0
    # Bound the work even on very sparse regional imports.
    for _ in range(8):
        adj, _, _ = graph(roads)
        lines = [geo.LineString(c) for _, c in street_sections(roads, adj)]
        faces = geo.get_parts(geo.polygonize(lines))
        junctions = geo.STRtree([geo.Point(p) for p in adj if len(adj[p]) != 2 or p in blocked])
        new = []
        for poly in faces[geo.area(faces) > size * size]:
            rect = poly.minimum_rotated_rectangle
            edges = np.diff(rect.exterior.coords, axis=0)[:2]
            lengths = np.linalg.norm(edges, axis=1)
            if min(lengths) < size * .56:
                continue
            center = np.array(poly.centroid.coords[0])
            span = sum(lengths)
            chosen = None
            for axis in np.argsort(lengths):
                if lengths[1-axis] < size:
                    continue
                along = edges[axis] / lengths[axis]
                across = edges[1-axis]
                for offset in (0., -.14, .14, -.26, .26):
                    mid = center + offset * across
                    ray = geo.LineString([mid - span * along, mid + span * along])
                    for cut in geo.get_parts(poly.intersection(ray)):
                        if cut.geom_type != "LineString" or cut.length < size * .45:
                            continue
                        if not poly.contains(cut.interpolate(.5, normalized=True)):
                            continue
                        if limit is not None and not limit.covers(cut):
                            continue
                        if len(avoid.query(cut, predicate="intersects")):
                            continue
                        ends = geo.points([cut.coords[0], cut.coords[-1]])
                        if junctions.query(ends, predicate="dwithin", distance=12).size:
                            continue
                        # Reject slivers along a street or the narrow tip of an irregular block.
                        inset = cut.interpolate([.25, .5, .75], normalized=True)
                        if min(geo.distance(inset, poly.boundary)) < size * .11:
                            continue
                        a, b = map(point, (cut.coords[0], cut.coords[-1]))
                        score = cut.length - abs(offset) * size
                        if chosen is None or score > chosen[0]:
                            chosen = score, a, b
                    if chosen:
                        break
                if chosen:
                    break
            if chosen:
                _, a, b = chosen
                key = hashlib.sha1(repr((a, b)).encode()).hexdigest()[:12]
                new.append((dict(id="gis_infill_" + key, src="adapt:infill:" + key, kind="road",
                                 props={"highway": "residential", "width": 7.2, "parking:both": "no"}), [a, b]))
        if not new:
            break
        roads = split(roads + new)
        total += len(new)
    return roads, total


def adapt(features, mode, gap, keep, clearance, crop=None, block_size=125.):
    rebuild = mode in ("full", "advanced")
    roads, retained, obstacles, boundaries = [], [], [], []
    parks = []
    blocked = set()
    for f in features:
        props, kind = f["props"], f["kind"]
        coords = [point((x, z)) for x, _, z in f["pts"]]
        bridge = str(props.get("bridge", "no")).lower() not in ("no", "false", "0", "")
        special = (bridge or str(props.get("tunnel", "no")) not in ("no", "false", "0", "")
                   or str(props.get("level", 0)) not in ("0", "0.0", "")
                   or str(props.get("layer", 0)) not in ("0", "0.0", "")
                   or any(abs(y or 0) > .01 for _, y, _ in f["pts"]))
        if kind == "road" and not special:
            if len(set(coords)) > 1:
                roads.append((f, coords))
            continue
        if kind == "road" and coords:
            blocked.update([coords[0], coords[-1]])
        if rebuild and kind == "walkway" and not special:
            continue
        if rebuild and kind == "footprint" and not keep:
            continue
        if kind in ("boundary", "water", "footprint", "protected", "nobuild") or (kind == "zone" and props.get("zone") == "park"):
            if len(coords) >= 3:
                poly = geo.Polygon(coords).buffer(0)
                if kind == "boundary":
                    boundaries.append(poly)
                elif kind == "zone":
                    parks.append(poly.buffer(clearance))
                else:
                    obstacles.append(poly.buffer(clearance))
        if kind == "rail" and not special and len(coords) > 1:
            obstacles.append(geo.LineString(coords).buffer(clearance + 2))
        retained.append(dict(f, kind="nobuild") if mode == "advanced" and kind == "protected" else f)
    if not roads:
        return dict(features=features, report=dict(mode=mode, perimeter=0, roads=0, links=0,
                                                   componentsBefore=0, components=0, looseBefore=0, looseEnds=0))
    if mode == "advanced":
        circles = [geo.LineString(c) for f, c in roads if f["props"].get("junction") == "roundabout"]
        if circles:
            for i, island in enumerate(geo.get_parts(geo.polygonize(circles))):
                # Keep the ring available to incoming streets while reserving the island.
                obstacles.append(island.buffer(-.01))
                retained.append(dict(id="gis_island_%d" % i, kind="nobuild", src="adapt:roundabout",
                                     props={}, pts=[(x, None, z) for x, z in list(island.exterior.coords)[:-1]]))
    perimeter = 0
    if rebuild and crop and not boundaries and roads:
        extent = geo.box(*crop)
        boundaries.append(extent)
        ring = list(extent.exterior.coords)[:-1]
        retained.append(dict(id="gis_crop", kind="boundary", src="adapt:crop", props={},
                             pts=[(x, None, z) for x, z in ring]))
        edge = extent.boundary
        # An existing park clipped to the crop may share its edge with the perimeter.
        # Interior links and block cuts still exclude the buffered park.
        if obstacles:
            edge = edge.difference(geo.union_all(obstacles))
        if edge.geom_type == "MultiLineString":
            edge = geo.line_merge(edge)
        for line in geo.get_parts(edge):
            if line.length < 8 or line.geom_type not in ("LineString", "LinearRing"):
                continue
            # A boundary road needs actual exits on the crop. Skip isolated islands.
            ends = [p for _, pts in roads for p in (pts[0], pts[-1]) if line.distance(geo.Point(p)) < .002]
            if len(set(ends)) < 2:
                continue
            if not line.is_closed:
                from shapely.ops import substring
                offsets = [line.project(geo.Point(p)) for p in ends]
                line = substring(line, min(offsets), max(offsets))
                if line.length < 1:
                    continue
            perimeter += 1
            roads.append((dict(id="gis_edge_%d" % perimeter, kind="road", src="adapt:perimeter",
                               props={"highway": "residential", "parking:both": "no"}),
                          [point(p) for p in line.coords]))
    clean = split(roads)
    adj, _, before = graph(split(roads[:-perimeter]) if perimeter else clean)
    loose = sum(len(a) == 1 for a in adj.values())
    limit = geo.union_all(boundaries) if boundaries else None
    final = clean
    repairs = 0
    # The second pass can terminate on a connector created in the first pass.
    for _ in range(2):
        new = links(final, gap, obstacles + parks, limit, blocked)
        if not new:
            break
        repairs += len(new)
        final = split(final + new)
    if rebuild:
        new = join_components(final, gap, obstacles + parks, limit, blocked)
        if new:
            repairs += len(new)
            final = split(final + new)
    if mode == "advanced":
        final, added = secondary_streets(final, block_size, obstacles + parks, limit, blocked)
        final = list(street_sections(final, graph(final)[0]))
    used = collections.Counter()
    out = []
    for f, coords in final:
        name = f["id"]
        used[name] += 1
        if used[name] > 1:
            name += "_part%d" % used[name]
        out.append(dict(f, id=name, pts=[(x, None, z) for x, z in coords]))
    adj, _, count = graph(final)
    report = dict(mode=mode, perimeter=perimeter, roads=len(out), links=repairs, componentsBefore=before, components=count,
                  looseBefore=loose, looseEnds=sum(len(a) == 1 for a in adj.values()))
    if mode == "advanced":
        report["secondaryStreets"] = added
    return dict(features=retained + out, report=report)


if __name__ == "__main__":
    print(json.dumps(adapt(**json.load(sys.stdin)), separators=(",", ":")))
