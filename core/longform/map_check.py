"""Offline WGS84 checks against independent, clipped land polygons. Requires shapely."""
import json,sys
from pathlib import Path

def check(land, spec):
    from shapely.geometry import Point, LineString, shape
    from shapely.ops import unary_union
    regions={}
    for feature in land['features']:
        geom=shape(feature['geometry'])
        if geom.geom_type not in ('Polygon','MultiPolygon') or not geom.is_valid:
            raise ValueError('Require valid clipped land polygons')
        regions.setdefault(feature['properties'][spec['nameField']],[]).append(geom)
    dry=unary_union([g for group in regions.values() for g in group])
    if dry.is_empty or not spec['pins'] or not spec['waterControls']:
        raise ValueError('Missing independent controls')
    errors=[]
    for name,xy in spec['pins'].items():
        if not any(g.covers(Point(xy)) for g in regions[name]): errors.append(name)
    for xy in spec['waterControls']:
        if dry.covers(Point(xy)): errors.append(str(xy))
    for name,coords in spec.get('waterRoutes',{}).items():
        overlap=dry.intersection(LineString(coords))
        if overlap.length>0: errors.append(name+' '+str(overlap))
    return errors

if __name__=='__main__':
    issues=check(*(json.loads(Path(f).read_text()) for f in sys.argv[1:]))
    print(json.dumps(issues))
    sys.exit(bool(issues))
