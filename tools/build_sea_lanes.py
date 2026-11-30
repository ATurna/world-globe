#!/usr/bin/env python3
"""Work out sea lanes for the trade routes that go by sea, and store them in data.js.

Each sea route gets "seaPorts" (the port at each end) and "seaPath" (a list of
[lat, lng] waypoints from port to port that stays on water). Ships on the globe
follow these instead of the straight great circle, which can cross land.

How: Natural Earth 1:50m land polygons are drawn onto a 0.25° grid, a few narrow
straits and canals the grid can't resolve are opened by hand, polar seas are
closed (ships don't take Arctic shortcuts), and A* finds the
shortest water path (kept a little away from coasts). The path is then reduced
to the fewest waypoints whose great-circle legs still stay on water.

Run from the repo root:
    python3 tools/build_sea_lanes.py [path/to/ne_50m_land.geojson]
Without a path the land file is downloaded from the Natural Earth GitHub repo.
"""
import heapq
import json
import math
import sys
import urllib.request
from collections import deque
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKER = 'window.GLOBE_DATA = '
LAND_URL = 'https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_land.geojson'

RES = 0.25                      # grid cell size in degrees
W, H = int(360 / RES), int(180 / RES)
COAST_CELLS = 3                 # prefer staying this many cells off the coast
ICE_LAT = 60                    # treat water further north as ice (no Arctic shortcuts)

# Seaports for cities that aren't on the coast themselves (or whose own port isn't listed)
SEA_PORTS = {
    'frankfurt-de': 'port-rotterdam-nl',   # Rhine barges link Frankfurt to Rotterdam
    'london-gb': 'port-felixstowe-gb',     # the UK's main container port
    'seoul-kr': 'port-busan-kr',           # Korea's main container port
}
# Coastal cities with no listed port: use these coordinates (lat, lng)
SEA_POINTS = {
    'sydney-au': (-33.97, 151.22),         # Port Botany
}
# Waterways too narrow for the grid: polylines of (lat, lng) opened as water
CHANNELS = [
    [(31.3, 32.3), (30.6, 32.33), (30.0, 32.55), (29.6, 32.6)],   # Suez Canal
    [(36.0, -6.2), (35.95, -5.6), (36.05, -5.0)],                 # Strait of Gibraltar
    [(12.8, 43.1), (12.55, 43.4), (12.4, 43.6)],                  # Bab-el-Mandeb
    [(1.25, 103.4), (1.2, 103.8), (1.25, 104.3)],                 # Singapore Strait
    [(51.1, 1.4), (50.95, 1.6)],                                  # Strait of Dover
    [(26.6, 56.2), (26.3, 56.6)],                                 # Strait of Hormuz
]


def load_data():
    text = (ROOT / 'data.js').read_text(encoding='utf-8')
    head, body = text.split(MARKER, 1)
    body = body.strip()
    if body.endswith(';'):
        body = body[:-1]
    return text, json.loads(body)


def load_land(path):
    if path:
        return json.loads(Path(path).read_text(encoding='utf-8'))
    print('Downloading Natural Earth land polygons…', file=sys.stderr)
    with urllib.request.urlopen(LAND_URL, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def cell(lat, lng):
    x = int(((lng + 180) % 360) / RES) % W
    y = min(H - 1, max(0, int((90 - lat) / RES)))
    return x, y


def centre(x, y):
    return 90 - (y + 0.5) * RES, -180 + (x + 0.5) * RES


def rasterize(land):
    """Mark grid cells whose centre is on land (even-odd scanline fill)."""
    grid = [bytearray(W) for _ in range(H)]
    crossings = [[] for _ in range(H)]  # x where an edge crosses each row's centre line
    for f in land['features']:
        g = f['geometry']
        polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for poly in polys:
            for ring in poly:
                for (x1, y1), (x2, y2) in zip(ring, ring[1:]):
                    if y1 == y2:
                        continue
                    lo, hi = min(y1, y2), max(y1, y2)
                    # rows whose centre latitude lies in [lo, hi)
                    for y in range(max(0, math.ceil((90 - hi) / RES - 0.5)), min(H - 1, math.floor((90 - lo) / RES - 0.5)) + 1):
                        lat = 90 - (y + 0.5) * RES
                        if (y1 > lat) != (y2 > lat):
                            crossings[y].append(x1 + (lat - y1) * (x2 - x1) / (y2 - y1))
    for y in range(H):
        xs = sorted(crossings[y])
        row = grid[y]
        for a, b in zip(xs[0::2], xs[1::2]):
            x0 = math.ceil((a + 180) / RES - 0.5)
            x1 = math.floor((b + 180) / RES - 0.5)
            for x in range(max(0, x0), min(W - 1, x1) + 1):
                row[x] = 1
    return grid


def close_ice(grid):
    for y in range(H):
        if abs(90 - (y + 0.5) * RES) > ICE_LAT:
            grid[y][:] = b'\x01' * W


def open_channels(grid):
    for line in CHANNELS:
        for (la1, ln1), (la2, ln2) in zip(line, line[1:]):
            steps = int(max(abs(la2 - la1), abs(ln2 - ln1)) / (RES / 4)) + 1
            for i in range(steps + 1):
                t = i / steps
                x, y = cell(la1 + (la2 - la1) * t, ln1 + (ln2 - ln1) * t)
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        grid[min(H - 1, max(0, y + dy))][(x + dx) % W] = 0


def coast_distance(grid):
    """Cells from the nearest land cell, capped at COAST_CELLS."""
    dist = [[COAST_CELLS] * W for _ in range(H)]
    q = deque()
    for y in range(H):
        for x in range(W):
            if grid[y][x]:
                dist[y][x] = 0
                q.append((x, y))
    while q:
        x, y = q.popleft()
        d = dist[y][x] + 1
        if d >= COAST_CELLS:
            continue
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = (x + dx) % W, y + dy
            if 0 <= ny < H and dist[ny][nx] > d:
                dist[ny][nx] = d
                q.append((nx, ny))
    return dist


def gc_rad(lat1, lng1, lat2, lng2):
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lng2 - lng1)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * math.asin(min(1, math.sqrt(h)))


