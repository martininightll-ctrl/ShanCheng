"""Measured carriageways, kerbs and routing graph. WGS84 OSM ways in local metres.
The elevation of the different decks is estimated. It is not an as-built elevation survey."""
from landmarks import *
from geodata import W,road_xy,road_z,riverside
from scipy.interpolate import CubicSpline,PchipInterpolator
from scipy import ndimage
from district import H
import shapely
from shapely.geometry import LineString,Point
from bisect import bisect_right

WEST=-345
EAST=315
def fseq(a,b,step):
    return [float(i) for i in np.linspace(a,b,max(1,ceil(abs(b-a)/step))+1)]
def pairs(arr):return zip(arr[:-1],arr[1:])
def lerp(a,b,t):return a+(b-a)*t
def fade(x,a,b):return smooth((x-a)/(b-a))
def low(x):
    return float(road_z(x)) + 3.46*fade(x,231.,337.)
def bright(x):
    return float(cang_z(x))
def y0(x):return float(road_xy(x,0))
def y1(x):return float(road_xy(x,1))
def med(x):return float(riverside(x))
def cb(x):return float(road_xy(x,3))
def plan_y(x,num=0):
    return y0(x) if num==0 else y1(x)
def wd(x):
    return clamp(3.54+.09*fade(x,-225,-318),3.46,3.63)
def inner(x):return y0(x)+wd(x)
def outer(x):return y1(x)-wd(x)
def towpath(x):
    returning=outer(x)-4.614
    east=lerp(float(road_xy(x,2))-1.885,returning,fade(x,180,216))
    return lerp(returning,min(outer(x)-3.79,east),fade(x,-78,-21))
def back(x):
    return lerp(inner(x)+5.6,6.868,fade(x,-117.,-59.))
def kerb(x):return low(x)+.178
def walk_top(x,y):
    # Blend the 187.5m datum with the level retail sill by means of a broad stone apron.
    fill=lerp(kerb(x),.336,fade(x,-77,-3.))
    dy=inner(x)
    return lerp(kerb(x),fill,clamp((y-dy)/max(.1,-2.627-dy),0.,1.))
def up_kerb(x):return bright(x)+.161
def up_lip(x):return cb(x)-6.53
def upfar(x):return cb(x)+6.53
def up_floor(x,y):
    t=clamp((y-68.448)/max(.01,up_lip(x)-68.448),0.,1.)
    return lerp(40.56,up_kerb(x),t)
def yaw_at(func,x):
    return degrees(atan2(func(x+.44)-func(x-.44),.88))
def curve(keys,step=2.0):
    pts=np.array(keys,dtype='f8')
    pts=pts[np.r_[True,np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1)>.13]]
    d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts[:,:2],axis=0),axis=1))]
    ss=np.linspace(0,d[-1],max(3,int(d[-1]/step)+1))
    xy=CubicSpline(d,pts[:,:2],bc_type='natural')(ss)
    z=PchipInterpolator(d,pts[:,2])(ss)
    return np.column_stack([xy,z])
def distlist(pts):
    return np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
def directions(pts):
    dif=np.gradient(pts[:,:2],axis=0)
    return dif/np.maximum(np.linalg.norm(dif,axis=1,keepdims=True),.0001)
def way(k):
    return [tuple(map(float,p)) for p in W[str(k)][0]]
def road_points():
    # Side carriageways follow 176330516 + connector 1416968852 + 804790944.
    # Cherry-picked endpoints are shared OSM nodes, not a detached oval.
    east=way(176330516)[:6]+way(1416968852)[1:]+way(804790944)[4:]
    east=[(x,y,float(road_z(x))+.018+2.274*fade(x,352.,434.)) for x,y in east]
    east=curve(east,1.328)
    # Lower double bore under the cliff. Both street mouths are on the inbound carriageway.
    A=way(815777211)+way(815777212)[1:]+way(815777213)[1:2]
    B=way(1499800762)[-2:-1]+way(1499800763)+way(1499800764)[1:]
    def bore(points,backwards=False):
        D=distlist(np.asarray(points))
        V=D[-1]-D if backwards else D
        V=np.interp(V,[0.,20.,57.,119.,V.max()-94.,V.max()],[1.116,1.36,1.898,3.49,15.94,16.44])
        if backwards:V[-1]=low(points[-1][0])+.021
        else:V[0]=low(points[0][0])+.021
        return curve([(x,y,float(z)) for (x,y),z in zip(points,V)],1.874)
    A=bore(A);B=bore(B,True)
    # Grade-separated northeast overpass, one centreline per signed OSM way
    north=way(672167677)
    south=list(reversed(way(176330524)))
    path=[]
    for i,pts in enumerate([north,south]):
        # Add the final few centimetres of transition into the adjoining open road.
        # Shape a continuous vertical curve by station on the arc, not planar X.
        start=314.905 if i==0 else 314.697
        pts=[(start,float(road_xy(start,i)))]+pts[1:]
        C=curve([(x,y,0.) for x,y in pts],2.21)
        s=distlist(C)
        e=.073
        approach=4.5
        z=s*e-(e-.032)*(approach*(1.-np.exp(-s/approach)))
        C[:,2]=low(start)+.005+z
        path.append(C)
    return east,A,B,*path
