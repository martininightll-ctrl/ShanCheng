from pathlib import Path
import json, math, xml.etree.ElementTree as et
import numpy as np
from pyproj import CRS, Transformer
from shapely.geometry import LineString, Point, Polygon, box, shape, mapping
from shapely.ops import transform
root=Path(__file__).resolve().parents[1]
G=root/'GeoData'
O=(106.5743335,29.5650455)
E=(106.5761598,29.5656251)
local=CRS.from_proj4(f'+proj=aeqd +lat_0={O[1]} +lon_0={O[0]} +datum=WGS84 +units=m +no_defs')
to=Transformer.from_crs(4326,local,always_xy=True)
inv=Transformer.from_crs(local,4326,always_xy=True)
ex,ey=to.transform(*E)
theta=math.atan2(ey,ex)
c,s=math.cos(theta),math.sin(theta)
def xy(lon,lat):
    e,n=to.transform(lon,lat)
    return (c*e+s*n,s*e-c*n)
def ll(x,y):
    return inv.transform(c*x+s*y,s*x-c*y)
def load():
    osm=et.parse(G/'OSM_Hongyadong.osm').getroot()
    ns={el.get('id'):(float(el.get('lon')),float(el.get('lat'))) for el in osm.findall('node')}
    tags=lambda w:{t.get('k'):t.get('v') for t in w.findall('tag')}
    W={}
    for w in osm.findall('way'):
        ref=[v.get('ref') for v in w.findall('nd')]
        coords=[xy(*ns[r]) for r in ref]
        if len(coords)<2:continue
        W[w.get('id')]=(coords,tags(w))
    R={r.get('id'):([(ch.get('type'),ch.get('ref'),ch.get('role')) for ch in r.findall('member')],tags(r)) for r in osm.findall('relation')}
    N={n.get('id'):(xy(*ns[n.get('id')]),tags(n)) for n in osm.findall('node') if n.findall('tag')}
    return W,R,N
W,R,N=load()
if __name__=='__main__':
    print('Local theta',math.degrees(theta),'facade length',math.hypot(ex,ey))
    for key,(p,t) in W.items():
        l=LineString(p)
        if l.intersects(box(-215,-160,360,235)):
            sh=l.simplify(1).intersection(box(-285,-200,440,270))
            print(key,','.join('%s:%s'%(a,t[a]) for a in ['name','building','building:levels','height','highway','lanes','layer','bridge','tunnel','railway','natural','man_made','barrier','waterway'] if a in t),[tuple(round(k) for k in pt) for pt in list(l.simplify(.7).coords) if -400<pt[0]<600 and -330<pt[1]<400][:45])
    for key,(p,t) in R.items():
        if t.get('natural') or t.get('water') or t.get('type')=='multipolygon':print('relation',key,t.get('name'),t.get('natural'),t.get('water'),[z for z in p if z[1] in W])
    for key,(p,t) in N.items():
        if -170<p[0]<340 and -90<p[1]<98 and ('bus' in t or 'highway' in t or t.get('tourism') or 'entrance' in t or 'natural' in t):
            print('node',key,tuple(round(v,1) for v in p),{k:v for k,v in t.items() if k in ('highway','bus','tourism','name','entrance','natural')})
