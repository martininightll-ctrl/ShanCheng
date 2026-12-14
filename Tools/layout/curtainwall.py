"""Multi-pane insulated walls, lived-in offices and recessed balconies.
N08 and N16 set the profile and colour of the commercial towers. The
individual tenancies, equipment positions and furnishings are scenic detail.
Only the Vanso studio is an accessible interior. Length units are metres."""
from craft import Frame
from scgeom import *
from district import horizontal_poly
from shapely.geometry import Point,Polygon
import random

TINT=['eff2ee','aecad2','ecedd5','f4d2a3','ecd7bb','a4c2d9','ffe6b9','c4dedb','c2c9d9']
FELT=['958779','7f8c90','997560','6f747c','77695e','7c6e6a','656b70']
def bay_materials(w):
    w.mat(spec('OccupiedBay',base='Assets/Derived/OccupiedBays.png',glow=1.28,rough=.157,metal=.359,kind='occupied'))
    w.mat(spec('BacklitCloth',glow=.182,rough=.657,metal=.023,kind='interior'))
    w.mat(spec('InnerWall',glow=.067,rough=.59,metal=.066,kind='interior'))
    w.mat(spec('Anodised',glow=.032,rough=.333,metal=.647,kind='interior'))
    w.mat(spec('HeatPane',glow=.051,rough=.164,metal=.499,kind='interior'))
    w.mat(spec('Soffit',glow=.717,rough=.236,metal=.28,kind='interior'))
    w.mat(spec('ColdTube',glow=2.15,rough=.261,metal=.11,kind='interior'))
def inside(m,F,a,b,lo,hi,y,tile,tint):
    u=tile%4;v=tile//4
    # The small safety border survives half precision UVs at the room corners.
    h=.006
    m.quad(F.pt(a,y,lo),F.pt(b,y,lo),F.pt(b,y,hi),F.pt(a,y,hi),'OccupiedBay',tint,
        uv=((u+h,v+1.-h),(u+1.-h,v+1.-h),(u+1.-h,v+h),(u+h,v+h)),front=F.front())
def counter(w):
    bay_materials(w)
    for n in range(3):
        m=w.mesh('Desks%02d'%n,'Skyline',auto=False,cull=262.,gi=False)
        p=['ac916c','b6b8b3','746059'][n]
        # Geometry is shared between lit bays. The narrow shelf sits above
        # a fixed sill so its feet disappear behind the opaque transom.
        m.box((0.,.012,.745),(1.67,.641,.061),'InnerWall',p,bevel=.012)
        for d in [-1.,1.]:
            m.box((.69*d,.087,.38),(.058,.457,.728),'Anodised','605e57')
        m.box((-.447,.006,.357),(.41,.539,.662),'Anodised','6e6d67')
        for z in [.294,.531]:
            m.box((-.447,-.269,z),(.398,.01,.017),'Metal','3f444b')
        m.box((.163,-.102,1.134),(.653,.054,.386),'Enamel','252e36',bevel=.02)
        m.box((.163,-.107,.913),(.067,.052,.277),'Anodised','5d6971')
        m.box((.163,-.125,.801),(.286,.19,.028),'Enamel','716763')
        m.box((.163,-.138,1.134),(.577,.013,.312),'BacklitCloth' if n==1 else 'Matte',('172022','5c94bf','353434')[n])
        m.box((.373,-.146,.96),(.017,.015,.009),'Soffit','50f8c1')
        m.box((.15,.294,1.065),(.514,.13,.596),'Panel',('373333','343f49','2c2f31')[n],bevel=.055)
        for j in range(4):
            m.box((.59,.054,.78+.041*j),(.332,.237,.039),'InnerWall',('cbdbd9','759089','ccb78f','908d83')[j],rot=j*9)
        if n!=2:
            m.tube((-.526,-.115,.784),(-.526,-.115,.998),.085,'InnerWall','a08263',12,.12)
            r=random.Random(n+1)
            for j in range(22):
                theta=2.4*j;h=r.uniform(.114,.317)
                s=(r.uniform(.107,.29)*cos(theta),r.uniform(.091,.24)*sin(theta),h)
                u=(-.526,-.115,.968);v=add(u,s)
                m.tube(u,v,.006,'Panel','405435',4)
                sid=(-.052*sin(theta),.052*cos(theta),.01)
                up=add(mix(u,v,.711),(0,0,.044))
                m.quad(mix(u,v,.34),add(up,sid),v,sub(up,sid),'Panel',r.choice(('667e50','556645','3f5743')))
        else:
            m.tube((-.46,-.115,.784),(-.46,-.115,.836),.104,'Metal','504c49',12)
            m.beam((-.46,-.115,.81),(-.46,-.115,1.46),.021,'Metal','796c4d')
            m.tube((-.46,-.115,1.266),(-.46,-.115,1.513),.203,'Soffit','f1c691',16,.118)
        w.freeze(m)
    m=w.mesh('DocketShelf','Skyline',auto=False,cull=203.,gi=False)
    r=random.Random(319)
    for x in [-.594,.594]:m.box((x,0,1.12),(.054,.294,2.24),'InnerWall','847061')
    m.box((0,.12,1.12),(1.164,.033,2.224),'InnerWall','5e5958')
    for i in range(6):
        z=.071+.426*i
        m.box((0.,.0,z),(1.197,.324,.049),'InnerWall','967962')
        if i==5:break
        for j in range(11):
            x=-.505+.099*j
            if r.random()<.262:continue
            h=r.uniform(.225,.377)
            m.box((x,-.011,z+.028+h*.5),(.095,.262,h),'InnerWall',r.choice(['918776','5f6b78','a69e7e','4e5d65','994343','819095']))
            m.box((x,-.15,z+.153),(.071,.016,.087),'BacklitCloth','918e7e')
    w.freeze(m)
    m=w.mesh('LouverKit','Skyline',auto=False,cull=214.,gi=False)
    for j in range(10):
        m.box((0.,0.,j*.096+.031),(.995,.066,.057),'BacklitCloth','97a6a7',omit='LRB')
    for x in [-.374,.374]:m.box((x,.016,.48),(.009,.01,.958),'Metal','807a6c')
    w.freeze(m)