EASTWAY,INBOUND,OUTBOUND,N_HIGH,S_HIGH=road_points()
def cover_bore():
    # Create a distinct, lowered Landscape under the covered bores. The original calibrated
    # upper surface is rebuilt as a separate overburden mesh, never allowed to intersect the drive.
    q=topo.arr.astype('f4')
    height=(q-32768.)/128.
    rows,cols=np.indices(q.shape)
    xx,yy=-530.+cols*1.25,-930.+rows*1.25
    target=height.copy()
    cut=np.zeros(q.shape,dtype=bool)
    for path in [INBOUND,OUTBOUND]:
        for x,y,z in path:
            i=round((y+930)/1.25);j=round((x+530)/1.25)
            patch=np.s_[max(0,i-6):i+7,max(0,j-6):j+7]
            d=((xx[patch]-x)**2+(yy[patch]-y)**2)**.5
            np.minimum(target[patch],np.where(d<6.518,z-.78,999.),out=target[patch])
            cut[patch]|=d<6.518
    # Roadbed grading at the two open ends, and the river-side access streets
    for pts,extent in [(EASTWAY,5.8),(N_HIGH,5.6),(S_HIGH,5.6)]:
        for x,y,z in pts:
            i=round((y+930)/1.25);j=round((x+530)/1.25)
            patch=np.s_[i-6:i+7,j-6:j+7]
            d=np.hypot(xx[patch]-x,yy[patch]-y)
            np.minimum(target[patch],np.where(d<extent,z-.592,999.),out=target[patch])
    yy0=road_xy(xx,0);yy1=road_xy(xx,1)
    grd=(xx>=WEST-14)&(xx<316)&(yy>yy1-10.)&(yy<yy0+13.)
    np.minimum(target,np.where(grd,road_z(xx)-.684,999.),out=target)
    # The source is a surface model. At the western extent blend the road
    # clearance under mapped buildings into their actual apron, rather than
    # leaving a near-vertical 40 metre extrusion of the roof at the cutoff.
    bank_s=yy-yy0
    sides=np.maximum(np.maximum(0.,bank_s-10.9),np.maximum(0.,-bank_s-16.8))
    slope=np.maximum(-xx-354.,0.)*.484
    bowl=road_z(xx)+.018+sides*.607+slope
    fade_b=np.clip((-xx-286.2)/3.,0.,1.)*np.clip((xx+510.)/95.,0.,1.)*np.clip((124.-np.abs(bank_s))/43.,0.,1.)
    target-=np.maximum(target-bowl,0.)*fade_b
    # Correct the final underlying grade of the upper apron as it meets the city road
    cxy=road_xy(xx,3);grd=(xx>-72)&(xx<268)&(yy>cxy-13.8)&(yy<cxy+12.4)
    np.minimum(target,np.where(grd,cang_z(xx)-.673,999.),out=target)
    # The OSM harbour paths are substantial terraces. Keep the DEM a few centimetres
    # under their courses, including the gradients between them and the gangways.
    for waynum,level,drop,run in [(809713502,-9.96,-13.55,16.),(1416968883,-13.55,-16.99,13.),(1416968882,-16.99,-20.1,12.)]:
        edge=np.asarray(way(waynum))
        if edge[0,0]>edge[-1,0]:edge=edge[::-1]
        front=np.interp(xx,edge[:,0],edge[:,1])
        delta=front-yy
        area=(xx>edge[0,0]-7.)&(xx<edge[-1,0]+6.)&(delta>-4.4)&(delta<run+3.)
        depth=np.clip((delta-1.6)/(run-4.26),0,1)
        floor=level+(drop-level)*depth
        np.minimum(target,np.where(area,floor-.85,999.),out=target)
    # In the far skyline the raw DSM retains a false hill where the
    # Chongqing theatre's roof is. Ground the OSM footprint on its podium.
    X=xx-581.;Y=yy+695.
    u=X*.93969+Y*.34202;v=-X*.34202+Y*.93969
    margin=np.maximum(np.abs(u)-123.,np.abs(v)-53.)
    ramp=np.clip((42.-margin)/42.,0.,1.)
    target=np.minimum(target,target+(5.24-target)*ramp)
    out=np.rint(target*128+32768).astype('<u2')
    out.tofile(H/'HYC_play.r16')
    state=dict(min_change_metres=float((target-height).min()),max_change_metres=float((target-height).max()),changed_samples=int((out!=topo.arr).sum()),size=out.shape,hash=hashlib.sha256(out.tobytes()).hexdigest())
    (root/'Logs/roadbed.json').write_text(json.dumps(state,indent=2),encoding='utf8')
    return ndimage.binary_dilation(cut,iterations=2),height,target
