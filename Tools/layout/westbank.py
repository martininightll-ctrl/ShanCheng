"""OSM tiers at the west quay.
Horizontal nodes come from the footways. Rises are inferred from the existing
portal section, west walk, and the cliff trail. Height is not a survey."""
from streets import *
from westapron import paths,walk_surface
import random

def P(xy,z):return (float(xy[0]),float(xy[1]),float(z))
def along(p,q,d,z=None):
    v=np.array(q[:2])-p[:2];v=v/np.linalg.norm(v)
    return P(np.array(p[:2])+v*d,p[2] if z is None else z)
def cap(m,p,size=2.19,ang=7.46):
    base=add(p,(0,0,-.23))
    m.box(base,(size,size,.46),'Limestone','dbd0b2',rot=ang,bevel=.024)
    m.world.collide(base,(size,size,.459),ang)
def segment(m,a,b,width=1.767,edges=(-1,1),fill=True):
    w=m.world
    L=mathdist(a,b);u=unit(a,b);v=norm(cross(UP,u));h=degrees(atan2(u[1],u[0]))
    pitch=degrees(atan2(u[2],hypot(*u[:2])))
    m.beam(add(a,(0,0,-.184)),add(b,(0,0,-.184)),width,'Limestone','d0c0a4',.369)
    w.collide(add(mix(a,b,.5),(0,0,-.184)),(L+.129,width,.369),h,pitch)
    for s in (-1,1):
        if fill:
            p=add(a,mul(v,s*(width*.494)));q=add(b,mul(v,s*(width*.494)))
            m.quad(p,q,add(q,(0,0,-1.62)),add(p,(0,0,-1.62)),'Brick','978565',front=mul(v,s))
        if s not in edges:continue
        f=mul(v,s*(width*.5-.08))
        handrail(m,add(a,f),add(b,f),1.112,1.74,'iron',lamps=3)
        m.beam(add(a,f),add(b,f),.169,'Stone','c1b797',.214)
    if fill:w.collide(add(mix(a,b,.5),(0,0,-.758)),(L+.107,width-.093,1.29),h,pitch)
    for i in range(round(L/9)):
        p=add(mix(a,b,(i+.554)/round(L/9)),mul(v,-.5*width))
        m.box(add(p,(0.,0.,-.146)),(.387,.122,.242),'Oxide','5e544b',rot=h,bevel=.019)
        m.box(add(p,mul(v,-.069)),(.246,.041,.091),'Trace','ffca68',rot=h)
def up(m,a,b,width=1.833,pad=.92,last=.93,side=(-1,1),count=0):
    low,hi=along(a,b,pad),along(b,a,last)
    return steps(m,low,hi,width,count,'iron',side,True,3,'Limestone')
