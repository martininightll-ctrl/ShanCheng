"""Rebuild articulated sports coupe panels from Epic's local UE vehicle template FBX.
The shell is split on welded crease edges and a shortest seam down the front jamb.
Original UV0, weighted corner normals and supplied finish are retained. The cockpit,
inner panels, handles, rubber seals, badging, emitters and hinges are made here.
"""
from scgeom import *
import math
from lettering import text
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components,dijkstra
from scipy.spatial import cKDTree
def source(name):
    data=np.load(root/'Cache/Coachwork'/(name+'_0.npz'))
    return [data[key] for key in ('p','t','u','m','n')]
p,t,u,m,normals=source('SM_SportsCar')
assert t.shape==(55790,3)
def uv_islands(t,u):
 _,v=np.unique(np.c_[t.reshape(-1),np.round(u.reshape(-1,2),5)],axis=0,return_inverse=True)
 L=v.reshape(-1,3);nn=v.max()+1
 A=coo_matrix((np.ones(t.size),(L.ravel(),L[:,[1,2,0]].ravel())),shape=(nn,nn))
 _,gr=connected_components(A,directed=False)
 groups=gr[L[:,0]]
 return groups
island=uv_islands(t,u)
p0,imap=np.unique(np.round(p,5),axis=0,return_inverse=True)
tri=imap[t]
edge=np.sort(np.stack((tri,tri[:,[1,2,0]]),2).reshape(-1,2),axis=1)
def linked(edge):
  ar=np.lexsort(edge.T)
  a,b=ar[:-1],ar[1:]
  same=np.all(edge[a]==edge[b],1)
  return a[same]//3,b[same]//3,edge[a[same]]
A,B,E=linked(edge)
def around(t,i,j):
 L=((island[A]==i)&(island[B]==j))|((island[A]==j)&(island[B]==i))
 return E[L]
def line(i,j):
 mask=np.repeat(island==10,3)
 e=np.unique(edge[mask],axis=0)
 dist=np.linalg.norm(p0[e[:,0]]-p0[e[:,1]],axis=1)
 cost=dist*(1+72*(p0[e][:,:,0].mean(1)-.69)**2)
 n=len(p0)
 d,b=dijkstra(coo_matrix((cost,(e[:,0],e[:,1])),shape=(n,n)),directed=False,indices=i,return_predecessors=True)
 assert np.isfinite(d[j])
 path=[j]
 while path[-1]!=i:path.append(b[path[-1]])
 return np.sort(np.array([path[1:],path[:-1]]).T,axis=1)
def section(e):
 N=len(t)
 block=set(map(tuple,e.tolist()))
 sel=np.array([tuple(pair) not in block for pair in E.tolist()])
 _,gr=connected_components(coo_matrix((np.ones(sel.sum()),(A[sel],B[sel])),shape=(N,N)),directed=False)
 return gr

def seams():
    left=np.concatenate((around(t,443,404),around(t,412,404),line(19197,19149)))
    right=np.concatenate((around(t,458,404),around(t,256,404),line(19196,19148)))
    for loop in (left,right):assert np.all(np.unique(loop,return_counts=True)[1]==2)
    parts=section(np.concatenate((left,right)))
    a=parts==parts[island==482][0]
    b=parts==parts[island==490][0]
    assert a.sum()==b.sum()==994
    return ~(a|b),a,b,left,right

def raw(piece,mat,mask,colour=(255,255,255,255)):
    ids=t[mask]
    ps=p[ids].reshape(-1,3)*[1.,-1.,1.]
    ns=normals[mask].reshape(-1,3)*[1.,-1.,1.]
    uv0=u[mask].reshape(-1,2)*[1.,-1.]+[0,1.]
    if mat=='MotorScreen':uv0=ps[:,:2].copy()
    # Unique only by all attributes, so hard edges and UV borders stay discontinuous.
    _,ix,remap=np.unique(np.round(np.c_[ps,ns,uv0],7),axis=0,return_inverse=True,return_index=True)
    vtx=np.tile(np.asarray(colour,np.uint8),(len(ix),1))
    if mat=='SportPaint':
        x,y,z=ps[ix].T
        # Sediment along rocker panels and behind the front/rear wheel arches.
        flow=np.maximum(np.exp(-np.square((x-.745)/.575)),np.exp(-np.square((x+1.963)/.388)))
        footprint=np.clip((.67-z)*1.72,0.,1.)**1.37
        rear=np.clip((-1.766-x)*.896,0.,.4)
        weight=.04+footprint*.796+rear*.57+np.clip((abs(y)-.764)*4.886,0.,1.)*flow*np.clip(.75-z,0.,.4)
        vtx[:,3]=np.clip(weight*255.,0.,255.).round().astype(np.uint8)
    piece.addraw(mat,ps[ix],ns[ix],uv0[ix],vtx,remap.reshape(-1,3)[:,[0,2,1]])
