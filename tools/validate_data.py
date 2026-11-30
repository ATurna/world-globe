#!/usr/bin/env python3
"""Sanity checks for data.js. Run from the repo root: python3 tools/validate_data.py"""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
MARKER = 'window.GLOBE_DATA = '

errors, warnings = [], []
err = errors.append
warn = warnings.append


def load():
    text = (ROOT / 'data.js').read_text(encoding='utf-8')
    if MARKER not in text:
        sys.exit(f'data.js: could not find "{MARKER}"')
    body = text.split(MARKER, 1)[1].strip()
    if body.endswith(';'):
        body = body[:-1]
    try:
        return json.loads(body)
    except json.JSONDecodeError as e:
        sys.exit(f'data.js is not valid JSON after "{MARKER}": {e}')


def km(a, b):
    p1, p2 = math.radians(a['lat']), math.radians(b['lat'])
    dl = math.radians(b['lng'] - a['lng'])
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371 * math.asin(min(1, math.sqrt(h)))


def main():
    data = load()
    meta, countries, cities, routes = (data.get(k) for k in ('meta', 'countries', 'cities', 'routes'))
    if not all(isinstance(x, t) for x, t in ((meta, dict), (countries, dict), (cities, list), (routes, list))):
        sys.exit('data.js must contain meta, countries, cities and routes')

    industries = set(meta.get('industries', []))
    if not industries:
        err('meta.industries is empty')

    for iso2, c in countries.items():
        for k in ('iso3', 'name', 'pop', 'gdp', 'un', 'sovereign'):
            if k not in c:
                err(f'country {iso2}: missing {k}')
        if not (c.get('pop', 0) > 0 and c.get('gdp', 0) > 0):
            err(f'country {iso2}: pop and gdp must be > 0')

    required = ('id', 'name', 'country', 'iso2', 'lat', 'lng', 'pop', 'gdp', 'ind', 'tz', 'hub', 'capital', 'popHist')
    ids, capitals = set(), {}
    now = datetime.now(timezone.utc)
    for c in cities:
        cid = c.get('id', c.get('name', '?'))
        missing = [k for k in required if k not in c]
        if missing:
            err(f'{cid}: missing {", ".join(missing)}')
            continue
        if cid in ids:
            err(f'{cid}: duplicate id')
        ids.add(cid)
        if not (-90 <= c['lat'] <= 90 and -180 <= c['lng'] <= 180):
            err(f'{cid}: lat/lng out of range')
        if not c['pop'] > 0 or c['gdp'] < 0:
            err(f'{cid}: pop must be > 0 and gdp >= 0')
        if c['iso2'] not in countries:
            err(f'{cid}: unknown country code {c["iso2"]}')
        for t in c['ind']:
            if t not in industries:
                err(f'{cid}: industry "{t}" is not in meta.industries')
        if not c['ind']:
            err(f'{cid}: no industries')
        try:
            offset = ZoneInfo(c['tz']).utcoffset(now).total_seconds() / 3600
            # Solar time vs clock time rarely differs by more than ~3.5 h; a bigger gap usually means a bad lng or tz
            if abs((c['lng'] / 15 - offset + 12) % 24 - 12) > 3.5:
                warn(f'{cid}: time zone {c["tz"]} (UTC{offset:+g}) looks far from longitude {c["lng"]}')
        except Exception:
            err(f'{cid}: unknown time zone {c["tz"]}')
        hist = c['popHist']
        for y in ('1950', '1975', '2000'):
            if not isinstance(hist.get(y), (int, float)) or hist[y] <= 0:
                err(f'{cid}: popHist.{y} must be a number > 0')
        series = [hist.get('1950'), hist.get('1975'), hist.get('2000'), c['pop']]
        if all(isinstance(v, (int, float)) and v > 0 for v in series):
            for a, b, label in zip(series, series[1:], ('1950-75', '1975-2000', '2000-now')):
                if b / a > 20 or a / b > 3:
                    warn(f'{cid}: big population jump {label} ({a} -> {b}), worth a second look')
        if c['capital']:
            capitals.setdefault(c['iso2'], []).append(cid)
        if c['hub'] and c.get('hubTier') not in (1, 2):
            err(f'{cid}: economic centres need hubTier 1 or 2')
        if not c['hub'] and 'hubTier' in c:
            err(f'{cid}: hubTier set on a city that is not an economic centre')

    for iso2, c in countries.items():
        found = capitals.get(iso2, [])
        if c.get('un') and len(found) != 1:
            err(f'country {iso2} ({c["name"]}): expected one capital, found {found or "none"}')
        elif len(found) > 1:
            err(f'country {iso2}: more than one capital {found}')

    for i, a in enumerate(cities):
        for b in cities[i + 1:]:
            if 'lat' in a and 'lat' in b and km(a, b) < 15:
                warn(f'{a.get("id")} and {b.get("id")} are only {km(a, b):.0f} km apart, possible duplicate')

    route_keys = set()
    for r in routes:
        for k in ('from', 'to'):
            if r.get(k) not in ids:
                err(f'route {r.get("from")} -> {r.get("to")}: unknown city {r.get(k)}')
        modes = r.get('modes')
        if (not isinstance(modes, list) or not modes or len(set(modes)) != len(modes)
                or any(m not in ('sea', 'air', 'rail', 'road') for m in modes)):
            err(f'route {r.get("from")} -> {r.get("to")}: modes must be a non-empty list of sea, air, rail or road')
        if isinstance(modes, list) and 'sea' in modes:
            path = r.get('seaPath')
            if (not isinstance(path, list) or len(path) < 2
                    or any(not (isinstance(p, list) and len(p) == 2 and -90 <= p[0] <= 90 and -180 <= p[1] <= 180) for p in path)):
                err(f'route {r.get("from")} -> {r.get("to")}: sea routes need a seaPath (run tools/build_sea_lanes.py)')
        key = tuple(sorted((r.get('from'), r.get('to'))))
        if key in route_keys:
            warn(f'route {key}: listed twice')
        route_keys.add(key)

    ports = data.get('ports', [])
    port_ids = set()
    for p in ports:
        pid = p.get('id', p.get('name', '?'))
        missing = [k for k in ('id', 'name', 'iso2', 'lat', 'lng', 'teu') if k not in p]
        if missing:
            err(f'{pid}: missing {", ".join(missing)}')
            continue
        if pid in port_ids or pid in ids:
            err(f'{pid}: duplicate id')
        port_ids.add(pid)
        if not (-90 <= p['lat'] <= 90 and -180 <= p['lng'] <= 180):
            err(f'{pid}: lat/lng out of range')
        if not p['teu'] > 0:
            err(f'{pid}: teu must be > 0')
        if p['iso2'] not in countries:
            err(f'{pid}: unknown country code {p["iso2"]}')
        if 'cityId' not in p:
            warn(f'{pid}: no cityId, so the port has no city on the globe')
        elif p['cityId'] not in ids:
            err(f'{pid}: unknown cityId {p["cityId"]}')
    linked = {p.get('cityId') for p in ports}
    for c in cities:
        if c.get('portCity') and c.get('id') not in linked:
            err(f'{c.get("id")}: marked portCity but no port links to it')

    for w in warnings:
        print('warning:', w)
    for e in errors:
        print('error:', e)
    print(f'{len(cities)} cities, {len(countries)} countries, {len(routes)} routes, {len(ports)} ports: '
          f'{len(errors)} errors, {len(warnings)} warnings')
    sys.exit(1 if errors else 0)


if __name__ == '__main__':
    main()
