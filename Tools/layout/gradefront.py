"""Grade-aware foundations shared by the riverside and upper background.
Estimates from N08, D10, GBD28 and HU01. A skirt is needed at a downslope
edge, not an extra full layer at the uphill building entrance."""
from scgeom import *
from craft import Frame
from curtainwall import inside
from district import topo
from bankscreen import groundreader
from functools import lru_cache
import random
terrain=groundreader()
@lru_cache(maxsize=1)
def tunnel_top():
    from routes import INBOUND,OUTBOUND
    from scipy.spatial import cKDTree
    A=np.vstack([INBOUND,OUTBOUND])
    return cKDTree(A[:,:2]),A
def uphill_floor(x,y,elev):
    z=terrain(x,y) if -524.<x<728. and -922.<y<328. else elev(x,y)
    if x<-78. and x>-423. and y>=0 and y<176.:
        tree,A=tunnel_top()
        d,i=tree.query((x,y))
        if d<10.4:
            # Cut-and-cover: do not punch a column through either carriageway.
            z=max(z,A[i,2]+7.339)
    return z

def ribbon(w,m,g,z,key,elev,c='',close=False):
    """Read actual grade at each joint. Stone foot on the buried end, deeper
    arcade with plinth windows, lights and parapet on the exposed slope."""
    if key in ('809713509','809713486','809713485','809713507','809713490'):return
    rng=random.Random(int(key)*941+817)
    shop=key in ('412612156','809713447','809713487','412612144','809713541','809713488','748940003')
    warm=key in ('412612156','809713487','809713541','412612144')
    pal=rng.choice(['999489','857d73','91928c','999997','a7a093','9e9989'])
    base='85796e' if shop and warm else '6a706f' if shop else pal
    highlights='c5b99f' if warm or not c else tone(c,1.013)
    levels=4.242 if shop else 3.464
    points=list(g.exterior.coords)
    safe_floor=22.116 if key=='809713525' else -27.
    for ii,(a,b) in enumerate(zip(points,points[1:])):
        length=hypot(b[0]-a[0],b[1]-a[1])
        if length<.347:continue
        frame=Frame((*a,z),degrees(atan2(b[1]-a[1],b[0]-a[0])))
        n=max(1,round(length/(5.281 if shop else 4.697)))
        span=length/n
        # Subsample one metre in front of the edge as well. On an oblique
        # descent even an embedded corner can reveal a large angular return.
        def depth(x):
            p=frame.pt(x,-.544,0.)
            j=frame.pt(x,.044,0.)
            h=min(uphill_floor(*p[:2],elev),uphill_floor(*j[:2],elev))
            return min(z-safe_floor,max(0.,z-h+.523))
        delta=[depth(span*j) for j in range(n+1)]
        mids=[depth(span*(j+.5)) for j in range(n)]
        if max(delta+mids)<.989:continue
        # One deep sill with an independent drip edge caps all exposed bays.
        frame.box(m,(length*.5,-.32,-.109),(length+.085,.789,.348),'Facing',highlights,omit='B')
        frame.box(m,(length*.5,-.288,-.348),(length+.026,.683,.173),'Anodised','60584f',omit='B')
        if shop:
            frame.quad(m,-.023,length+.023,-.379,-.298,-.644,'Soffit',tone('ffd99c',1.,152))
        for j in range(n):
            x0=j*span;x1=x0+span;c0=(x0+x1)*.5
            deepest=max(delta[j],delta[j+1],mids[j])+.473
            if deepest<.767:continue
            deepest=min(deepest,z-safe_floor)
            if deepest<.472:continue
            # Pier height follows the lower side of the bay, never passes the
            # bore clamp. Damp masonry toe, cap stones, vertical form ties.
            masonry=rng.uniform(.912,1.07)
            frame.quad(m,x0,x1,-deepest,-.034,-.038,'Moss',tone(base,masonry))
            if span<.983:continue
            for k in range(1+int(j==n-1)):
                h=max(.412,delta[j+k]+.783)
                h=min(h,z-safe_floor)
                frame.box(m,(x0+span*k,-.285,-h*.5),(.49 if shop else .39,.557,h),'Facing',tone(base,1.163),omit='BD')
            if deepest<1.47:continue
            h0=-.368
            count=max(1,int((deepest-.265)/levels+.692))
            for i in range(count):
                U=h0-levels*i
                B=max(-deepest,U-levels)
                if U-B<.437:continue
                h=U-B
                # Service lighting sits just inside the beam and is unevenly
                # occupied. Deep retaining sections get louvred vents, not
                # a run of bright glass down to the river.
                openbay=h>2.302 and span>2.4 and mids[j]>-U+1.393 and (i<(4 if shop else 3))
                if openbay:
                    x=x0+.328;y=x1-.304
                    on=rng.random()<(.718 if shop else .331)
                    tile=rng.choice([3,5,6,11,14,16,21,24,27])
                    light=rng.choice(['ffdba4','c4d2cc','deba96','d6dfd4','e6ba96','ecc991'] if warm else ['e5d1b9','aebcc3','ccd0cf','e2b384'])
                    gain=rng.randint(94,213) if on else rng.randint(8,43)
                    stair=not shop and (j*43+int(key))%5==1
                    if stair:
                        frame.quad(m,x,y,B+.326,U-.438,-.081,'HeatPane','373a35')
                        frame.beam(m,(x,-.146,B+.348),(y,-.146,U-.539),.127,'Concrete','989487',.209)
                        frame.beam(m,(x,-.152,B+.996),(y,-.152,U+.079),.036,'Metal','afaaa4')
                    else:
                        inside(m,frame,x,y,B+.273,U-.359,-.109,tile,tone(light,1.,gain))
                    for f in (.246,.5,.754):
                        X=x+(y-x)*f
                        frame.box(m,(X,-.179,(B+U)*.5),(.074,.154,h-.396),'Anodised','909291',omit='BDT')
                    frame.quad(m,x,y,U-.892,U-.776,-.222,'Metal','a4a39b')
                    if on:
                        frame.quad(m,x+.18,y-.18,U-.456,U-.384,-.237,'ColdTube',tone(light,1.,rng.randint(49,136)))
                    if not shop and i<2 and span>3.:
                        frame.box(m,(c0,-.52,B+.169),(span+.09,1.193,.202),'Concrete','b3b0a0',omit='B')
                        for z1 in (.577,1.156):
                            frame.box(m,(c0,-1.08,B+z1),(span,.069,.066),'Anodised','a19683')
                        for x2 in np.linspace(x0+.023,x1-.04,5):
                            frame.box(m,(x2,-1.08,B+.687),(.062,.067,1.022),'Anodised','908579',omit='TD')
                    if shop and span>2.42:
                        frame.box(m,(c0,-.707,U-.114),(span+.052,1.398,.222),'Anodised','98846f',omit='B')
                        frame.quad(m,x0,x1,U-.123,U-.083,-1.418,'Soffit',tone(light,1.,123))
                elif h>1.688 and (int(key)+j)%3 and span>1.95:
                    frame.quad(m,c0-.64,c0+.64,U-1.338,U-.711,-.068,'Metal','323737')
                    for elevation in np.arange(.726,1.32,.137):
                        frame.box(m,(c0,-.112,U-elevation),(1.372,.184,.079),'Anodised','827c75',omit='B')
                if h>=levels-.12:
                    frame.box(m,(c0,-.229,B+.123),(span+.085,.643,.323),'Facing',tone(highlights,.887),omit='LRB')
                    if shop or j%3==0:
                        frame.quad(m,x0+.223,x1-.212,B+.153,B+.213,-.57,'Soffit',tone('ffce85',1.,99 if shop else 45))
                if i>0 and not openbay and close:
                    frame.box(m,(c0,-.053,B+h*.63),(span,.115,.134),'Moss',tone(base,.713),omit='LRB')
            if close and deepest>3.467 and (j+ii)%3==2:
                frame.tube(m,(x1-.452,-.653,-deepest+.12),(x1-.452,-.653,-.197),.085,'Enamel','756c5c',8)
                for d0 in np.arange(.727,deepest-.082,2.339):
                    frame.box(m,(x1-.452,-.463,-d0),(.216,.553,.084),'Anodised','8d7665')
            if close and getattr(w,'path','')=='hyc' and deepest>1.821 and rng.random()<.583 and key not in ('809713525','748940003'):
                for k in range(rng.randrange(1,4)):
                    if not hasattr(w,'apron_plants'):w.apron_plants=[]
                    w.apron_plants.append(('Creeper_'+str(rng.choice([0,2])),frame.pt(rng.uniform(x0+.29,x1-.29),-.681,-.074),frame.angle,rng.uniform(.852,1.65)))