def ribbon(piece,points,r,mat,c,sides=9):
    for a,b in zip(points[:-1],points[1:]):
        if np.linalg.norm(np.subtract(b,a))>=.0002:piece.tube(a,b,r,mat,c,sides)
def closed_path(e):
    pairs=defaultdict(list)
    for i,j in e:pairs[i].append(j);pairs[j].append(i)
    sequence=[e[0,0],e[0,1]]
    for k in range(len(e)-1):
        j,h=sequence[-1],sequence[-2]
        sequence.append(next(q for q in pairs[j] if q!=h))
    assert sequence[0]==sequence[-1]
    return p0[sequence]*[1.,-1.,1.]

def lining(w,hull,door,sign,e,mask):
    # Interlocking lips of the door, trimmed reveal and the seal on the fixed body.
    outer=closed_path(e)
    inner=outer.copy()
    inner[:,1]=sign*np.maximum(.51,np.minimum(.815,np.abs(outer[:,1])-.046))
    inner[:,0]*=.993
    inner[:,2]=.56+(inner[:,2]-.56)*.978
    well=outer.copy()
    well[:,1]=sign*np.maximum(.483,np.minimum(.66,np.abs(outer[:,1])-.092))
    well[:,2]=.56+(well[:,2]-.56)*1.037
    for j in range(len(e)):
        a,b=outer[j:j+2];h,k=inner[j:j+2];v,g=well[j:j+2]
        if np.linalg.norm(a-b)<1e-4:continue
        hull.quad(a,b,g,v,'MotorSeal','211e1f')
        door.quad(a,b,k,h,'MotorSeal','482122')
    ribbon(door,inner,.008,'MotorSeal','161619',7)
    ribbon(hull,outer,.00256,'MotorSeal','201819',6)
    ribbon(hull,well,.017,'MotorSeal','151417',9)
    # Reverse liner follows the outer sheet under the window, smoked inner glass above.
    idx=t[mask].reshape(-1)
    ps=p[idx]*[1.,-1.,1.]
    ps[:,1]=sign*np.maximum(.51,np.minimum(.815,np.abs(ps[:,1])-.046))
    ps[:,0]*=.993
    ps[:,2]=.56+(ps[:,2]-.56)*.978
    ns=normals[mask].reshape(-1,3)*[-1,1,-1]
    uv0=u[mask].reshape(-1,2)*[1,-1]+[0,1]
    col=np.full((len(ps),4),255,np.uint8)
    col[:,:3]=np.where((ps[:,2]>.774)[:,None],[19,21,24],[34,32,33])
    door.addraw('MotorSeal',ps,ns,uv0,col,np.arange(len(ps)).reshape(-1,3))
    def q(x,y,z):return (x,y*sign,z)
    door.box(q(.043,.803,.463),(.858,.089,.351),'MotorTrim','242329',bevel=.034)
    door.box(q(.035,.756,.429),(.68,.089,.058),'MotorHide','373332',bevel=.027)
    door.box(q(.035,.75,.392),(.616,.077,.015),'Metal','b4a5a1',bevel=.007)
    ribbon(door,[q(-.08,.724,.426),q(.063,.7,.489),q(.187,.741,.578)],.018,'MotorHide','382b2b',14)
    door.box(q(.26,.752,.6),(.142,.013,.05),'MotorTrim','0d0c0f',bevel=.006)
    door.box(q(.26,.745,.6),(.093,.013,.011),'Metal','b2a49f',bevel=.004)
    for z in [.302,.662]:
        hull.tube(q(.704,.948,z-.045),q(.704,.948,z+.045),.024,'Metal','403438',12)
        hull.box(q(.735,.938,z),(.084,.106,.05),'Metal','211c22',bevel=.009)
    # Flush handle at the entry contact point. A trim groove surrounds the insert.
    # Locate it on the door mesh, allowing for the strongly curved surface.
    from scipy.interpolate import LinearNDInterpolator
    a=np.unique(t[mask])
    q0=p[a]
    q0=q0[(q0[:,1]*-sign>.735)&(q0[:,0]<.0)&(q0[:,2]>.34)&(q0[:,2]<.793)]
    fn=LinearNDInterpolator(q0[:,[0,2]],np.abs(q0[:,1]))
    for radius,z,colour,mat in [(.018,.669,'251919','MotorSeal'),(.0105,.671,'ba8a78','Metal')]:
        points=[]
        for x in np.linspace(-.512,-.322,14):
            y=fn([x,z]).item()
            if np.isfinite(y):points.append(q(x,y+(.017 if mat=='Metal' else .0065),z))
        if len(points)>2:
            ribbon(door,points,radius,mat,colour,12)
            for i in (0,-1):door.orb(points[i],(radius,)*3,mat,colour,10,7)
    # Door sill and interior valance.
    hull.box(q(.049,.625,.145),(1.243,.194,.101),'MotorTrim','242429',bevel=.023)
    hull.box(q(.049,.671,.199),(.862,.064,.013),'Metal','786e66',bevel=.005)