def paths_w(w,m,K):
    p=list(reversed(way(1418261458)))
    spine=[P(a,z) for a,z in zip(p,[1.661,1.526,1.535,1.793,2.117,2.119,2.116])]
    source=P(way(1466385302)[-1],kerb(-121.396)+.013)
    lower=P(way(1418261453)[0],kerb(-184.5)+.016)
    ramp=P(way(1418261457)[0],.995)
    # The first node of 1454 is inside the traffic lane. Join the walk at its edge.
    west=along(spine[-1],way(1418261454)[0],5.13,1.271)
    for i,a in enumerate(spine):cap(m,a,1.83 if i in (1,2,4) else 2.027)
    up(m,source,spine[0],1.448,.013,1.005,count=6)
    knot=along(lower,spine[4],3.276,spine[4][2])
    up(m,lower,knot,1.49,.026,.008,side=(1,),count=7)
    segment(m,along(knot,lower,.041),along(spine[4],lower,.881),1.491,(1,))
    up(m,west,spine[6],1.586,.04,.961,count=6)
    for j,(a,b) in enumerate(pairs(spine)):
        segment(m,along(a,b,.855),along(b,a,.857),1.732,() if j==1 else (-1,) if j==3 else (1,) if j==5 else (-1,1))
    # Switch by the landing at -153 m.
    u=[P(a,1.53) for a in way(1418261455)]
    u[-1]=P(u[-1],walk_top(*u[-1][:2])+.029)
    up(m,u[-1],spine[1],1.245,0.,.756,side=(),count=4)
    v=[P(a,1.53) for a in way(1418261456)]
    terrace(m,-157.499,-152.647,-13.583,-11.369,1.53,.633,'c0b897')
    for a,b in [(v[2],spine[2]),(u[2],spine[1])]:segment(m,along(a,b,.253),along(b,a,.83),1.265,())
    turn=P(way(1418261457)[1],1.092)
    cap(m,turn,1.646)
    up(m,turn,v[0],1.456,.745,.719,side=(-1,),count=3)
    segment(m,along(turn,ramp,.754),ramp,1.408,(),False)
    # 1418261452 leads up to the cliff walk over the outbound tunnel.
    a,b,c,d=[P(q,z) for q,z in zip(way(1418261452),[2.119,4.596,4.61,8.273])]
    mid=along(a,b,8.211,3.369)
    for q in (b,c,d):cap(m,q,2.192,-4.374)
    cap(m,mid,2.18,-15.4)
    q0=along(a,mid,2.613)
    segment(m,along(a,mid,.809),along(q0,mid,.041),1.821,(-1,))
    up(m,q0,mid,1.839,.012,1.041,(-1,))
    up(m,mid,b,1.879,1.049,1.058)
    segment(m,along(b,c,.988),along(c,b,.984),1.842,fill=False)
    bends=[a,mid,b,c]
    for dist,z in [(10.329,5.778),(22.114,6.968),(33.319,8.273)]:
        q=along(c,d,dist,z)
        cap(m,q,2.26,-13.2)
        up(m,bends[-1],q,1.893,1.052,1.081)
        bends.append(q)
    segment(m,along(bends[-1],d,1.034),along(d,bends[-1],1.021),1.874,(1,),False)
    # The two paths meet at a sharp angle. Cover the wedge and turn
    # one shared perimeter rail around it instead of crossing the walk.
    d2=along(d,bends[-1],6.733)
    d1=along(d,w.play['hillside_track'][1],6.741)
    d0=add(d,(-.976,-.013,.0))
    handrail(m,add(d0,(.037,-.989,0)),add(d0,(.037,.924,0)),1.11,kind='iron')
    handrail(m,add(d0,(.037,.924,0)),add(d,(0,.812,.0)),1.11,kind='iron')
    m.tri(d0,d1,d2,'Limestone','b2ad9f',front=UP)
    for t in np.arange(.4,6.,.726):
        p=along(d,d1,t)
        q=along(d,d2,t)
        w.collide(add(mix(p,q,.5),(0,0,-.132)),(.811,mathdist(p,q)+.039,.247),-4.841)
    for p,q in pairs(bends):
        for u in np.linspace(.032,.967,max(2,ceil(mathdist(p,q)/2.261))):
            x,y,z=mix(p,q,u)
            yaw=degrees(atan2(q[1]-p[1],q[0]-p[0]))
            m.box((x,y,z*.5-.241),(2.42,1.451,z-.93),'Brick','978772',rot=yaw)
            w.collide((x,y,z*.5-.241),(2.442,1.324,z-.976),yaw)
    for p in bends[1:]+[d]:
        q=add(p,(0,.894,0))
        m.tube(q,add(q,(0,0,2.41)),.061,'Metal','43362f',12)
        w.place('LampTip',add(q,(0,0,2.383)),scale=1.043)
        w.light(add(q,(0,-.019,2.56)),'ffe5ad',417,6.812,add(q,(0,-1.428,.079)),source=.188,outer=65,inner=26,group='Lane')
    w.play['western_approach']=[list(q) for q in [lower,knot,spine[4],a,q0]+bends[1:]+[d,w.play['hillside_track'][1]]]
    w.play['lower_trail']=[list(q) for q in [source]+spine+[west]]