def house_modules(w):
    """Prepacked modifications to the same bay, keeping instance counts and
    triangle setup stable across a long row of occupied residential rooms."""
    for k in range(6):
        m=w.mesh('SunRoom_'+str(k),'Furnishing',auto=False,cull=584.,gi=False)
        f=Frame((0.,0.,0.))
        r=random.Random(52341+k)
        tin=['a69f95','8e948f','807c6c','b5b2a3','6c7a77','8b7e6f'][k]
        apron=['8d8778','77756d','a69279','7e8687','827062','888a7e'][k]
        depth=[1.07,.889,.895,1.129,1.136,.981][k]
        m.box((0.,-depth*.5,.143),(3.266,depth+.029,.27),'Facing',tone(tin,1.078),omit='B')
        sides=k in [2,4]
        solid=k not in (1,5)
        if solid:
            m.box((0.,-depth+.042,.636),(3.219,.18,.756),'Facing',apron,omit='B')
            m.box((0.,-depth-.012,1.022),(3.303,.245,.107),'Enamel',tin,omit='B')
            m.box((0.,-depth-.013,.314),(3.33,.175,.117),'Anodised','877d6e')
        for sign in [-1,1]:
            x=sign*1.589
            m.box((x,-.504*depth,.606),(.15,depth+.032,.781),'Facing',apron,omit='BD')
            m.box((x,-depth+.065,1.913),(.138,.148,2.154),'Facing',tin,omit='BTD')
            if sides:
                m.box((x,-.466*depth,1.94),(.112,depth*.932,1.937),'HeatPane','6d7f81',omit='TD')
        if k in (0,2,4):
            # Enclosed projecting window, extruded end returns and sliding track.
            for x in np.linspace(-1.057,1.057,5):
                m.box((x,-depth+.029,1.976),(.041,.071,1.92),'Anodised',tin,omit='BTD')
            for z in [2.381,2.801]:
                m.box((0.,-depth+.022,z),(3.19,.132,.064),'Anodised',tin,omit='B')
            for i in range(3):
                x=(i-1)*1.044
                inside(m,f,x-.509,x+.509,1.109,2.801,-depth+.106,r.randrange(16,32),
                    tone(r.choice(['f1d6bf','bbd1d1','a8b9c2','dfbb87']),1.,r.randint(87,166) if k==4 else r.randint(8,28)))
        else:
            for z in (.576,1.039,1.224):
                m.box((0.,-depth-.015,z),(3.228,.059,.063),'Metal','828283')
            for x in np.linspace(-1.509,1.509,13):
                m.box((x,-depth-.025,.773),(.038,.041,.962),'Metal','797872',omit='TD')
            # Rain hood with alternating inset folds, brackets and rolled edge.
            if k==1 or k==3:
                coat='536c6e' if k==1 else '88574b'
                for j in range(9):
                    x=(j-4.)*.359
                    m.beam((x,-.012,2.885),(x,-depth-.327,2.51),.368,'BacklitCloth',tone(coat,1.274 if j%2 else .953,28),.077)
                m.box((0.,-depth-.321,2.449),(3.19,.042,.134),'BacklitCloth',tone(coat,.987,34))
                for s in (-1,1):
                    m.beam((s*1.435,-.04,2.31),(s*1.435,-depth-.22,2.57),.051,'Anodised','7a8080')
            if k==1 or k==5:
                # A suspended clothes rail with fine hanging hooks, shirt
                # bodies and folded towels; solids are two-sided cloth.
                for s in [-1.,1.]:
                    m.tube((s*1.25,-.377,2.878),(s*1.25,-.846,2.364),.021,'Metal','887d73',7)
                m.tube((-1.31,-.846,2.364),(1.31,-.846,2.364),.022,'Anodised','b5aca0',8)
                for a in range(2 if k==5 else 3):
                    rx=-1.01+a*.734+(k-1)*.132
                    m.tube((rx,-.846,2.373),(rx,-.841,2.265),.009,'Metal','9c8b7e',6)
                    cloth=['b1a1a7','bcb8a2','595b71','567584','92574a'][(a+2*k)%5]
                    for s in [-1.,1.]:
                        m.beam((rx,-.84,2.277),(rx+s*.224,-.823,2.142),.017,'Anodised','b5afa7')
                    h=1.343+.107*sin(a*5.+k*.713)
                    for l in range(5):
                        a0=rx+(l-2.5)*.087;a1=a0+.087
                        d0=-.855-.03*cos(3.761*l);d1=-.855-.03*cos(3.761*(l+1))
                        m.quad((a0+.046,d0-.05,h),(a1+.046,d1-.05,h),(a1,d1,2.154),(a0,d0,2.154),'BacklitCloth',tone(cloth,.964+.082*cos(l*2),19),front=(0,-1,0))
            if k==5:
                for i in range(3):
                    x=r.uniform(-1.136,1.122)
                    m.tube((x,-.791,.233),(x,-.791,.672),.152,'Facing','976958',8,.232)
                    for j in range(7):
                        theta=j*.899
                        m.orb((x+.17*cos(theta),-.77+.17*sin(theta),.718+r.uniform(.03,.224)),.183,'Moss',r.choice(['4a653e','6a7843','454f27']),5,3)
        w.freeze(m)