def washers(hull):
    def z(x,y):return 1.202-.137*x-.469*x*x-.161*y*y-.136*y**4-.062*x*y*y+.205*x**3
    for i,(x,y,L,a) in enumerate([(.897,-.437,.568,.057),(.963,.037,.517,.236)]):
        def pt(s,d=0.,h=0.):
            X=x-s*math.sin(a)-d*math.cos(a)
            Y=y+s*math.cos(a)-d*math.sin(a)
            return (X,Y,z(X,Y)+h+.0073)
        alpha=34+194*i
        def arm(s,v,h,r,c,dy=0.):
            base=hull.count
            for t,q in zip(s[:-1],s[1:]):
                hull.tube(pt(t,v+dy*t,h),pt(q,v+dy*q,h),r,'MotorWipes',tone(c,1,alpha),8,caps=False)
            data=np.frombuffer(hull.verts,dtype='<f4').reshape(-1,9)
            data[base:,6:8]=data[base:,:2]
        hull.tube(pt(.0,0,-.021),pt(0,0,.032),.0145,'MotorSeal','191d1e',14)
        arm(np.linspace(.0,L*.577,11),0.,.025,.0052,'25262a',-.071)
        arm(np.linspace(.099,L,20),0.,.0,.0036,'191a1c')
        arm(np.linspace(.113,L-.011,20),0.,.0053,.0054,'323337')
        arm(np.linspace(L*.438,L*.639,6),-.0066,.0152,.0088,'202225',-.018)

def bulkhead(hull,rest):
    # Reverse-facing lining offset into the roof skin. Leave apertures for the original glass.
    take=rest & (p[t,2].max(1)>.741) & (p[t,0].mean(1)>-1.01) & (p[t,0].mean(1)<1.163) & (island!=425)
    ps=p[t[take]].reshape(-1,3)*[1.,-1.,1.]
    n=normals[take].reshape(-1,3)*[1.,-1.,1.]
    ps[:,2]-=.011
    ps[:,1]*=.99
    uv0=ps[:,[0,1]]*1.27
    col=np.tile(np.asarray([46,46,51,255],dtype=np.uint8),(len(ps),1))
    hull.addraw('MotorHide',ps,-n,uv0,col,np.arange(len(ps)).reshape(-1,3))
    # Pedals, heel contact pad, threshold, centre switches and backlit running stitch.
    for j,y0 in enumerate([-.508,-.376,-.232]):
        w=[.077,.084,.058][j]
        x=.687 if j==0 else .751
        ang=-.027 if j==0 else .017
        hull.tube((x-.069,y0,.396),(x,y0,.254),.017,'Metal','3e4044',10)
        hull.beam((x,y0,.305),(x-.055,y0,.178),w,'Metal','aeaba7',.022,up=(-1.,0.,0.),bevel=.008)
        for d in [.205,.225,.245,.265,.285]:
            off=x-.068+(d-.182)*.434
            hull.tube((off,y0-w*.39,d),(off,y0+w*.39,d),.005,'MotorSeal','363433',7)
    for j in range(4):
        hull.box((.164+j*.042,0.,.387),(.031,.085,.023),'MotorBlack','232329',bevel=.005)
        hull.box((.164+j*.042,.007,.401),(.005,.054,.005),'MotorLCD','88cbec')
    for j in range(29):
        y=(j-14)*.042
        hull.box((.406,y,.692),(.011,.027,.002),'MotorHide','c79872')
    for s in (-1.,1.):
        hull.box((.383,s*.419,.139),(.578,.382,.013),'MotorSeal','17171a',bevel=.006)
        hull.tube((.418,s*.12,.62),(.418,s*.662,.62),.004,'MotorLCD','d78c67',8)
        hull.tube((.168,s*.578,1.079),(.893,s*.602,.793),.026,'MotorTrim','171920',13,.031)
    hull.box((.287,0.,1.078),(.128,.218,.047),'MotorTrim','1a171a',bevel=.019)
    hull.box((.281,0.,1.054),(.035,.131,.012),'MotorLCD','e6b676',bevel=.005)