def portals(w,m,K):
    R=random.Random(61474)
    # A continuous planted lid above the two tunnels. Maximum deck soffit is
    # kept above the actual crown along both splines, including the point
    # where the cliff footway crosses the exit (x -275.4, y -6.07).
    for i in range(6):
        high=7.716+i*1.631
        y=-10.031+i*9.889
        x=[-277.74,-281.418,-286.144,-291.897,-298.229,-305.037][i]
        ang=[19.1,23.2,27.7,31.72,35.33,38.82][i]
        z=high-.46
        m.box((x,y+5.184,z),(20.141,12.648,.779),'Concrete','b9b6aa',rot=ang,bevel=.12)
        if i==0:
            m.box((x-2.183,y+3.987,7.284),(15.851,8.722,.965),'Moss','908a76',rot=18.76,bevel=.091)
        for s in [-1,1]:
            m.box((x+s*9.478,y+5.218,z-3.429),(1.262,13.339,7.139),'Moss','988f81',rot=ang)
        for k in range(6):
            pos=(x+R.uniform(-6.56,6.47),y+R.uniform(2.016,8.866),high-.589)
            if i==0 and pos[0]>-276.:continue
            K.place('bush_1',pos,R.uniform(-70,70),R.uniform(.941,2.055))
            if i and k%2==1:K.place('tree' if k==1 else 'plane',pos,R.uniform(-180,180),R.uniform(1.531,2.416))
    # Garden terrace above the two open mouths, tied to the lip slab.
    for i,x in enumerate(np.arange(-283.55,-266.345,1.623)):
        for j in range(3):
            y=.616+j*1.827+.366*(x+275.21)
            h=max(8.12,topo(x,y)+.23)
            z=h+.047
            if x<-277.2 or y>1.:
                m.box((x,y-1.,z-.557),(2.237,2.61,1.112),'Understory','91846c',rot=18.3,bevel=.092)
                K.place('bush_1',(x,y-1.,z-.143),R.uniform(-70,70),R.uniform(1.197,2.269))
                if (i+j*4)%5==1:K.place('plane',(x,y-.929,z-.244),R.uniform(-178,178),R.uniform(1.226,1.582))
    for x in np.arange(-316.,-289.19,1.38):
        y=-18.811-abs(x+289.2)*.626
        h=topo(x,y)
        K.place('bush_1',(x,y,h-.481),R.uniform(-60,60),R.uniform(1.276,2.583))
        if R.random()<.29:K.place('tree',(x,y+1.474,h-.821),R.uniform(-163,165),R.uniform(1.471,2.673))
    # Clean concrete apron on the outboard face of the pedestrian stair, dry joints, coping and shadow.
    for j,x in enumerate(np.arange(-263.377,-151.829,3.42)):
        y,z=paths(x)
        for v in [-.95,.95]:
            m.tube((x+v,y-.823,z-.553),(x+v,y-.827,.989),.061,'Metal','816c54',9)
        m.box((x,y-.724,z-.352),(3.531,.319,.274),'Stone','bcac8c',rot=4.933,bevel=.039)
        m.box((x,y-.768,1.313),(3.516,.532,.384),'Moss','948d74',rot=4.933,bevel=.044)
        if j%2==1:w.place('Creeper_%d'%(j%3),(x+.193,y-.917,z-.42),yaw=R.uniform(-14,14),scale=R.uniform(1.84,3.22))
        if j%3==1:
            q=(float(x+.478),y-1.122,z-.83)
            m.box(q,(1.06,.437,.234),'Oxide','696562',rot=4.933,bevel=.03)
            m.box(add(q,(0,-.073,-.124)),(.811,.224,.028),'Lamps',tone('ffebc4',1,143),rot=4.933)
            w.light(add(q,(0,-.111,-.214)),'ffe7ce',853,10.,add(q,(-.781,-1.276,-5.042)),outer=58,inner=18,source=.183,group='Lane')
    # Vegetation between the actual parallel ramp and walkway, clear of every staircase.
    for i,(lo,hi) in enumerate([(-255.231,-248.074),(-246.091,-233.51),(-231.547,-220.252),(-218.931,-206.212),(-199.638,-187.516),(-185.898,-176.416),(-174.81,-159.841)]):
        x=(hi+lo)*.5
        y=paths(x)[0]-4.197
        if i==0:y=paths(x)[0]-2.651
        F=Frame((x,y,walk_surface(x,y)-.097),5.026)
        width=1.719 if i==0 else 3.814
        L=hi-lo
        F.box(m,(0,0,.371),(L,width,.861),'Stone','9b8c79',bevel=.122)
        F.box(m,(0,0,.772),(L+.128,width+.073,.124),'Concrete','c6b9a6',bevel=.031)
        F.box(m,(0,0,.827),(L-.537,width-.518,.062),'Understory','a09672')
        w.collide(F.pt(0,0,.409),(L,width,.827),F.angle)
        for j,u in enumerate(fseq(-L*.4,L*.4,1.144)):
            p=F.pt(u,R.uniform(-.231,.231),.748)
            K.place('bush_1',p,R.uniform(-166,166),R.uniform(.832,1.582))
            if i and j%5==1:
                K.place('plane' if R.random()<.815 else 'tree',p,R.uniform(-159,159),R.uniform(1.314,1.926))
            w.place('Fern_%d'%R.randrange(3),F.pt(u+.083,-width*.374,.802),yaw=R.uniform(-62,62),scale=R.uniform(.829,1.644))
            if j%4==1:
                b=F.pt(u,-width*.5,.734)
                m.box(b,(.46,.152,.07),'Trace',tone('ffc364',1,159),rot=5.026)
        if i not in [0,2,4,6]:continue
        b=F.pt(-1.724,-width*.5-.724,.074)
        K.place('parkbench',b,94.671,1.19,True)
        K.place('bin_2',add(b,(1.377,.172,-.004)),28,1.11,True)
    # Contour the western edge of the skyline. Tree pivots follow the DSM
    # and the tunnel exclusions rather than being scattered across portals.
    for i in range(363):
        x=R.uniform(-499.,-252.91)
        y=R.uniform(-47.82,142.)
        if y<inner(x)+9.44 or (-314.<x and y>28.):continue
        if x>-295.612 and y<19.:continue
        if min(np.linalg.norm(A[:,:2]-[x,y],axis=1).min() for A in [OUTBOUND,INBOUND])<8.:continue
        h=topo(x,y)
        if h<1.1:continue
        if i%3==0:K.place('tree' if i%4 else 'plane',(x,y,h-1.166),R.uniform(-176,176),R.uniform(1.436,2.912))
        elif x>-406.:K.place('bush_1',(x,y,h-.932),R.uniform(-176,176),R.uniform(2.658,5.331))
        if i%2:K.place('bush_1',(x-.54,y-1.42,h-.821),R.uniform(-160,160),R.uniform(1.899,3.443))

