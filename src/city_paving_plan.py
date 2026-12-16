"""Planar sidewalk topology worker. Run with a Shapely 2.1 interpreter."""
import json
import math
import sys
import numpy as np
import shapely as geo
from shapely.geometry.polygon import orient


def shift(p, direction, amount):
    return (p[0]+direction[0]*amount, p[1]+direction[1]*amount)


def unit(a, b):
    length = math.dist(a, b)
    return ((b[0]-a[0])/length, (b[1]-a[1])/length)


def triangles(shape):
    faces = geo.constrained_delaunay_triangles(shape)
    return geo.get_coordinates(faces).reshape(-1,4,2)[:,:3].tolist()


def polygons(shape):
    return [p for p in geo.get_parts(shape) if p.geom_type == 'Polygon' and p.area > .001]


def plan(roads, width, bounds=None, imported=False, exclusion=()):
    # Union the two actual edges of each Solaris ribbon. This also splits crossings
    # without shared centreline vertices and keeps island holes on closed paths.
    strips = []
    islands = []
    caps = {}
    for left, right in roads:
        if imported:
            for i in (0, -1):
                centre = tuple(round((a+b)*.5, 3) for a,b in zip(left[i], right[i]))
                caps.setdefault(centre, []).append(math.dist(left[i], right[i])*.5)
        for a, b, c, d in zip(left, left[1:], right, right[1:]):
            strips.append(geo.Polygon([a,b,d,c]).buffer(0))
        if len(left) >= 9 and math.dist(left[0],left[-1]) < 3:
            strips.append(geo.Polygon([left[-1],left[0],right[0],right[-1]]).buffer(0))

    asphalt = geo.union_all(strips, grid_size=.001).simplify(.01)
    # City cuts rings at each approach. Find the inner island after rejoining the road surfaces.
    for part in polygons(asphalt):
        for hole in part.interiors:
            inner = geo.Polygon(hole).simplify(.05)
            circularity = 4*math.pi*inner.area / max(inner.length**2,.001)
            if circularity > .93 and len(inner.exterior.coords) >= 12 and inner.area < 8000:
                islands.append(inner.buffer(-width-.4))
    # Close narrow slivers at oblique junctions. Convex outside bends get round offsets.
    radius = min(width*.65, 2.)
    # Split OSM ways have butt ends. Round the exposed wedge at a shared endpoint
    # before offsetting the pavement. The apron below fills the additional asphalt.
    caps = [geo.Point(c).buffer(min(r), quad_segs=6) for c,r in caps.items() if len(r) > 1]
    joined = geo.union_all([asphalt, *caps], grid_size=.001) if caps else asphalt
    road = joined.buffer(radius, quad_segs=6).buffer(-radius, quad_segs=6).union(asphalt)
    pavement = road.buffer(width+.52, quad_segs=6).difference(road)
    if exclusion:
        mask = geo.union_all([geo.LineString([(x,z),(u,v)]).buffer(r+.2,quad_segs=3)
                              for x,z,u,v,r in exclusion],grid_size=.001)
        pavement = pavement.difference(mask)
    surround = geo.Polygon()
    if bounds:
        area = geo.box(*bounds)
        if imported:
            surround = pavement.difference(area)
        pavement = pavement.intersection(area)
    pieces = []
    fans = []
    flags = []
    # Inset the wearing surface behind a continuous curb, following both sides of a ring.
    depth = min(.24, width*.23)
    surface = pavement.difference(road.buffer(depth, quad_segs=6))
    geo.prepare(surface)
    # A corner sector touches only the neighbouring pavement components.
    components = geo.get_parts(surface)
    index = geo.STRtree(components)
    if width >= 1.6:
        for polygon in polygons(asphalt):
            poly = orient(polygon, sign=1)
            for ring in (poly.exterior, *poly.interiors):
                points = list(ring.coords)[:-1]
                for i, point in enumerate(points):
                    prev, nxt = points[i-1], points[(i+1)%len(points)]
                    if min(math.dist(point,prev), math.dist(point,nxt)) < 2*width+.5:
                        continue
                    u, v = unit(point,prev), unit(point,nxt)
                    if u[0]*v[1]-u[1]*v[0] < .99:
                        continue
                    inward = unit((0,0),(u[0]+v[0],u[1]+v[1]))
                    pos = shift(point,inward,radius*(math.sqrt(2)-1)+depth+.49)
                    tangent = (inward[1],-inward[0])
                    if surface.contains(geo.Point(pos)):
                        # Fan the paving from the building corner to the two curb tangencies.
                        reach = width+.48
                        apex = shift(point,inward,reach*math.sqrt(2))
                        def local(x,z):
                            return shift(shift(point,u,x),v,z)
                        fan = geo.Polygon([point,local(reach,0),apex,local(0,reach)])
                        if surface.contains(geo.Point(apex)) and width <= 4:
                            fans.append(fan)
                            ends = [local(reach,0),local(width*.39,0),local(0,width*.39),local(0,reach)]
                            for a,b in zip(ends,ends[1:]):
                                sector = geo.Polygon([apex,a,point,b]) if a==ends[1] else geo.Polygon([apex,a,b])
                                local_surface = geo.union_all(components[index.query(sector)])
                                for patch in polygons(local_surface.intersection(sector).buffer(-.006,join_style='mitre')):
                                    flags.append(list(orient(patch,sign=1).exterior.coords)[:-1])
                        pieces.append(['Tactile',0,pos,tangent,min(1,width/2.5),1])
                    for name, direction, side in [('Cover',u,v),('Grate',v,u)]:
                        pos = shift(shift(point,direction,width+1.82),side,1.1 if name=='Cover' else .84)
                        if surface.contains(geo.Point(pos).buffer(.42)):
                            pieces.append([name,0,pos,direction,1,1])
    curbs = []
    for poly in polygons(road):
        poly = orient(poly, sign=1)
        for ring in (poly.exterior,*poly.interiors):
            if not bounds or geo.box(*bounds).intersects(ring):
                curbs.append(list(ring.simplify(.004).coords))
    # Median assemblies only inside reserved island space. No lane centre is a free median.
    medians = []
    for island in sorted(islands, key=lambda shape: shape.area):
        if island.is_empty or any(island.intersects(m) for m in medians):
            continue
        safe = island.difference(road.buffer(width+.2))
        if safe.is_empty:
            continue
        if bounds and not geo.box(*bounds).contains(safe):
            continue
        if safe.geom_type != 'Polygon' or len(safe.interiors):
            continue
        centre = safe.centroid
        run = min(20., 2*centre.distance(safe.boundary)-2.5)
        if run < 3 or not safe.contains(centre):
            continue
        x,z = centre.coords[0]
        medians.append(geo.box(x-run/2,z-1,x+run/2,z+1))
        for j in range(max(1,round(run/2))):
            count = max(1,round(run/2))
            pieces.append(['Median',0,[x-run/2+(j+.5)*run/count,z],[1,0],run/count,1])
    # Close the road surface under the rounded curb.
    apron = road.difference(asphalt)
    if exclusion:
        apron = apron.difference(mask)
        pieces = [p for p in pieces if not mask.intersects(geo.Point(*p[2]))]
    if bounds and not imported:
        apron = apron.intersection(geo.box(*bounds))
    if bounds:
        pieces = [p for p in pieces if bounds[0] <= p[2][0] <= bounds[2] and bounds[1] <= p[2][1] <= bounds[3]]
        medians = [m for m in medians if geo.box(*bounds).contains(m)]
    islands_base = geo.union_all(medians)
    proxy = pavement.union(islands_base)
    if not surround.is_empty:
        proxy = proxy.union(surround)
    apron = apron.union(islands_base)
    # Cut a metre-scale grid into individual slabs. Buffer inwards to expose the mortar.
    surface = surface.difference(geo.union_all(fans))
    rectangles = []
    pitch = 1.8
    for poly in polygons(surface):
        if poly.area < .05:
            continue
        # Only visit cells touched by this narrow strip, even across a large city.
        cells = set()
        for ring in (poly.exterior,*poly.interiors):
            for a,b in zip(ring.coords,list(ring.coords)[1:]):
                count = max(1, math.ceil(math.dist(a,b)/pitch))
                for j in range(count):
                    ix, iz = [math.floor((x+(y-x)*j/count-.5)/pitch) for x,y in zip(a,b)]
                    span = math.ceil(width/pitch)
                    cells.update((ix+i,iz+k) for i in range(-span,span+1) for k in range(-span,span+1))
        x,z = np.asarray(sorted(cells)).T*pitch+.5
        boxes = geo.box(x,z,x+pitch,z+pitch)
        geo.prepare(poly)
        # Most paving cells are axis-aligned. Handle complete cells as arrays,
        # keeping the expensive GEOS operations for actual boundary cuts.
        hit = geo.intersects(poly,boxes)
        full = geo.covers(poly,boxes)
        if full.any():
            a,b = x[full]+.005,z[full]+.005
            c,d = a+pitch-.01,b+pitch-.01
            rectangles.append(np.column_stack((a,b,c,b,c,d,a,d)).reshape(-1,4,2))
        clipped = geo.intersection(boxes[hit & ~full],poly)
        # Straight edges produce rectangular cuts. Inset these analytically
        # instead of buffering tens of thousands of rectangles through GEOS.
        parts = geo.get_parts(clipped)
        ax,az,bx,bz = geo.bounds(parts).T
        area = geo.area(parts)
        rect = (area > 0) & (np.abs(area-(bx-ax)*(bz-az)) < 1e-10)
        valid = rect & (bx-ax > .01) & (bz-az > .01) & ((bx-ax-.01)*(bz-az-.01) > .002)
        if valid.any():
            a,b,c,d = ax[valid]+.005,az[valid]+.005,bx[valid]-.005,bz[valid]-.005
            rectangles.append(np.column_stack((a,b,c,b,c,d,a,d)).reshape(-1,4,2))
        slabs = geo.buffer(parts[~rect & (area > 0)],-.005,join_style='mitre')
        tiles = geo.get_parts(slabs)
        tiles = geo.simplify(tiles[geo.area(tiles) > .002],.002)
        coords, ids = geo.get_coordinates(geo.orient_polygons(tiles),return_index=True)
        flags.extend([c[:-1].tolist() for c in np.split(coords,np.flatnonzero(np.diff(ids))+1) if len(c)>3])
    bedding = pavement.difference(road.buffer(.025,quad_segs=6))
    # Bulk coordinates travel in a binary tail after the JSON header.
    quads = np.concatenate(rectangles) if rectangles else np.empty((0,4,2))
    return dict(rectangles=quads, surround=triangles(surround), proxy=triangles(proxy), surface=triangles(bedding), pieces=pieces,
                flags=flags,curbs=curbs,depth=depth,
                apron=triangles(apron),
                surround_edges=[list(r.coords) for p in polygons(surround) for r in (p.exterior,*p.interiors)],
                edges=[list(r.coords) for p in polygons(bedding) for r in (p.exterior,*p.interiors)],
                proxy_edges=[list(r.coords) for p in polygons(proxy) for r in (p.exterior,*p.interiors)])


if __name__ == '__main__':
    result = plan(**json.load(sys.stdin))
    quads = result.pop('rectangles')
    sys.stdout.buffer.write(json.dumps(result,separators=(',',':')).encode() + b'\n')
    sys.stdout.buffer.write(quads.astype('<f8',copy=False).tobytes())
