"""Vanso office directory, lobby lettering and the original V01 pennant.
These are internal game props. No tenants are identified or represented.
"""
from scgeom import *
from craft import Frame
from lettering import locate,GlyphAtlas
from fontTools.pens.basePen import BasePen
from shapely.geometry import Polygon
import shapely
import mapbox_earcut as earcut
atlas=GlyphAtlas(2048,2048,128)
def glyphs(w):
    w.mat(spec('Directory',stage/'Directory.png',kind='sign',rough=.394,glow=.44,two=True))
    w.mat(spec('ShineTitle',stage/'Directory.png',kind='sign',rough=.326,glow=2.697,two=True))
def label(m,R,p,word,h,c='fff4c9',stretch=None,lit=False,font=2):
    atlas.text(m,R.at(p),word,h,c,font,R.angle,width=stretch,mat='ShineTitle' if lit else 'Directory')
def here(R,p=(0.,0.,0.),delta=0.):return Frame(R.at(p),R.angle+delta)
class Draw(BasePen):
    def __init__(self,gs):
        BasePen.__init__(self,gs)
        self.contours=[]
    def _moveTo(self,pt):self.seq=[pt]
    def _lineTo(self,pt):self.seq.append(pt)
    def _curveToOne(self,b,c,d):
        a=self.seq[-1]
        for u in np.linspace(1/13,1.,13):
            v=1.-u
            self.seq.append(tuple(v**3*k+3*v*v*u*l+3*v*u*u*j+u**3*i for k,l,j,i in zip(a,b,c,d)))
    def _qCurveToOne(self,b,c):
        a=self.seq[-1]
        for u in np.linspace(.1,1.,10):self.seq.append(tuple((1.-u)**2*k+2.*(1.-u)*u*l+u*u*j for k,l,j in zip(a,b,c)))
    def _closePath(self):
        if len(self.seq)>=3:self.contours.append(Polygon(self.seq).buffer(0))
    def _endPath(self):self._closePath()
@lru_cache(maxsize=5)
def mark(letters):
    out=[];x=0.
    for i,k in enumerate(letters):
        f,g,gs,unit0=locate(2,k);pen=Draw(gs);g.draw(pen)
        base=Polygon()
        for ring in pen.contours:base=base.symmetric_difference(ring)
        x0,y0,x1,y1=base.bounds
        if i:x+=unit0*(.039 if k=='a' else .087)
        base=shapely.affinity.translate(base,xoff=x-x0)
        x+=x1-x0
        out.append(base)
    union=shapely.union_all(out)
    a,b,c,d=union.bounds
    return shapely.affinity.scale(shapely.affinity.translate(union,-(a+c)/2.,-(b+d)/2.),
             xfact=1./(d-b),yfact=1./(d-b),origin=(0.,0.))
def prism(m,R,geo,depth,front='Filament',ink='fff2d1',side='Bronze',edge='c29155'):
    for part in shapely.get_parts(geo):
        if part.is_empty or part.geom_type!='Polygon':continue
        part=shapely.orient_polygons(part)
        loops=[np.asarray(t.coords[:-1],dtype='<f8') for t in (part.exterior,*part.interiors)]
        xy=np.concatenate(loops)
        tri=earcut.triangulate_float64(xy,np.cumsum([len(r) for r in loops],dtype='u4'))
        p=[R.pt(-a,-depth,b)for a,b in xy]
        q=[R.pt(-a,0.,b)for a,b in xy]
        for i,j,k in tri.reshape(-1,3):
            m.tri(p[i],p[j],p[k],front,ink,front=R.front())
            m.tri(q[i],q[j],q[k],side,edge,front=R.y)
        j=0
        for r in loops:
            for k in range(len(r)):
                a=j+k;b=j+(k+1)%len(r)
                if np.linalg.norm(r[k]-r[(k+1)%len(r)])<1.e-6:continue
                m.quad(q[a],q[b],p[b],p[a],side,edge)
            j+=len(r)