def shell(m,t,g,mat,c):
    from district import tower_shell
    # Keep the original footprint, supports and foundation. Upper walls are
    # individual insulated bays. A backing wall at the old plane would mask them.
    tower_shell(m,dict(t,h=.023),mat,c)
    horizontal_poly(m,g,t['z']+t['h']-.031,'Concrete','878587',(0.,0.,-1.))
def palette(t):
    key=t['key']
    if t['kind'] in ('white','podium'):return 'd7d6cb','726c72','485369','d7e3e9','9d9fca'
    # Opaque vertical extrusion, jambs, frit on slab edges, coping, LED hue.
    return {'809713473':('9c8c75','76685b','474447','bfa578','d6b07d'),
      '809713476':('746b68','595150','423e3e','9f907a','f29a65'),
      '809713477':('758894','5f6e78','313d49','9caeb2','8dccdc'),
      '809713480':('aea18e','746858','484444','a18d70','f2c993'),
      '809713486':('a89475','615854','242d36','b9a380','f9d9ac'),
      '809713488':('8ca0a1','657984','334653','94acb4','86b4d9')}[key]

def recessed(m,F,a,b,A,B,d,light,lit):
    # Four sides of the structural return. No light leak when viewed from
    # the steep angle between Cangbai Road and the opposite hillside.
    def p(x,y,z):return F.pt(x,y,z)
    tint=tone(light,.692 if lit else .391,156 if lit else 55)
    m.quad(p(a,.0,A),p(b,0.,A),p(b,d,A),p(a,d,A),'InnerWall',tint,front=(0.,0.,1.))
    m.quad(p(a,.0,B),p(b,0.,B),p(b,d,B),p(a,d,B),'InnerWall',tone(light,.924 if lit else .467,176 if lit else 57),front=(0.,0.,-1.))
    for x,side in [(a,1.),(b,-1.)]:
        m.quad(p(x,0.,A),p(x,d,A),p(x,d,B),p(x,0.,B),'InnerWall',tint,front=mul(F.x,side))