def dial_case(m,p):
    # Rolled aluminium gauge bezel and charcoal face behind glass.
    axis=(.981,0,-.192)
    m.tube(add(p,mul(axis,.0029)),add(p,mul(axis,.023)),.0524,'MotorSeal','111517',45)
    for r,d,c in [(.0522,.0022,'757c85'),(.0501,.0016,'c9b49b')]:
        points=[add(p,(r*b*.194-d,r*a,r*b*.981)) for a,b in circle(57)]
        ribbon(m,points,.00126,'Metal',c,6)
    for j in range(9):
        theta=math.radians(-133.+j*33.25)
        a,b=math.sin(theta),math.cos(theta)
        v=(.0069*b,.036*a,.035*b)
        m.tube(add(p,v),add(p,mul(v,.92)),.00108,'MotorLCD','e3e3ce' if j<7 else 'fc6b3c',7)
    m.box(add(p,(.0004,0.,-.024)),(.003,.025,.008),'MotorBlack','162e36',bevel=.001)
    for j in range(3):m.box(add(p,(-.002,j*.006-.006,-.024)),(.001,.004,.0015),'MotorLCD','90c2b9')
def cowl(h):
    # Seal the inside of the nose. The template exterior is single sided and the
    # lower windshield rail is 6-7 cm above the original instrument pad.
    # Return the curved dash into the *measured* raked glass edge. Cope the two
    # ends at the A pillars. The footwell and wheel arch have their own bulkhead.
    h.box((.881,0.,.42),(.133,1.41,.642),'MotorSeal','151719',bevel=.025)
    h.box((.731,0.,.656),(.275,1.466,.17),'MotorSeal','101215',bevel=.043)
    for s in (-1.,1.):
        h.box((.665,s*.71,.51),(.42,.102,.478),'MotorTrim','242329',bevel=.042)
        h.box((.33,s*.713,.705),(.78,.082,.107),'MotorHide','292125',bevel=.021)
    pts=p[np.unique(t[island==425])]
    rim=pts[(pts[:,2]<.823)&(pts[:,0]>.777)]
    rim=rim[np.argsort(rim[:,1])]
    assert len(rim)>=14
    def at(y,v):
        x=float(np.interp(y,rim[:,1],rim[:,0])); z=float(np.interp(y,rim[:,1],rim[:,2]))
        edge=float(np.clip((abs(y)-.587)*6.53,0.,1.))
        a=x-.021-.065*edge
        b=z-.008-.029*edge
        return (.452+v*(a-.452),y,.726+(b-.726)*(v*(2.-v))*.96+.0068*math.sin(v*math.pi))
    ys=np.linspace(-.735,.735,89); strip=np.linspace(0.,1.,20)
    for l,r in zip(ys,ys[1:]):
        for a,b in zip(strip,strip[1:]):
            h.quad(at(l,a),at(l,b),at(r,b),at(r,a),'MotorHide','29282c',front=(0.,0.,1.))
        a=at(l,1.); b=at(r,1.)
        la=(a[0]+.094,l,a[2]-.006);lb=(b[0]+.094,r,b[2]-.006)
        h.quad(a,la,lb,b,'MotorSeal','16171a',front=(0.,0.,1.))
        h.quad(la,(la[0],l,.631),(lb[0],r,.631),lb,'MotorSeal','111316',front=(-1.,0.,0.))
        h.tube(a,b,.0064,'MotorSeal','15161a',9,caps=False)
    for s in (-.735,.735):
        for a,b in zip(strip,strip[1:]):
            u,v=at(s,a),at(s,b)
            h.quad(u,v,(v[0],s,.632),(u[0],s,.632),'MotorSeal','17171b')
    # Twin louvres, brush-satin trim and a rolled lip around the gauge binnacle.
    for sign in (-1.,1.):
        for row in range(5):
            pts=[at(sign*y,.717+.029*row) for y in np.linspace(.087,.493,29)]
            ribbon(h,pts,.0043,'MotorSeal','0d0d10',8)
        pts=[at(sign*y,.655) for y in np.linspace(.073,.497,38)]
        ribbon(h,pts,.00164,'Metal','6f655f',8)
    for Y in [-.36,.34]:
        h.box((.42,Y,.714),(.092,.387,.062),'MotorHide','302b2e',bevel=.029)
        h.tube((.372,Y-.143,.704),(.372,Y+.143,.704),.0024,'MotorLCD','b77448',10)
    for y in np.arange(-.634,.642,.009):
        h.tube((.389,y,.737),(.389,y+.0056,.737),.00086,'MotorHide','956952',7)
    for j in [-1,1]:
        h.tube((.419,j*.645,.73),(.822,j*.607,.787),.022,'MotorSeal','1c1c20',17,.018)
