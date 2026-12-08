"""Derive WGS84 display layers from vuski/admdongkor ver20261001 GeoJSON."""
import json, sys
from collections import defaultdict
from pathlib import Path
from shapely import line_merge, make_valid, union_all
from shapely.geometry import shape, mapping

source = json.loads(Path(sys.argv[1]).read_text())
assert 'CRS84' in json.dumps(source.get('crs', {})) or '4326' in json.dumps(source.get('crs', {}))

def polygonal(geom):
    if geom.geom_type == 'Polygon':
        return [geom]
    if geom.geom_type in ('MultiPolygon', 'GeometryCollection'):
        return [p for g in geom.geoms for p in polygonal(g)]
    return []

def rounded(a):
    return [rounded(x) for x in a] if isinstance(a, (list, tuple)) else round(a, 5)

def filter_entities(geom):
    return union_all([p for p in polygonal(geom) if p.area >= 0.000003])

def make(level):
    groups = defaultdict(list)
    names = {}
    for feat in source['features']:
        p = feat['properties']
        key = p.get(level)
        name = p.get(level+'nm')
        if not key or not name:
            continue
        grouped = filter_entities(make_valid(shape(feat['geometry'])))
        if grouped.is_empty:
            continue
        groups[key].append(grouped)
        names[key] = name
    lines, labels = [], []
    for key in sorted(groups):
        g = filter_entities(union_all(groups[key], grid_size=0.000001))
        if g.is_empty:
            continue
        poly = max(polygonal(g),key=lambda p:p.area)
        mark = poly.representative_point()
        labels.append(dict(code=key,name=names[key],point=[round(mark.y,5),round(mark.x,5)]))
        lines.append(g.boundary)
    g = line_merge(union_all(lines,grid_size=0.000001)).simplify(0.0022 if level=='sido' else 0.00045,preserve_topology=False)
    m=mapping(g)
    bundle=dict(lines=dict(type=m['type'],coordinates=rounded(m['coordinates'])), labels=labels)
    assert len(labels) >= (16 if level=='sido' else 250)
    path=Path('dist/admin-'+level+'.json')
    path.write_text(json.dumps(bundle,ensure_ascii=False,separators=(',',':')))
    print(path,len(labels),path.stat().st_size)

for level in ('sido','sgg'):
    make(level)
