"""Clip a sightline-only OSM layer for water and distant skyline masking on the Hongya Cave level."""
from site_frame import *
import osmium
import shapely
from collections import Counter
from shapely.geometry import LineString
import sys
B=box(-5070,-5410,6610,4630)
class BankSurvey(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.water=[]
        self.shapes=[]
        self.probe='probe' in sys.argv
    def area(self,a):
        water=a.tags.get('natural')=='water' or a.tags.get('water')=='river'
        if not water and not (a.tags.get('building') or a.tags.get('building:part')):return
        for idx,ring in enumerate(a.outer_rings()):
            if not ring[0].location.valid():continue
            if not water:
                first=ring[0].location
                if not (106.5<first.lon<106.66 and 29.497<first.lat<29.64):continue
            coords=np.array([(pt.location.lon,pt.location.lat) for pt in ring if pt.location.valid()])
            if len(coords)<4:continue
            if not (coords[:,0].max()>106.5 and coords[:,0].min()<106.66 and coords[:,1].max()>29.497 and coords[:,1].min()<29.64):continue
            p=Polygon(np.array(xy(*coords.T)).T)
            if p.area < (50000. if water else 242.) or not p.intersects(B) or not p.is_valid:continue
            desc=dict(a.tags)
            t='w' if a.from_way() else 'r'
            feature={'type':'Feature','properties':{'osm':t+str(a.orig_id()),'ring':idx,**{k:desc[k] for k in ['name','height','building','building:part','building:levels','min_height','building:min_level','natural','water','type'] if k in desc}},'geometry':mapping(p.intersection(B).simplify(.299 if water else .02))}
            if water:
                print(t,a.orig_id(),desc.get('name'),round(p.area),np.round(p.bounds))
                self.water.append(feature)
            else:self.shapes.append(feature)
if __name__=='__main__':
    s=BankSurvey()
    s.apply_file(str(G/'Chongqing.osm.pbf'),locations=True,idx='flex_mem')
    print(len(s.water),len(s.shapes))
    for tag,rows in [('horizon_water',s.water),('horizon_buildings',s.shapes)]:
        (G/'HYC'/(tag+'.geojson')).write_text(json.dumps(dict(type='FeatureCollection',features=rows,name=tag,license='OpenStreetMap contributors ODbL 1.0, Hongyadong custom metric frame (see geo_meta.json)'),ensure_ascii=False,separators=(',',':')),encoding='utf8')