def logo(m,R,p,h,depth,front='Filament',ink='fff3ce',side='Bronze',edge='b18c64',word='Vanso'):
    un=mark(word)
    # Perimeter tolerance below half a millimetre at one metre distance.
    shape=shapely.affinity.scale(un,xfact=h,yfact=h,origin=(0.,0.)).simplify(min(.00039*h,.00062))
    prism(m,here(R,p),shape,depth,front,ink,side,edge)
    return shape.bounds[2]-shape.bounds[0]
def pennant(m,R,p,h,depth=.016,luminous=True):
    C=here(R,p)
    for i,points in enumerate([
        [(-.59,.39),(-.307,.39),(-.019,-.132),(-.161,-.407)],
        [(-.114,-.48),(.146,-.48),(.612,.48),(.351,.48)],
        [(-.187,.264),(-.017,-.045),(.157,.264)]]):
        g=Polygon([(a*h,b*h) for a,b in points])
        prism(m,C,g,depth,'Filament' if luminous else 'Enamel',('ffefc8','9ce4de','ff804a')[i],'Bronze','b48c60')
def crown(w,t,R,L,index):
    h=t['h']+2.293
    width=min(15.117,L-.827)
    dim=min(2.681,width/(2.*mark('Vanso').bounds[2]))
    # Offset the letters from the rooftop plant. The fascia follows the surveyed facade normal.
    m=w.mesh('Vanso_Crown_%02d'%index,'Skyline',origin=R.pt(L*.5,0.,h))
    left=L*.5
    for x in np.arange(-width*.5+.32,width*.5,.786):
        R.box(m,(left+x,.226,h*.0+t['h']+1.639),(.064,.105,3.225),'Metal','33383a')
        R.beam(m,(left+x,.26,h+.126),(left+x,1.461,t['h']+.153),.063,'Metal','555555')
    for z in (-.821,.133,.754):
        R.box(m,(left,.097,h+z*dim*.442),(width+.18,.086,.089),'Metal','4e4d4a')
    logo(m,R,(left,.0,h),dim,.274,'VName','fff0bc','Bronze','d5aa70')
    w.freeze(m)
