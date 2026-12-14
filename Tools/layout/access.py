"""Preflight a 30.5 cm capsule against the same oriented boxes used in SCLevel.
These are authoring checks, not a substitute for game-side movement tests."""
from scgeom import *
from scipy.spatial.transform import Rotation
def read(level='hyc'):
    return json.loads((stage/level/'manifest.json').read_text(encoding='utf8'))
class Envelope:
    def __init__(self,c):
        self.boxes=np.asarray(c)
        self.ctr=self.boxes[:,:3]
        self.ext=self.boxes[:,3:6]*.5
        angles=self.boxes[:,6:9]*[1,-1,-1]
        self.R=Rotation.from_euler('ZYX',angles,degrees=True).as_matrix()
        self.radius=np.linalg.norm(self.ext,axis=1)
    def margin(self,P,rad=.305,height=1.77,trim=.061):
        # Sample the capsule axis. Underestimate worst penetration by <1.1 mm.
        C=np.asarray(P)
        delta=C+np.array([0,0,.5*height])-self.ctr
        selected=np.where((delta**2).sum(1)<(self.radius+height*.6+2.)**2)[0]
        v=self.R[selected]
        d=np.sum(delta[selected,:,None]*v,axis=1)
        z=np.linspace(rad+trim,height-rad,24)-height*.5
        dp=np.abs(d[:,None,:]+z[None,:,None]*v[:,None,2,:])-self.ext[selected,None,:]
        dist=np.sqrt((np.maximum(0.,dp)**2).sum(2).min(1))-rad
        if not len(dist):return 99.,-1
        ix=np.argmin(dist)
        return float(dist[ix]),int(selected[ix])
    def examine(self,group,points,rad=.305,height=1.77,trim=.061,report=True):
        hits=[]
        for k,p in enumerate(points):
            d,ix=self.margin(p,rad,height,trim)
            if d<-.013:
                hits.append(dict(label=group,sample=k,p=np.round(p,3).tolist(),margin=round(d,4),box=ix,volume=self.boxes[ix].round(4).tolist()))
        if hits and report:print(group,len(hits),'/',len(points),'examples',[(h['sample'],h['p'],h['box'],h['volume'][:3],h['margin']) for h in hits[:2]],flush=True)
        return hits
def linear(points,step=.18):
    pts=[]
    for a,b in zip(points,points[1:]):
        n=ceil(np.linalg.norm(np.array(b)-a)/step)
        pts.extend(np.linspace(a,b,n+1).tolist())
    return pts
def verify(o):
    W=Envelope(o['colliders'])
    P=o['play']
    issues=[]
    def route(tag,p,**opts):issues.extend(W.examine(tag,p,**opts))
    for key in ['stamps','neighbours','lifts','counters','interiors']:
        route(key,[a['p'] for a in P[key]])
    route('start',[P['start']])
    for i,job in enumerate(P['jobs']):route('job'+str(i),[s['p'] for s in job['stages'] if 'p' in s])
    route('foot to market',linear([P['start'],[112.98,-2.44,.336],[114.58,-1.32,.336],[115.50,-.76,.336],[122.66,-1.14,.336],[126.36,.175,.336],[126.62,7.75,.342],[126.92,11.05,.34]]))
    route('lift1',linear([[101.37,-3.28,.313],[101.39,2.24,.34]]))
    route('gallery',linear([[1.02,16.22,12.5],[184.,16.22,12.5]],.28))
    route('lift11',linear([[100.445,46.3,40.56],[100.445,63.,40.56]]))
    route('pre-drive',linear([[112.94,-2.36,.336],[116.77,-4.97,.238],[116.71,-6.95,.14]]))
    for tag in ('hanging_bridge','quay_hairpins'):
        if P.get(tag):route(tag,linear(P[tag]),trim=.157)
    for j,S in enumerate(P['stairs']):
        pts=linear([S['a'],S['b']])
        route('steps '+str(j),pts,trim=.151)
    for way in o['traffic']:
        if way['id'] in ('rail','city','street','river'):
            route('traverse '+way['id'],linear(way['points'],.254))
    route('pedestrian initial',[S['p'] for S in P['pedestrians']])
    for S in P.get('dining',[]):route('dining',[S['stand']])
    for key in ('Feast','Wok','Vendor','N08','Courier','Bench','Oranges','Inside','Door','Stall','Hero','Close'):
        for camera in o['cameras']:
            if camera['id']==key:route(key,[camera['loc']],rad=.051,height=.13,trim=0.)
    (root/'Logs/clearance.json').write_text(json.dumps(issues,ensure_ascii=False,indent=1),encoding='utf8')
    print('Total flagged samples',len(issues),flush=True)
if __name__=='__main__':verify(read())