def cabin(hull,helm):
    cowl(hull)
    hull.box((-.622,0,.849),(.062,1.284,.517),'MotorTrim','131619',bevel=.028)
    hull.box((.035,0,.097),(1.357,1.392,.068),'MotorTrim','1d1c1d',bevel=.03)
    hull.box((-.541,0,.412),(.172,1.477,.675),'MotorTrim','151619',bevel=.042)
    hull.box((.568,0,.564),(.314,1.406,.302),'MotorHide','201f23',bevel=.091)
    hull.box((.539,0,.697),(.312,1.318,.08),'MotorTrim','18161a',bevel=.037)
    hull.box((.08,0,.241),(.856,.149,.225),'MotorTrim','18171b',bevel=.042)
    hull.box((.08,0,.36),(.413,.129,.037),'Metal','46494d',bevel=.017)
    hull.box((-.093,0,.392),(.265,.123,.047),'MotorHide','211e20',bevel=.021)
    hull.box((.424,0,.588),(.053,.258,.14),'Metal','332f32',bevel=.021)
    hull.box((.395,0,.589),(.013,.231,.111),'Film','091723',bevel=.006)
    for s in [-1.,1.]:
        y=.354*s
        hull.box((.43,y,.558),(.117,.491,.072),'MotorTrim','171618',bevel=.027)
        hull.box((.412,y,.608),(.134,.372,.017),'Metal','544c49',bevel=.008)
        for i in range(-11,12):
            hull.box((.369,y+i*.016,.555),(.015,.005,.033),'Metal','312e2f',bevel=.002)
        hull.box((-.055,y,.172),(.49,.473,.083),'MotorHide','352729',bevel=.037)
        hull.box((-.047,y,.202),(.435,.322,.043),'MotorTrim','262124',bevel=.018)
        hull.box((-.287,y,.491),(.138,.456,.592),'MotorHide','241f20',bevel=.066)
        hull.orb((-.287,y,.836),(.092,.136,.163),'MotorHide','292024',24,16)
        for j in [-1.,1.]:
            hull.orb((-.221,y+j*.187,.496),(.104,.064,.305),'MotorHide','442327',18,12)
            hull.orb((-.054,y+j*.204,.214),(.24,.052,.052),'MotorHide','462028',19,11)
            ribbon(hull,[(-.172,y+j*.144,.264),(-.17,y+j*.152,.436),(-.16,y+j*.15,.548),(-.183,y+j*.128,.72)],.0026,'Panel','b98d72',6)
    hub=(.301,-.36,.573)
    hull.tube(hub,(.518,-.36,.528),.039,'MotorSeal','1d171b',20)
    helm.orb(hub,(.035,.068,.062),'MotorHide','241b1c',32,16)
    ring=[add(hub,(.0439*s,.17*c,.1642*s)) for c,s in circle(72)]
    ribbon(helm,ring,.0179,'MotorHide','221e20',14)
    for k in (0,36,52,56):
        helm.tube(hub,ring[k],.021,'Metal','594c49',12,.012)
        helm.tube(add(hub,(-.006,0.,0.)),add(ring[k],(-.009,0.,0.)),.018,'MotorTrim','28242a',12,.011)
    for j in (-1,1):
        helm.box((.281,-.36+j*.094,.572),(.024,.055,.032),'MotorTrim','1b1c1f',bevel=.008)
        for k in range(4):
            helm.box((.268,-.36+j*(.079+.011*k),.572),(.004,.008,.015),'MotorBlack','636978',bevel=.0018)
        # Backlit cluster behind the rim. Two dial rings and individual hash marks.
        center=(.371,-.36+j*.069,.636)
        arc=[add(center,(.009*b,.047*a,.046*b)) for a,b in circle(45)]
        ribbon(hull,arc,.0013,'MotorLCD','80dcf4',5)
        dial_case(hull,center)
        # Moving needles are separate components driven by Chaos RPM and speed.
        for a,b in circle(30)[:-1]:
            if b<-.61:continue
            v=(.008*b,.044*a,.043*b)
            hull.tube(add(center,v),add(center,mul(v,.888)),.0009,'MotorLCD','ceddeb',5)
    ribbon(helm,ring[17:20],.01815,'MotorTrim','a55539',14)
    # Crimped headliner edge and black glass surround.
    for s in (-1,1):
        for z in [.774,.795]:
            hull.tube((.082,s*.739,z),(-.463,s*.71,z),.008,'MotorSeal','191817',10)
    hull.tube((.37,0,1.086),(.314,0,1.024),.014,'MotorTrim','231c1e',10)
    hull.box((.302,0,1.024),(.037,.241,.062),'MotorSeal','12161b',bevel=.014)
    hull.box((.283,0,1.024),(.005,.222,.046),'Mirrored','5a6c77',bevel=.002)