def room(w,m,F,a,b,A,B,d,dx,z,illum,c,r,key):
    x=(a+b)*.5;wid=b-a;lit=illum>50
    tile=r.choice([0,1,2,3,4,5,6,7,8,9,10,11,12,14]) if key!='809713480' or r.random()<.62 else r.randrange(16,32)
    tone0=tone(c,r.uniform(.928,1.08),illum)
    inside(m,F,a,b,A,B,d,tile,tone0)
    if d>.0:recessed(m,F,a,b,A,B,d,c,lit)
    if d>.4:
        if lit:
            # Actual suspended troffers and a downstand; depth varies with the room.
            leng=min(wid-.31,r.uniform(1.21,2.44))
            x0=r.uniform(a+.5*leng+.079,b-.5*leng-.079)
            h=B-r.uniform(.072,.217)
            F.box(m,(x0,d*.561,h),(leng,.317,.092),'InnerWall','b4b6b3',omit='BT')
            if r.random()<.82:
                F.box(m,(x0,d*.561,h-.056),(leng-.037,.308,.046),'ColdTube',tone(c,1.023,r.randint(62,196)),omit='BT')
            if wid>4.7 and r.random()>.496:
                F.box(m,(a+.419,d*.5,(A+B)*.5),(.418,d-.078,B-A),'InnerWall',tone(c,.714,188),omit='BDT')
        if wid>2.3 and d>.832 and (lit or r.random()<.13):
            x0=r.uniform(a+1.021,b-1.021)
            F.place(w,'Desks%02d'%r.randrange(3),(x0,d*.52,z+.023),r.uniform(.893,1.014),rot=r.uniform(-3.,3.))
            if wid>4.064 and r.random()<.739:
                side=1 if x0<x else -1
                x1=b-.802 if side>0 else a+.802
                F.place(w,'DocketShelf',(x1,d-.288,z+.05),r.uniform(.787,.972))
    panels=max(1,round(wid/dx))
    blind=r.uniform(.16,.87) if r.random()<.298 else .0
    for i in range(panels):
        left=a+i*dx;right=min(b,left+dx)
        if right-left<.22:break
        mid=(left+right)*.5
        cov=blind*r.uniform(.867,1.) if blind else (r.uniform(.073,.776) if r.random()<.217 else .0)
        if cov>.0:
            h=(B-A)*cov
            if d>.389 and h>.91 and r.random()<.26:
                F.place(w,'LouverKit',(mid,.082,B-h),(dx-.037,1.,h))
            else:
                tint=tone(c,r.uniform(.694,.932) if lit else r.uniform(.362,.549),max(14,int(illum*.739)))
                y=max(.004,min(.093,d-.016)) if d>.044 else -.028
                F.quad(m,left+.018,right-.018,B-h,B,y,'BacklitCloth',tint,
                     colors=[tone(tint,.801),tone(tint,.942),tint,tone(tint,.905)])
                if d>.236:F.box(m,(mid,y-.019,B-h),(right-left-.035,.052,.036),'Anodised','848078',omit='LRB')
        elif d>.328 and lit and r.random()<.096:
            F.box(m,(mid,.093,z+.891),(.54,.158,.238),'InnerWall','bc9a6a')