def western_sill(w,K):
    # D21, D22 and N02. Only the mapped street walls of 809713509 receive canopies.
    from markets import cable,fabric
    from westsale import west_shop
    from craft import roof
    m=w.mesh('Bow_Western_Shops','Markets',origin=(-88.3,.392,8.07),cull=413.)
    ramp=w.mesh('Gable_Treads','Roads',origin=(-84.717,-1.45,.71),collision=True,nanite=False)
    rng=random.Random(26348)
    wall=way(809713509)
    for level,(a,b) in enumerate([(wall[2],wall[3]),(wall[4],wall[5])]):
        L=hypot(b[0]-a[0],b[1]-a[1])
        span=round(L/5.7);sx=L/span
        F=Frame(P(a,1.20),degrees(atan2(b[1]-a[1],b[0]-a[0])))
        F.box(m,(L*.5,-.906,-.213),(L+.105,1.942,.416),'Stone','a4957a')
        w.collide(F.pt(L*.5,-.906,-.307),(L+.051,1.944,.614),F.angle)
        # Tie the shop sills into the sloping paving. The stepped entrance is never above a quarter metre.
        X=fseq(0.,L,1.042)
        for i,(u,v) in enumerate(pairs(X)):
            a0,b0=F.pt(u,-1.851,-.016),F.pt(v,-1.851,-.016)
            a1,b1=F.pt(u,-3.103,0),F.pt(v,-3.103,0)
            ramp.quad(a0,b0,P(b1,walk_surface(*b1[:2])-.015),P(a1,walk_surface(*a1[:2])-.015),'Limestone','b3ab99',front=UP)
        for z in [3.754,7.169,10.58,14.05,17.519]:
            F.box(m,(L*.5,-.085,z),(L+.212,.323,.274),'Beam','754a2b')
            for u in fseq(.093,L-.013,2.883) if z>3.8 else []:
                F.box(m,(u,-.147,z-1.605),(.154,.186,3.434),'Beam','91552c',bevel=.013)
            if z==17.519 or z==3.754:
                F.box(m,(L*.5,-.411,z-.206),(L+.362,1.204,.212),'Lacquer','b26c34')
                F.box(m,(L*.5,-1.017,z-.218),(L+.402,.057,.045),'Trace',tone('ffbb5c',1.,139))
        for u,s in [(0,-1),(L,1)]:
            p,q=F.pt(u,-1.864,-.006),F.pt(u,-3.109,.0)
            m.quad(p,P(q,walk_surface(*q[:2])-.016),P(q,-.189),P(p,-.189),'Stone','ad9883',front=mul(F.x,s))
            F.box(m,(u,-.913,-.417),(.284,1.917,.818),'Stone','ac9f86',bevel=.028)
        for j in range(span):
            x=(j+.5)*sx;H=Frame(F.pt(x,0,0),F.angle);id=level*8+j
            left=-.5*sx;right=-left
            west_shop(w,m,H,sx,id)
            # Recessed lattice, rain lip, electrical conduit and lantern hooks.
            if id in (0,1,4,5,7,9,10):
                fabric(m,H,-.562,sx-.357,2.552,rng.uniform(.681,1.014),rng.choice(['872923','663326','335f55','9c3628']),'d7bd83',id in (4,7))
            for u in (left+.308,right-.25):
                H.box(m,(u,-.594,1.631),(.191,.271,3.378),'Lacquer','774326',bevel=.017)
                H.box(m,(u,-.594,.266),(.271,.38,.531),'Stone','bba485',bevel=.03)
                H.box(m,(u,-.721,2.454),(.296,.723,.079),'WeatherSteel','735c45')
            if id in (0,3,5,7,9,11):
                H.box(m,(left+.421,-.816,3.662),(.086,1.472,.091),'Lacquer','82401a')
                for k in [0,1,2]:
                    H.place(w,'Lantern_1',(left+.421,-1.487,3.602-.415*k),.681)
            cable(m,H.pt(left,-.565,3.551),H.pt(right,-.626,3.534),.237,.011,'564539')
            if id%3!=2:
                p=H.pt(0,-1.493,2.619)
                w.light(p,'ffd99d' if j%3 else 'e9e8db',627,6.022,H.pt(-.361,-2.175,.016),outer=67,inner=24,source=.268,group='Retail',type='rect',size=[2.469,.128])
            for i in range(2):
                if i and id%2:continue
                u=left+.674 if i==0 else right-.694
                K.local(H,'plant',(u,-1.327,-.009),rng.uniform(-90,90),rng.uniform(.892,1.224),True)
            if id in [1,4,5,6,8,10]:
                K.local(H,'trestle',(.427,-1.292,-.012),90.,.792,True)
                H.place(w,'Floor_Service',(.128,-1.293,.747),.847,-7.)
                K.local(H,'tea',(.9,-1.321,.754),27,.841)
                if id!=10:K.local(H,'fold',(-.574,-1.36,0.),-42.,.698,True)
            elif id in [2,3,7,9]:
                K.local(H,'crate',(.907,-1.364,0.),rng.uniform(-10.,8.),1.08,True)
                K.local(H,'broom',(1.482,-.779,0.),101.,.917)
            if id in [0,1,3,4,6,8,10]:
                # Gables at the west end and shaded lower half-roofs.
                roof(m,H.pt(0,.131,10.697 if j%2 else 7.191),sx+.067,2.379,.804,'long',rot=H.angle,seed=3462+id,accent=.573)
        for j,(u,v) in enumerate(pairs(fseq(0.,L,21.))):
            roof(m,F.pt((u+v)*.5,4.487,18.189),v-u+.277,10.797,2.757 if j%2 else 3.156,'long',rot=F.angle,seed=10841+level*9+j,accent=.714)
    # Walking route and road approach remain clear. Planting, vents and cycle stands
    # sit between the western bays, not on the road centre-lines.
    for i,(x,y) in enumerate([(-48.143,2.68),(-54.641,.272),(-63.851,-1.21),(-73.08,-4.056),(-88.52,-5.238),(-97.56,-6.613),(-104.818,-7.575),(-116.38,-9.01),(-128.37,-6.03)]):
        z=walk_surface(x,y)
        F=Frame((x,y,z),7.021)
        F.box(m,(0,0,.251),(2.435,1.52,.601),'Stone','a29078',bevel=.068)
        F.box(m,(0,0,.555),(2.307,1.331,.067),'Understory','a09565',bevel=.026)
        w.collide(F.pt(0,0,.243),(2.39,1.494,.598),F.angle)
        K.local(F,'plane' if i%3 else 'tree',(0,0,.437),rng.uniform(-180,180),rng.uniform(.821,1.279))
        for dx in (-.72,.72):w.place('Fern_%d'%rng.randrange(3),F.pt(dx,-.121,.511),yaw=rng.uniform(-72,71),scale=1.27)
        if i in (0,3,6):
            K.local(F,'bin_4',(-1.647,-.027,.017),-33,1.17,True)
        elif i<8:
            for j in [0,1]:
                p=F.pt(-2.27-.933*j,-.265,0)
                K.place('scoot'+str(1+(i+j)%3),P(p,walk_surface(*p[:2])),-55+i*.9,.924,True)
        if i in (2,5,7):
            q=F.pt(.819,-.465,.622)
            m.box(q,(.23,.342,.234),'Metal','625341',rot=7.02,bevel=.037)
            w.light(add(q,(0,0,.153)),'ffe3ab',649,6.276,F.pt(0,0,3.38),outer=36,inner=13,source=.154,group='Lane')
    w.freeze(m);w.freeze(ramp)
def all_west(w,K):
    m=w.mesh('West_Elevated_Walk','Public',origin=(-204.,-17.,2.71))
    paths_w(w,m,K)
    portals(w,m,K)
    w.freeze(m)
    western_sill(w,K)