def wingmirror(door,sign):
    # One broad wet seal, stalk and a tapered double shell. Glass faces the driver's eye.
    def p(x,y,z):return (x,sign*y,z)
    door.orb(p(.371,.784,.778),(.081,.041,.036),'MotorSeal','191e23',24,14)
    for j in [-1.,1.]:
        door.tube(p(.369+.032*j,.788,.772),p(.351+.028*j,.887,.796),.0174,'MotorBlack','332f37',12,.013)
        door.tube(p(.351+.028*j,.887,.796),p(.316+.019*j,.957,.864),.013,'MotorBlack','292c32',12,.016)
    def pt(s,f):
        c=math.cos(s);h=math.sin(s);extent=math.sin(f*.5*math.pi)**.717
        ey=(.124+.008*h)*c*extent
        return p(.294+.119*math.cos(f*.5*math.pi)+.262*ey,1.009+ey,.881+.0587*h*extent+.082*ey)
    steps=list(np.linspace(0.,2.*pi,39))
    for j in range(12):
        for a,b in zip(steps[:-1],steps[1:]):
            i=.008+.992*j/12;ii=.008+.992*(j+1)/12
            c='272934' if math.sin(a)>.02 else '141519'
            door.quad(pt(a,i),pt(a,ii),pt(b,ii),pt(b,i),'MotorBlack' if j<11 else 'MotorSeal',c,front=(1.,sign*math.cos(a),math.sin(a)))
    for a,b in zip(steps[:-1],steps[1:]):
        A=pt(a,1.);B=pt(b,1.)
        U=add(A,(-.012,0.,0.));V=add(B,(-.012,0.,0.))
        door.quad(A,B,V,U,'MotorSeal','121318',front=(0.,sign*math.cos(a),math.sin(a)))
        door.tri(U,V,p(.275,1.009,.881),'Mirrored','8092a1',front=(-1.,sign*.27,0.))
        door.tube(U,V,.0043,'MotorSeal','18191e',9,caps=False)
    light=[]
    for s in np.linspace(-.156,.965,29):
        f=math.asin(abs(s)**(1/.717))*2./pi
        light.append(add(pt(0 if s>=0 else pi,f),(.001,0,-.002)))
    ribbon(door,light,.0033,'Metal','9ba5a8',8)