def entrance(w,t,R,L):
    from vstory import liftpoints
    loc=liftpoints()[0]
    B=here(R,(L*.5,-.118,loc[2]-R.o[2]))
    m=w.mesh('Vanso_LobbyDoor','Skyline',origin=B.o)
    for side in (-1,1):
        s=side
        B.box(m,(s*(L*.25+1.016),-.101,1.824),(L*.5-2.046,.254,3.65),'VShade','e2d2c9',bevel=.011)
        B.box(m,(s*2.039,-.251,1.763),(.184,.327,3.502),'VBrass','cea470',bevel=.025)
        B.box(m,(s*2.147,-.245,1.718),(.037,.043,3.369),'VLace','ffdeaa')
        B.box(m,(s*.951,-.125,1.449),(1.883,.19,2.915),'VInox','414a4d',bevel=.019)
        B.box(m,(s*.953,-.223,1.822),(1.729,.011,1.941),'VPane','829294')
        B.box(m,(s*.949,-.261,.068),(1.867,.096,.143),'VBrass','cba66f')
        B.box(m,(s*.951,-.24,1.331),(1.874,.064,.093),'VBrass','bca477')
        for a in (.212,1.73):
            B.tube(m,(s*a,-.341,.782),(s*a,-.341,1.779),.021,'VBrass','e4bd87',18)
            for z in (.823,1.758):B.tube(m,(s*a,-.339,z),(s*a,-.207,z),.018,'Metal','a9977c',12)
        for j in range(8):
            B.box(m,(s*(3.69+j*.124),-.263,1.781),(.073,.152,3.601),'VOak','967958',bevel=.004)
    B.box(m,(0.,-.241,3.146),(3.978,.316,.589),'VShade','968d78')
    B.box(m,(0.,-1.405,3.391),(L-.148,2.91,.099),'VInox','737476',bevel=.021)
    for i in range(37):
        y=-.43-.064*i
        B.box(m,(0,y,3.322),(L-.264,.042,.093),'VOak','ecbd92')
    B.box(m,(0.,-2.841,3.435),(L-.074,.241,.374),'VBrass','b48e5d',bevel=.038)
    B.box(m,(0.,-2.97,3.412),(L-.092,.024,.052),'VLace','ffe1ab')
    for x in (-4.17,-2.88,0.,2.88,4.17):
        B.tube(m,(x,-1.731,3.245),(x,-1.731,3.341),.143,'Metal','63513a',24)
        B.tube(m,(x,-1.731,3.239),(x,-1.731,3.257),.097,'VLace','ffdda4',24)
    logo(m,B,(0.,-.461,3.062),.435,.081,'VName','fff1c3')
    pennant(m,B,(2.934,-.248,2.224),.886,.035)
    label(m,B,(2.934,-.268,1.431),'Vanso',.409,stretch=1.144,lit=True)
    label(m,B,(-2.923,-.267,2.347),'28 F',.435,stretch=1.003,lit=True)
    label(m,B,(-2.923,-.265,1.829),'全 球 总 部',.203,stretch=1.128)
    label(m,B,(-2.923,-.266,1.422),'访 客 中 心',.191,stretch=1.067,lit=True)
    label(m,B,(-2.923,-.266,1.057),'研发与展示',.161,stretch=1.021)
    for s in (-1,1):
        B.box(m,(s*1.937,-.469,1.325),(.133,.105,.331),'VInox','3e3938',bevel=.023)
        B.box(m,(s*1.937,-.53,1.334),(.083,.023,.202),'Filament','66d6e1',bevel=.006)
        w.light(B.pt(s*2.627,-1.666,3.171),'ffe0bd',475,4.13,B.pt(s*2.648,-.22,1.216),63,31,.224,True,'Hall')
    w.light(B.pt(.0,-1.692,3.176),'ffedc7',472,4.029,B.pt(0.,-.31,.873),65,35,.316,False,'Hall','rect',[2.23,.21])
    w.cams.extend([dict(id='VEntry',loc=B.pt(1.12,-9.042,1.689),aim=B.pt(.41,0.,1.739),hfov=65.),
         dict(id='VHigh',loc=B.pt(-12.614,-31.88,2.011),aim=B.pt(-.617,.1,57.334),hfov=99.6),
         dict(id='VCanopy',loc=B.pt(3.67,-3.142,1.82),aim=B.pt(1.971,-.381,1.831),hfov=72.)])
    w.freeze(m)


def wrap(m,i):
    # Conform lettering to the two doors of the electric location van.
    if i!=4:return
    cloud=np.frombuffer(bytes(m.verts),dtype='<f4').reshape(-1,9)[:,:3]
    f=np.vstack([np.array(a).reshape(-1,3) for a in m.faces.values()])
    t=cloud[f]
    t=t[(t[:,:,2].min(1)<1.024)&(t[:,:,2].max(1)>.467)&(t[:,:,0].min(1)<.84)&(t[:,:,0].max(1)>-.774)]
    a=t[:,0];b=t[:,1]-a;c=t[:,2]-a
    det=b[:,0]*c[:,2]-b[:,2]*c[:,0];mask=abs(det)>1e-9
    a,b,c,det=[d[mask]for d in (a,b,c,det)]
    def side(s,x,z):
        dx=x-a[:,0];dz=z-a[:,2]
        u=(dx*c[:,2]-dz*c[:,0])/det;v=(dz*b[:,0]-dx*b[:,2])/det
        ok=(u>-.0001)&(v>-.0001)&(u+v<1.0001)
        return (.007+np.max(s*(a[ok,1]+u[ok]*b[ok,1]+v[ok]*c[ok,1])))*s
    glyphs(m.world)
    for s in (-1.,1.):
        for j,k in enumerate('Vanso'):
            x=(j-2)*.179
            uv=atlas.uv(2,k)
            a0=uv[0];a1=uv[2]
            def point(r,q):
                u=(x+(r-.5)*.314)*s
                z=.785+(.5-q)*.314
                return (u,side(s,u,z),z)
            for a2 in range(3):
                for a3 in range(3):
                    st=[((a2+u)/3.,(a3+v)/3.) for u,v in [(0,1),(1,1),(1,0),(0,0)]]
                    m.quad(*(point(i,j) for i,j in st),'Directory','fff5e7',front=(0,s,0),uv=[(a0[0]*(1-i)+a1[0]*i,a0[1]*j+a1[1]*(1-j)) for i,j in st])
        for k in range(18):
            x0=(-.574+k*.062)*s;x1=x0+.0621*s
            z=.594;z1=.578
            m.quad((x0,side(s,x0,z1),z1),(x1,side(s,x1,z1),z1),(x1,side(s,x1,z),z),(x0,side(s,x0,z),z),
                  'Enamel','75efdc' if k>4 else 'df6c3e',front=(0.,s,0.))