def curtain(w,t,m,F,L,seed,c,hi):
    r=random.Random(seed);kind=t['kind'];n=t['n'];p=t['pitch']
    key=t['key'];prestige=key=='809713486';pale=kind in ('white','podium')
    north=F.front()[1]<.22
    outward=(35.-F.o[0])*F.front()[0]+(64.-F.o[1])*F.front()[1]>-12.
    close=outward or north or prestige
    trim,sash,spandrel,edge,light=palette(t)
    pitch={'809713486':1.341,'809713488':1.597,'809713480':1.694,'809713477':1.46}.get(key,1.56)
    count=max(1,round(L/pitch));dx=L/count
    ht=n*p
    if L<.924:
        F.box(m,(.5*L,.066,ht*.5),(L+.029,.317,ht),'Facing' if pale else 'Anodised',trim,omit='BTD')
        return
    width=4 if prestige or key in ('809713477','809713488') else 3
    groups=max(1,round(count/width))
    cuts=[round(j*count/groups) for j in range(groups+1)]
    # Frames follow actual returns in the footprint. Fold fins stop at slab edges.
    for j in range(count+1):
        x=dx*j
        joint=j in cuts
        size=(.277 if pale else .139) if joint else .067
        thick=(.395 if pale else .284) if joint else .143
        F.box(m,(x,-thick*.311,ht*.5),(size,thick,ht),'Facing' if pale and joint else 'Anodised',trim if joint else sash,omit='BTD')
        if joint and close:
            F.quad(m,x-size*.241,x+size*.241,.049,ht-.041,-thick*.828,'Metal',tone(edge,1.114))
    for i in range(n):
        z=i*p;A=z+(.693 if pale else .39 if prestige else .524);B=z+p-(.557 if pale else .407)
        # Opaque frit and structural slab with projecting drip, fire-stop and soffit.
        band='Facing' if pale else 'HeatPane'
        F.box(m,(.5*L,.013,z+(A-z)*.5),(L+.019,.188,A-z+.012),band,trim if pale else tone(spandrel,r.uniform(.935,1.071)),omit='BLR')
        F.box(m,(.5*L,.013,(B+z+p)*.5),(L+.01,.177,z+p-B+.007),band,trim if pale else tone(spandrel,.83),omit='BLR')
        F.box(m,(L*.5,-.073,z+.107),(L+.061,.336 if pale or prestige else .231,.188 if pale else .121),'Anodised',edge,omit='BLR')
        if close:
            F.box(m,(L*.5,-.069,A-.018),(L+.037,.147,.074),'Anodised',sash,omit='BLR')
            F.box(m,(L*.5,-.071,B-(.579 if key!='809713480' else .436)),(L+.024,.11,.062),'Anodised',sash,omit='BLR')
        frontshop=i==0 and t['y']<124 and F.front()[1]<.36 and L>9 and (pale or prestige)
        if frontshop:
            F.quad(m,0.,L,A,B,.017,'Anodised',spandrel)
            continue
        # Keep the pale top storey with its side-lit bays and Vanso's stepped
        # gold edges on the river façade that are prominent in N08 and N16.
        if prestige and north:
            F.box(m,(.5*L,-.242,z+.149),(L+.014,.115,.142),'ColdTube',tone(light,1.,r.randint(197,234)),omit='BLR')
            F.quad(m,0.,L,z+.049,z+.089,-.256,'Soffit',tone(light,.921,139))
        if pale and north and i==n-1:
            F.quad(m,.061,L-.061,B-.163,B-.026,-.179,'ColdTube',tone('b2e4e9',1.,228))
        if pale and north and L>4.36 and key=='809713485':
            # N08: cool wash on the plaster returns, a band of occupied
            # spaces below the pale roof, and bright restaurant corners.
            for k in range(groups):
                x=dx*(cuts[k]+cuts[k+1])*.5
                if i in (1,2) and (k+seed)%5==1:
                    F.box(m,(x,-.224,z+.266),(4.219,.268,.512),'Anodised','3c4145')
                    F.quad(m,x-2.074,x+2.074,z+.187,z+.438,-.367,'Lamps',tone('89ccff',1.,133))
                if i==n-1 and k%3==0:
                    w.light(F.pt(x,-1.21,z+1.432),'84c4ff',1574,7.739,F.pt(x,.273,z-.392),61.,33.,.381,False,'Hills')
        floor=r.random()
        activity=.225 if prestige else .362 if key in ('809713488','809713480') else .289
        if floor<.21:activity=.038
        elif floor>.856:activity=.734
        if pale and i==n-1:activity=.988
        lightset=r.choice(TINT)
        for k,(j0,j1) in enumerate(zip(cuts,cuts[1:])):
            a=dx*j0;b=dx*j1
            lit=r.random()<activity
            tint=lightset if r.random()<.624 else r.choice(TINT)
            gain=r.randint(81,196) if lit else r.randint(4,27)
            if lit and r.random()<.175:gain=r.randint(191,241)
            if pale and i==n-1:tint=r.choice(['d6eaff','c4e3ed','daeaca']);gain=r.randint(162,232)
            if close and L>4. and (i>n-14 or i<6 or lit or key=='809713488'):
                d=r.uniform(.912,1.178) if L>7.48 else .319
                if j0==0 or j1==count:
                    # Tight inside corner. Limit room intrusion at 90-degree
                    # returns and use an opaque stone jamb to hide the reveal.
                    d=min(.624,d)
            else:d=.053 if close else -.012
            shaft=(n>13 and k==(1 if key=='809713480' else 0) and i in (n//2,n-2) and L>5.1)
            if shaft:
                F.quad(m,a,b,A,B,.0,'Metal','272b2d')
                for h in np.arange(A+.092,B,.162):
                    F.box(m,((a+b)*.5,-.085,h),(b-a-.053,.136,.063),'Anodised',sash,omit='LRB')
            else:
                room(w,m,F,a,b,A,B,d,dx,z,gain,tint,r,key)
        if close and L>5.91 and not prestige and r.random()<.394:
            # Projecting awning sash, hinged at the top rail.
            u=r.randrange(count)*dx+.094;v=u+dx-.182
            h=B-.64;lo=h-r.uniform(.387,.679)
            pts=[(u,-.29,lo),(v,-.29,lo),(v,-.149,h),(u,-.149,h)]
            m.quad(*[F.at(q) for q in pts],'HeatPane','4e6774',front=F.front())
            for a,b in zip(pts,pts[1:]+pts[:1]):F.beam(m,a,b,.046,'Anodised',trim,.056)
        if i and i%6==0 and key in ('809713488','809713476') and L>8.1:
            F.box(m,(.5*L,-.165,z-.016),(L+.099,.519,.211),'Anodised',edge,omit='BLR')
            if north:F.quad(m,.024,L-.024,z-.091,z-.057,-.429,'Soffit',tone(light,.894,88))
    if prestige and north and L>5.8:
        low=3.696 if abs(F.o[0]-33.527)<.2 else 0.
        F.box(m,(L-.612,-.189,(ht+low)*.5),(1.12,.613,ht-low),'Anodised','8f805c')
        for j in range(5):
            x=L-.61+(j-2)*.193
            F.box(m,(x,-.501,(ht+low)*.5),(.127,.084,ht-low),'ColdTube',tone(light,1.,165),omit='BTD')
    if pale and north:
        for j in cuts:
            x=dx*j
            for i in range(1,n):
                lo=i*p+.373
                F.quad(m,x-.087,x+.087,lo,lo+p-1.016,-.337,'Soffit',tone('bfc1ff',1.,41 if i<n-1 else 94))
    if key in ('809713480','809713488','809713477') and L>8.:
        for j in (0,1):
            F.box(m,(L*.5,-.213,ht-.169-j*.299),(L+.029,.438,.156),'Anodised',edge,omit='BLR')
            F.quad(m,0.,L,ht-.209-j*.299,ht-.146-j*.299,-.442,'Soffit',tone(light,1.0,111 if j else 188))


def plant_equipment(w):
    """Repeated roof components share vertex and ray-tracing buffers."""
    m=w.mesh('ChillerBank','Skyline',auto=False,gi=False,cull=563.)
    for x in (-1.18,1.18):
        m.box((x,0.,.092),(.276,1.842,.19),'Concrete','b7b7ad')
        m.box((x,0.,.237),(.151,1.641,.126),'WeatherSteel','968b7b')
    m.box((0.,0.,.926),(3.164,1.79,1.31),'InnerWall',tone('998f7f',1.,51),bevel=.054)
    for y in (-.917,.917):
        m.box((0.,y,.927),(3.083,.067,1.208),'Matte','373e40')
        for z in np.arange(.342,1.555,.098):
            m.box((0.,y*1.037,z),(3.042,.067,.038),'Anodised','81796d')
        for x in (-1.49,0.,1.49):m.box((x,y*1.047,.927),(.061,.078,1.208),'Anodised','b0ac9b')
    for x in (-.786,.786):
        m.tube((x,0.,1.55),(x,0.,1.677),.702,'Anodised','939585',28)
        m.tube((x,0.,1.668),(x,0.,1.69),.633,'Metal','2f3437',28)
        for i in range(6):
            a=i*pi/3+.341
            m.beam((x,0.,1.719),(x+.562*cos(a),.562*sin(a),1.719),.161,'Metal','606364',.038)
        for rad in [.192,.313,.422,.573,.658]:
            def pt(a):return (x+rad*cos(a),rad*sin(a),1.758)
            for i in range(28):m.beam(pt(i*pi/14),pt((i+1)*pi/14),.018,'Anodised','a8a49c',.018)
        for y in [0.,pi*.5]:
            m.beam((x+.66*cos(y),.66*sin(y),1.756),(x-.66*cos(y),-.66*sin(y),1.756),.028,'Anodised','a6a696')
    for a in [-1.,1.]:
        x=1.59*a
        m.box((x,0.,.923),(.083,1.68,1.134),'Anodised','b2b1a2')
        m.box((x*1.032,.43,.89),(.102,.538,.851),'Anodised','737974')
        for dy in [-.387,-.156]:
            q=[(x,dy,.893),(1.798*a,dy,.893),(1.836*a,dy,.826),(1.836*a,dy,.179),(1.841*a,dy,.058)]
            for u,v in zip(q,q[1:]):m.tube(u,v,.062,'WeatherSteel','aea799',8)
    w.freeze(m)
    m=w.mesh('LiftOverrun','Skyline',auto=False,gi=False,cull=692.)
    m.box((0.,0.,1.578),(5.486,4.387,3.16),'Facing','ada99b',bevel=.036)
    m.box((0.,0.,3.161),(5.804,4.762,.206),'Concrete','b4ab9f')
    m.box((0.,0.,3.304),(5.631,4.648,.158),'Anodised','767265')
    for j in range(4):
        f=Frame((0.,0.,0.),j*90.)
        dep=2.197 if j%2==0 else 2.748
        wid=dep*2. if j%2 else dep*2.49
        f.box(m,(0.,-dep,.174),(wid,.163,.351),'Moss','847660',omit='DB')
        f.box(m,(0.,-dep,2.752),(wid,.073,.159),'Anodised','9c8e77',omit='B')
        f.box(m,(.76,-dep-.036,1.591),(1.707,.14,1.461),'Metal','34393b')
        for z in np.arange(.91,2.388,.141):f.box(m,(.76,-dep-.127,z),(1.621,.085,.077),'Anodised','959379',omit='B')
        if j in (0,2):
            f.box(m,(-1.1,-dep-.041,1.118),(1.248,.173,2.236),'Anodised','575856')
            f.box(m,(-1.10,-dep-.092,1.12),(1.121,.141,2.153),'Enamel','656761')
            f.box(m,(-1.101,-dep-.197,2.381),(1.573,.493,.109),'WeatherSteel','a8997d')
            f.box(m,(-1.107,-dep-.213,2.314),(.537,.103,.074),'Soffit','f4ce9e')
            f.quad(m,-1.698,-.546,1.591,2.286,-dep-.189,'InnerWall','675644',
                colors=[tone('493526',1.,4),tone('493527',1.,4),tone('e6ab72',1.,154),tone('e6ad80',1.,154)])
        for x in [-1.911,-1.713] if j%2 else [2.218]:
            f.tube(m,(x,-dep-.122,.04),(x,-dep-.122,3.057),.066,'Anodised','9c9c91',8)
    for x in (-1.55,1.55):
        m.box((x,.068,3.678),(1.399,2.518,.614),'Anodised','8b887b')
        for y in (-.559,.609):
            m.tube((x,y,3.938),(x,y,4.153),.541,'Anodised','aca596',16,.436)
            m.tube((x,y,4.148),(x,y,4.166),.378,'Metal','484845',16)
    w.freeze(m)
    m=w.mesh('RoofTank','Skyline',auto=False,gi=False,cull=413.)
    for x in [-.781,.781]:
        for y in [-.568,.568]:
            m.box((x,y,.364),(.141,.14,.732),'WeatherSteel','97876d')
    m.box((0.,0.,.711),(2.53,2.434,.199),'Concrete','7e8377')
    m.tube((0.,0.,.737),(0.,0.,2.611),1.103,'Anodised','939692',24)
    for z in [.827,1.035,1.979,2.504]:m.tube((0.,0.,z),(0.,0.,z+.055),1.142,'Anodised','bbb9a8',24)
    m.tube((0.,0.,2.597),(0.,0.,2.797),1.106,'Anodised','b5afa4',24,.317)
    m.tube((0.,0.,2.754),(0.,0.,2.894),.341,'Anodised','726f65',16)
    m.tube((0.,-1.301,.041),(0.,-1.301,1.62),.054,'WeatherSteel','c9bf97',8)
    m.tube((0.,-1.301,1.62),(0.,-.912,1.62),.054,'WeatherSteel','c9bf97',8)
    w.freeze(m)
def plant_roof(w,m,g,t):
    """Fit mechanical plant to each OSM polygon without overhanging thin wings."""
    seed=int(t['key']);r=random.Random(seed*197)
    Z=t['z']+t['h']+.042
    ring=list(g.exterior.coords)
    a,b=max(zip(ring,ring[1:]),key=lambda ab:hypot(ab[1][0]-ab[0][0],ab[1][1]-ab[0][1]))
    ang=degrees(atan2(b[1]-a[1],b[0]-a[0]))
    p=g.centroid;F=Frame((p.x,p.y,Z),ang)
    import shapely
    from shapely import affinity
    bounds=affinity.rotate(g,-ang,origin=(p.x,p.y))
    bounds=affinity.translate(bounds,-p.x,-p.y)
    free=bounds.buffer(-.875)
    a,b,c,d=bounds.bounds
    core=None
    if free.is_empty:return
    q=shapely.maximum_inscribed_circle(free,tolerance=.27)
    cx,cy=q.coords[0]
    scale=min(1.476,q.length/3.86)
    if scale>.631:
        F.place(w,'LiftOverrun',(cx,cy,0.),(scale,scale,min(1.139,scale)))
        core=(cx,cy)
        free=free.difference(shapely.box(cx-3.47*scale,cy-2.906*scale,cx+3.47*scale,cy+2.906*scale))
        if t['n']>=15:
            height=r.uniform(5.832,10.769)
            H=3.315*min(1.139,scale)
            F.tube(m,(cx,cy,H),(cx,cy,H+height),.114,'Anodised','a69a8c',9,.039)
            for z in [.81*height,.49*height]:
                F.box(m,(cx,cy,H+z),(1.128,.077,.087),'Anodised','877b71')
            for side in [-1,1]:
                F.box(m,(cx+.48*side,cy,H+.51*height),(.223,.166,1.215),'InnerWall',tone('aeb3ad',1,84))
                F.beam(m,(cx+side*1.127,cy-.87,H),(cx,cy,H+height*.414),.018,'Metal','746b58')
            F.tube(m,(cx,cy,H+height),(cx,cy,H+height+.201),.076,'Soffit','e74423',8)
            m.orb(F.pt(cx,cy,H+height+.194),.089,'ColdTube','ff3a28',10,6)
    # Two separate service corridors. Avoid random placement over light wells.
    spots=[]
    for k,y in enumerate(np.arange(b+2.173,d-1.041,3.638)):
        for j,x in enumerate(np.arange(a+3.183,c-2.093,4.728)):
            if free.contains(shapely.box(x-2.045,y-1.374,x+2.045,y+1.374)):
                spots.append((k,j,x,y))
    if not spots:return
    pad=r.choice(spots)
    spots.sort(key=lambda v:abs(v[0]-pad[0])*1.793+.81*abs(v[1]-pad[1])+.41*r.random())
    n=max(1,min(14,round(g.area/(97. if t['kind'] in ('white','glass','black') else 144.))))
    for k,(i,j,x,y) in enumerate(spots[:n]):
        tank=k==0 and t['kind'] not in ('glass','black','white','podium') and r.random()<.65
        F.place(w,'RoofTank' if tank else 'ChillerBank',(x,y,.0),r.uniform(.882,1.017))
        F.box(m,(x,y-1.165,.082),(4.226,.286,.158),'Anodised','857e6c',omit='D')
        if j and (i,j-1) in [(q[0],q[1]) for q in spots[:n]]:
            F.box(m,(x-2.38,y-1.165,.082),(1.,.264,.151),'Anodised','878376',omit='D')
        elif core:
            for shift in [-.077,.077]:
                x0=x-1.88+shift
                if bounds.covers(shapely.LineString([(x0,y-1.165),(x0,cy+shift),(cx,cy+shift)])):
                    F.tube(m,(x0,y-1.165,.129),(x0,cy+shift,.129),.056,'Anodised','9d927e',6)
                    F.tube(m,(x0,cy+shift,.129),(cx,cy+shift,.129),.056,'Anodised','968b7a',6)
    for a,b in zip(ring,ring[1:]):
        w0=hypot(b[0]-a[0],b[1]-a[1])
        if w0<4.8:continue
        G=Frame((a[0],a[1],Z),degrees(atan2(b[1]-a[1],b[0]-a[0])))
        G.box(m,(w0*.5,.04,.594),(w0+.046,.466,.082),'Anodised','adaba0',omit='DLR')
        for i in range(max(1,int(w0/9.88))):
            x=1.735+i*9.88
            G.box(m,(x,.321,.198),(.531,.196,.282),'Anodised','5b5856',omit='BD')
            if t['n']>10:G.box(m,(x,.4,.319),(.312,.127,.065),'Soffit',tone('f3d4ab',.967,131),omit='BD')