def optics(hull,a,b,ids):
    # Barycentric ray/surface intersection in YZ. Projector bowls and the running
    # lights conform to the actual lens, including its double curvature at the edges.
    for main,j in ((True,5),(False,7)):
        A=a[b[ids==j]][:,0,:];B=a[b[ids==j]][:,1,:]-A;C=a[b[ids==j]][:,2,:]-A
        A=A*[1,-1,1];B=B*[1,-1,1];C=C*[1,-1,1]
        den=B[:,1]*C[:,2]-B[:,2]*C[:,1]
        den=np.where(abs(den)<1.e-12,1.e-27,den)
        def surface(y,z,d):
            u=((y-A[:,1])*C[:,2]-(z-A[:,2])*C[:,1])/den
            v=((z-A[:,2])*B[:,1]-(y-A[:,1])*B[:,2])/den
            mask=(u>-.000001)&(v>-.000001)&(u+v<=1.000001)
            X=A[:,0]+u*B[:,0]+v*C[:,0]
            if not np.any(mask):raise RuntimeError((y,z,j))
            return (float(X[mask].max())+d,sign*y,z)
        for sign in [-1.,1.]:
            def strip(coords,r,mat,col,d=.009):
                pts=[]
                for p,q in zip(coords[:-1],coords[1:]):
                    for y,z in np.linspace(p,q,5):
                        try:pts.append(surface(y,z,d))
                        except RuntimeError:pass
                if len(pts)>1:ribbon(hull,pts,r,mat,col,9)
            if main:
                points=[(.567,.553),(.621,.552),(.699,.563),(.76,.583),(.813,.611),(.853,.635),(.873,.666),(.866,.682)]
                strip(points,.0093,'Metal','879196',.0067)
                strip(points,.0057,'MotorFront','c6ecff',.013)
                strip([(.606,.562),(.676,.578),(.747,.599),(.79,.615)],.0022,'MotorFront','6385a3')
                for i,(y0,z0,R) in enumerate([(.657,.629,.0373),(.738,.652,.0327),(.805,.665,.0223)]):
                    def arc(s,r,d):
                        return surface(y0+math.cos(s)*R*r,z0+.829*math.sin(s)*R*r+math.cos(s)*.133*R*r,d)
                    steps=np.linspace(0.,2*pi,25)
                    for r0,r1,d0,d1,mat,c in [(.006,.36,.017,.017,'MotorFront','e1f6ff'),(.36,.63,.017,.015,'MotorFront','6484b0'),
                                              (.63,.837,.015,.014,'Mirrored','859293'),(.837,.944,.014,.018,'MotorTrim','1c2531'),(.944,1.,.018,.018,'Metal','9cabb2')]:
                        for s,t0 in zip(steps,steps[1:]):
                            hull.quad(arc(s,r0,d0),arc(s,r1,d1),arc(t0,r1,d1),arc(t0,r0,d0),mat,c,front=(1.,sign*.364,.568))
                    strip([(y0-R*.74,z0),(y0+R*.74,z0+.003)],.0016,'MotorFront','f2f6fa',.019)
            else:
                strip([(.746,.398),(.81,.402),(.854,.413),(.913,.428),(.933,.429)],.0043,'MotorFront','badfee',.0076)

def lamps(hull):
    # Place the daytime running light strips along the optical units.
    a,b,uv,mats,n=source('SM_SportsCar_Glass')
    ids=uv_islands(b,uv)
    optics(hull,a,b,ids)
    for j in (3,4,5,6,7,8):
        rear=j in (3,4)
        points=a[b[ids==j].flatten()]*[1,-1,1]
        ns=n[ids==j].reshape(-1,3)*[1,-1,1]
        uv0=uv[ids==j].reshape(-1,2)*[1,-1]+[0,1]
        pts=points+ns*.0026
        v=(points[:,1]-points[:,1].min())/np.ptp(points[:,1])
        z=points[:,2]
        w=(z-z.min())/np.ptp(z)
        c=np.full((len(v),4),255,np.uint8)
        k='MotorTails' if rear else 'MotorBlack'
        if rear:
            c[:,:3]=np.array([244,20,9])*np.clip(.113+.24*w+.58*(w-.12)**2,.12,.92)[:,None]
        else:
            c[:,:3]=np.array([162,202,217])*(.097+.172*w)[:,None]
        hull.addraw(k,pts,ns,uv0,c,np.arange(len(c)).reshape(-1,3)[:,[0,2,1]])
    for s in [1.,-1.]:
        shape=[(2.17,.421,.56),(2.141,.508,.556),(2.114,.576,.559),(2.079,.641,.585),(2.03,.698,.589),(1.992,.746,.585),(1.964,.78,.586)]
        ribbon(hull,[(-x,y*s,z+.004) for x,y,z in shape],.0099,'MotorTails','ff2912',10)
        for k in range(3):
            pts=[(-x+.014*k,s*(y-.011*k),z+.0127*k) for x,y,z in shape[2:6]]
            ribbon(hull,pts,.0037,'MotorTails','ff3824',7)
    hull.tube((-2.128,-.086,.203),(-2.128,.086,.203),.012,'MotorStop','ff2813',9)
    # Bespoke test plate, no registration of an actual vehicle is intended.
    hull.box((-2.054,0,.383),(.229,.416,.141),'MotorTrim','222225',bevel=.016)
    hull.box((-2.171,0,.383),(.015,.453,.148),'Enamel','d9d2b6',bevel=.006)
    hull.box((-2.181,0,.383),(.006,.438,.132),'PlateBlue','0f3c9c',bevel=.0027)
    text(hull,(-2.188,0,.383),'渝A·SC026',.096,'fffef6',2,-90.,width=.392,mat='MotorInk')
    for i in (-1.,1.):
        for j in (-1.,1.):
            hull.tube((-2.18,i*.166,.383+j*.056),(-2.19,i*.166,.383+j*.056),.006,'Metal','c5c4bf',10)
        hull.box((-2.155,i*.128,.462),(.055,.088,.013),'MotorFront','cbd2df',bevel=.004)