def nearest_water(grid, lat, lng):
    sx, sy = cell(lat, lng)
    seen, q = {(sx, sy)}, deque([(sx, sy)])
    while q:
        x, y = q.popleft()
        if not grid[y][x]:
            return x, y
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = ((x + dx) % W, y + dy)
            if 0 <= n[1] < H and n not in seen:
                seen.add(n)
                q.append(n)
    raise ValueError(f'no water near {lat}, {lng}')


def astar(grid, dist, start, goal):
    glat, glng = centre(*goal)
    open_ = [(0.0, 0.0, start)]
    best = {start: 0.0}
    prev = {}
    while open_:
        _, g, cur = heapq.heappop(open_)
        if cur == goal:
            path = [cur]
            while cur in prev:
                cur = prev[cur]
                path.append(cur)
            return path[::-1]
        if g > best.get(cur, math.inf):
            continue
        x, y = cur
        lat, lng = centre(x, y)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if not dx and not dy:
                    continue
                nx, ny = (x + dx) % W, y + dy
                if not 0 <= ny < H or grid[ny][nx]:
                    continue
                nlat, nlng = centre(nx, ny)
                step = gc_rad(lat, lng, nlat, nlng) * (1 + 0.6 * (COAST_CELLS - dist[ny][nx]) / COAST_CELLS)
                ng = g + step
                if ng < best.get((nx, ny), math.inf):
                    best[(nx, ny)] = ng
                    prev[(nx, ny)] = cur
                    heapq.heappush(open_, (ng + gc_rad(nlat, nlng, glat, glng), ng, (nx, ny)))
    raise ValueError('no sea path found')


def slerp(lat1, lng1, lat2, lng2, t):
    p1, l1, p2, l2 = map(math.radians, (lat1, lng1, lat2, lng2))
    a = [math.cos(p1) * math.cos(l1), math.cos(p1) * math.sin(l1), math.sin(p1)]
    b = [math.cos(p2) * math.cos(l2), math.cos(p2) * math.sin(l2), math.sin(p2)]
    w = gc_rad(lat1, lng1, lat2, lng2)
    if w < 1e-9:
        return lat1, lng1
    s1, s2 = math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)
    v = [s1 * a[i] + s2 * b[i] for i in range(3)]
    return math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))), math.degrees(math.atan2(v[1], v[0]))


def leg_on_water(grid, a, b):
    steps = max(2, int(math.degrees(gc_rad(*a, *b)) / (RES / 3)))
    for i in range(steps + 1):
        x, y = cell(*slerp(*a, *b, i / steps))
        if grid[y][x]:
            return False
    return True


def simplify(grid, pts):
    """Keep only the waypoints needed for every great-circle leg to stay on water."""
    out, i = [pts[0]], 0
    while i < len(pts) - 1:
        j = len(pts) - 1
        while j > i + 1 and not leg_on_water(grid, pts[i], pts[j]):
            j -= 1
        out.append(pts[j])
        i = j
    return out


def main():
    text, data = load_data()
    ports = {p['id']: p for p in data.get('ports', [])}
    cities = {c['id']: c for c in data['cities']}
    city_port = {}
    for p in data.get('ports', []):
        if p.get('cityId') and p['cityId'] not in city_port:
            city_port[p['cityId']] = p['id']

    grid = rasterize(load_land(sys.argv[1] if len(sys.argv) > 1 else None))
    close_ice(grid)
    open_channels(grid)
    dist = coast_distance(grid)

    def endpoint(city_id):
        pid = SEA_PORTS.get(city_id) or city_port.get(city_id)
        if pid:
            return pid, (ports[pid]['lat'], ports[pid]['lng'])
        c = cities[city_id]
        return None, SEA_POINTS.get(city_id, (c['lat'], c['lng']))

    for r in data['routes']:
        r.pop('seaPorts', None)
        r.pop('seaPath', None)
        if 'sea' not in r['modes']:
            continue
        (pa, a), (pb, b) = endpoint(r['from']), endpoint(r['to'])
        ca, cb = nearest_water(grid, *a), nearest_water(grid, *b)
        cells = astar(grid, dist, ca, cb)
        pts = [centre(*c) for c in cells]
        pts = [a] + simplify(grid, pts) + [b]
        r['seaPorts'] = [pa, pb]
        r['seaPath'] = [[round(lat, 2), round(lng, 2)] for lat, lng in pts]
        km = sum(gc_rad(*p, *q) for p, q in zip(pts, pts[1:])) * 6371
        direct = gc_rad(*a, *b) * 6371
        print(f'{r["from"]} -> {r["to"]}: {len(pts)} waypoints, ~{km:,.0f} km by sea ({direct:,.0f} km direct)')

    # Rewrite the routes block, one route per line as before
    start = text.index('"routes": [')
    end = text.index('\n ]', start)
    lines = ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in data['routes'])
    text = text[:start] + '"routes": [\n' + lines + text[end:]
    (ROOT / 'data.js').write_text(text, encoding='utf-8')


if __name__ == '__main__':
    main()