def extend_house(w,t,m,F,L,seed,dx,count,accents,front):
    # HU01: visible, broken projecting bands of balconies and service shafts.
    if t['kind'] not in ('residential','old','round') or L<4.917 or dx<2.351:return
    west=t['x']<-.1
    r=random.Random(seed*7413)
    face=F.front();pitch=t['pitch']
    if not front and abs(face[0])<.17 and not west:return
    val=max(2,min(5,count//4+2));start=r.randint(0,min(2,count-1))
    aged=t['kind']=='old'
    seam=r.choice(['a9a193','bab4a9','918a7c','b2a590'])
    # Full height projecting bays alternate with bare plaster walls. Fixed
    # shaft rhythm, changing glazing and storage per household.
    for j in range(count):
        x=(j+.5)*dx
        occupied=(j-start)%val in ((0,1) if west and val>2 else (0,)) or (aged and j%4==0)
        if not occupied or accents[j]==0:continue
        scheme=r.choice([0,1,2,3,5])
        light_bias=r.uniform(.064,.308)
        for i in range(1,t['n']):
            if i==1 and (aged or t['y']<88.):continue
            pick=r.random()
            k=4 if pick<light_bias else scheme if pick<light_bias+.237 else r.choice([1,2,3,5,0])
            # Cantilevered glazing and open laundry bays were added at
            # different times. Leave occasional original windows visible.
            if r.random()<(.117 if aged or west else .054) and i!=t['n']-1:continue
            F.place(w,'SunRoom_'+str(k),(x,-.02,i*pitch),(.297*dx,1.019 if i%4 else .951,pitch/2.96))
            if i==t['n']-1:F.box(m,(x,-.621,(i+1)*pitch-.071),(dx*1.018,1.282,.211),'Facing',seam,omit='B')
        if (j==0 or j%val==start) and L>8.46:
            X=max(.043,x-dx*.497)
            F.box(m,(X,-.396,t['h']*.517),(.234,.873,t['h']*.975),'Facing',tone(seam,1.088),omit='BD')
            F.tube(m,(X+.099,-.868,.385),(X+.099,-.868,t['h']+.214),.061,'Enamel',r.choice(['9b8d74','8f7a62','ab9f8e','b2ad9b']),7)
            for j0 in range(2,t['n'],2):
                F.box(m,(X+.102,-.867,j0*pitch),(.188,.197,.108),'Metal','827c70',omit='B')
            if aged or r.random()<.5:
                F.tube(m,(X-.069,-.841,2.493),(X-.069,-.841,t['h']+.141),.039,'Metal','55514b',6)
    if count>4 and t['n']>=8:
        # Air conditioner recess and staggered staircase glazing at the short return.
        if not west and r.random()>.38:return
        column=next((k for k in range(1,count) if k%val!=start%val and accents[k] in (1,4)),None)
        if column is None:return
        X=dx*(column+.5)
        for i in range(2,t['n']):
            z=i*pitch
            F.box(m,(X,-.431,z+.17),(dx*.92,.942,.214),'Facing',seam,omit='B')
            if r.random()<.855:
                F.place(w,'WallUnit',(X-.248,-.472,z+.598),1.061)
            for n in range(4):
                u=z+.421+n*.202
                F.box(m,(X,-.916,u),(dx*.758,.131,.116),'Anodised',seam,omit='B')