def coach(w):
    for mat in (spec('SportUnder',rough=.36,metal=.37),spec('SportPaint',rough=.184,metal=.37,kind='coupe'),
                spec('MotorLCD',rough=.28,glow=.95),spec('MotorBlack',rough=.197,metal=.42),spec('Mirrored',rough=.084,metal=.827),
                spec('MotorPane',kind='quarterlight',two=True,rough=.076,metal=.153),
                spec('MotorScreen',kind='windshield',two=True,rough=.078,metal=.122),
                spec('MotorWipes',kind='blade',rough=.419,metal=.346),
                spec('MotorTrim',rough=.47),spec('MotorHide',rough=.564),spec('MotorSeal',rough=.69,two=True),
                spec('MotorTails',glow=.1,rough=.19,metal=.186,two=True),spec('MotorFront',glow=.03,rough=.19,metal=.23,two=True),
                spec('MotorStop',glow=.09,rough=.21,metal=.22),spec('PlateBlue',glow=1.006,rough=.249),
                spec('MotorInk',base='Assets/Derived/Signs.png',kind='sign',glow=1.947,rough=.24,two=True)):w.mat(mat)
    rest,l,r,e1,e2=seams()
    def part(k):return w.mesh('SCoupe'+k,'Motor',auto=False,nanite=False)
    hull=part('Hull')
    raw(hull,'SportUnder',rest&(m==0));raw(hull,'SportPaint',rest&(m==1)&(island!=425))
    raw(hull,'MotorScreen',island==425,(41,63,76,62))
    washers(hull)
    for key,sel,sign,e in [('Left',l,-1.,e1),('Right',r,1.,e2)]:
        door=part(key)
        pane=sel&np.isin(island,[482,490])
        raw(door,'SportPaint',sel&~pane)
        raw(door,'MotorPane',pane,(37,48,59,83))
        lining(w,hull,door,sign,e,sel&~pane)
        wingmirror(door,sign)
    bulkhead(hull,rest)
    cabin(hull,part('Steering'))
    needle=part('Hand')
    needle.tube((.0,.0,-.009),(.0,.0,.037),.00194,'MotorLCD','ff4b18',9,.00118)
    needle.tube((-.004,0.,0.),(.004,0.,0.),.0052,'Metal','cfb89f',14)
    needle.tube((-.005,0.,0.),(-.004,0.,0.),.0039,'MotorTrim','221e1a',14)
    trail=part('TrailDash')
    trail.tube((.45,-.39,1.081),(.817,-.39,.983),.036,'MotorTrim','1c2027',18)
    trail.box((.61,-.39,1.124),(.159,.357,.151),'MotorTrim','161d22',bevel=.027)
    trail.box((.557,-.39,1.196),(.133,.332,.023),'MotorSeal','323134',bevel=.01)
    for j in [-1,1]:
        centre=(.521,-.39+j*.069,1.144)
        dial_case(trail,centre)
        ring=[add(centre,(.009*b,.047*a,.046*b)) for a,b in circle(45)]
        ribbon(trail,ring,.00127,'MotorLCD','ffac63',5)
        for a,b in circle(30)[:-1]:
            if b<-.61:continue
            v=(.008*b,.044*a,.043*b)
            trail.tube(add(centre,v),add(centre,mul(v,.888)),.0009,'MotorLCD','fbeece',5)
    lamps(hull)
if __name__=='__main__':
    w=World('coachtest');coach(w);w.save()