def street(w):
    glyphs(w)
    # Slim two-sided street pennants clamped to the existing quay lampposts at exhibition height.
    for j in range(2):
        m=w.mesh('Vanso_Wayfinding_%d'%j,'StreetItems',auto=False,cull=112.,gi=False)
        for z in (3.691,5.673):
            m.tube((0.,-.093,z),(0.,.919,z),.024,'Metal','858174',12)
            m.tube((0.,0.,z-.048),(0.,0.,z+.048),.135,'Metal','736a56',16)
        m.box((0.,.518,4.682),(.032,.744,1.918),'Panel','17464a' if j==0 else '923b26')
        for r in (-90.,90.):
            R=Frame((.018 if r>0 else -.018,.518,4.682),r)
            label(m,R,(0.,-.005,.729),'Vanso',.199,'fff4d8',.604,True)
            R.box(m,(0.,-.004,.558),(.557,.011,.008),'VBrass','ffbc7b')
            pennant(m,R,(0.,-.006,.114),.443,.011)
            label(m,R,(0.,-.007,-.388),'V 01' if not j else 'VISION',.163,'ffdda6',.538,True)
            label(m,R,(0.,-.005,-.747),'ROBOTICS' if not j else 'XR',.111,'b5eeea',.528 if not j else .215,True)
        for i,inst in enumerate(w.groups['QuayLight']['instances']):
            x,y,z,yaw=inst[:4]
            if not (-102.<x<174.) or i%2!=j or (z<10. and (y<-19. or i%3!=0)):continue
            w.place(m,(x,y,z),yaw)
        if not w.groups[m.name]['instances']:w.place(m,w.groups['QuayLight']['instances'][13+j][:3])
        w.freeze(m)
    # A directory insert on the side panel of the public 4F / 11F lifts.
    for j,p in enumerate([(100.25,18.62,12.5),(100.408,43.126,40.56)]):
        m=w.mesh('Vanso_Guide_%d'%j,'StreetItems',origin=p,cull=54.)
        R=here(Frame(p,0. if j==0 else 180.),(-3.058,-.094,1.552))
        R.box(m,(0.,0.,0.),(.794,.135,1.681),'VShade','a99679',bevel=.016)
        R.box(m,(0.,-.071,0.),(.723,.027,1.592),'Enamel','144347',bevel=.014)
        pennant(m,R,(0.,-.093,.491),.281,.009)
        label(m,R,(0.,-.096,.143),'Vanso',.192,'fff4c5',.574,True)
        label(m,R,(.0,-.096,-.162),'HQ',.136,'ffd79e',.264)
        label(m,R,(.0,-.096,-.378),'十一楼转乘' if not j else '往 沧 白 路',.099,'ffefcb',.611)
        label(m,R,(.0,-.096,-.606),'28 F',.144,'89ffed',.343,True)
        w.freeze(m)