def path_feature(w,name,pts,kind='road',runtime=True):
    # Downstream traffic and mission checkpoints consume exactly the surface samples.
    p=np.round(np.array(pts),4).tolist()
    row=dict(id=name,type=kind,points=p)
    if runtime:w.reroutes.append(row)
    return row

def route_export(w):
    A=fseq(-338.,312.,2.23)
    for k,center in enumerate([y0,y1]):
        for j in (-1,1):
            xl=A if k==0 else A[::-1]
            path_feature(w,'r'+str(k)+str(j+1),[(x,center(x)+1.687*j,low(x)+.027) for x in xl])
    path_feature(w,'east',EASTWAY)
    path_feature(w,'bore_in',INBOUND)
    path_feature(w,'bore_out',OUTBOUND)
    path_feature(w,'ramp_e',N_HIGH)
    path_feature(w,'ramp_w',S_HIGH[::-1])
    for s in [-1,1]:
        xl=fseq(-64.,232.,2.37)[::s]
        path_feature(w,'u'+str(1+s),[(x,cb(x)+2.*s,bright(x)+.031) for x in xl])
    for name,xa,xb,Y,Z in [('street',-28,184,lambda x:inner(x)+2.561,lambda x,y:walk_top(x,y)),
        ('river',-161,180,lambda x:outer(x)-2.099,lambda x,y:kerb(x)),('gallery',1.81,183.,lambda x:16.185,lambda x,y:12.5),
        ('city',14.71,184.,lambda x:62.25+2.583*fade(x,75.,82.71)*(1.-fade(x,86.91,93.91)),lambda x,y:40.56),('rail',19.,161.,lambda x:towpath(x)+1.529,lambda x,y:kerb(x))]:
        path_feature(w,name,[(x,Y(x),Z(x,Y(x))) for x in fseq(xa,xb,2.)],'foot')
    w.play['start']=[111.423,-2.894,walk_top(111.423,-2.894)]
    w.play['cars']=[dict(id=0,p=[116.73,y0(116.73)+1.688,low(116.73)],yaw=yaw_at(y0,116.73),name='江风 · 跑车'),
        dict(id=1,p=[33.18,y0(33.18)+1.688,low(33.18)],yaw=yaw_at(y0,33.18),name='石梯 · 越野'),
        dict(id=0,p=[109.68,cb(109.68)-4.46,bright(109.68)],yaw=yaw_at(cb,109.68)+180,name='渝光 · 跑车'),
        dict(id=1,p=[-76.4,y1(-76.4)-2.285,low(-76.4)],yaw=yaw_at(y1,-76.4)+180,name='渡口 · 越野')]
    w.play['streets']=['嘉陵江滨江路','沧白路','洪崖洞地下道']
def save_routes(w):
    g=[]
    for r in w.reroutes:
        pts=np.array(r['points'])
        length=distlist(pts)[-1]
        maxslope=max(abs(z)/max(.01,hypot(x,y)) for x,y,z in np.diff(pts,axis=0))
        g.append(dict(name=r['id'],type=r['type'],length=round(float(length),2),maxgrade=round(float(maxslope),3),start=pts[0].tolist(),end=pts[-1].tolist()))
    (root/'Logs/routes.json').write_text(json.dumps(g,indent=2,ensure_ascii=False),encoding='utf8')
if __name__=='__main__':
    class Survey:pass
    w=Survey();w.reroutes=[];w.play={}
    route_export(w)
    save_routes(w)
    cut,elev,out=cover_bore()
    print(sum(cut.ravel()),'tunnel mask samples',len(w.reroutes),'routes')
    for f in (EASTWAY,INBOUND,OUTBOUND,N_HIGH,S_HIGH):
        print('length',round(distlist(f)[-1],1),'start',f[0].round(2),'end',f[-1].round(2))

