"""Jialing River: public quay at Hongyadong and the visible section of Qiansimen.
See N16, N08, D17 and D18. Positions and cuts in the lower footways are taken from OSM.
No inland block at the far end or second playable district is supplied by this module."""
from streets import *
import math
def bridge_x(y):
    return 202.926+.024672*y
def deck_z(y):
    return float(np.interp(y,[-753,-673,-593,-353,-220,-71,-41,10,47],[37.48,38.82,39.88,42.36,42.87,42.48,42.06,41.54,41.08]))
def bd(y,x=0,dz=0):
    return (bridge_x(y)+x,y,deck_z(y)+dz)
def add_axis(w):
    w.mat(pbr('Vermilion','fine_grained_wood',11.74,rough=.394,metal=.362,glow=2.28,strength=3.93))
    w.mat(spec('Truss',rough=.379,metal=.245,glow=3.531,kind='girder'))
    w.mat(spec('DeckSteel',rough=.415,metal=.29,glow=.619,kind='girder'))
    w.mat(spec('AmberRail',rough=.418,metal=.122,glow=.195,two=True))
    w.mat(pbr('PaintedPier','concrete_wall_004',9.33,rough=.581,strength=2.48,glow=.371,kind='pier'))
    w.mat(spec('PylonLight',rough=.31,metal=.29,glow=.89))
def span_support(w):
    # Surveyed deck over the water. Collision is independent of Nanite's fallback
    # hull, so scripted traffic and camera traces have the same grade as the asphalt.
    for a,b in pairs([-741.,-673.,-593.,-353.,-220.,-71.,-41.,10.,47.]):
        pts=bd(a),bd(b)
        dx,dy,dz=sub(pts[1],pts[0])
        yaw=math.degrees(math.atan2(dy,dx))
        pitch=math.degrees(math.atan2(dz,math.hypot(dx,dy)))
        L=mathdist(*pts)
        for side,z,h,span in [(0.,-.347,.688,16.97),(0.,.423,.843,.498),
                       (-10.18,-.194,.802,3.185),(10.18,-.194,.802,3.185),
                       (-11.751,.844,1.411,.163),(11.751,.844,1.411,.163),
                       (-8.171,.317,.638,.424),(8.171,.317,.638,.424)]:
            mid=add(mix(*pts,.5),(side,0,z))
            w.collide(mid,(L+.625,span,h),yaw,pitch)
def footbridge(w):
    span_support(w)
    # The main deck carries four lanes, two footways and the rail truss. Metric widths
    # follow the OSM bridge outline. Only the abutment is in the playable map.
    for ii,(ya,yb) in enumerate(pairs([-741.,-673.,-593.,-353.,-209.,-113.,-49.,47.])):
        m=w.mesh('Qian_%02d'%ii,'Bridge',origin=bd((ya+yb)*.5))
        near=ii>=5
        ends=fseq(ya,yb,16.)
        for k,(s,t) in enumerate(pairs(ends)):
            def edge(x,dz):return bd(s,x,dz),bd(t,x,dz)
            def beam(x,dz,width,height,mat,c):
                m.beam(*edge(x,dz),width,mat,c,height,omit='LR')
            beam(0.,-.784,23.84,1.42,'Concrete','ad9c8b')
            beam(0.,-.094,16.963,.182,'Asphalt','e9e4d5')
            beam(0.,.416,.482,.831,'Concrete','b3b1a7')
            beam(0.,.906,.123,.137,'Metal','a9a39d')
            beam(0.,-11.58,17.73,1.02,'DeckSteel',tone('8c2b2c',1,53))
            m.beam(bd(s,-9.,-11.),bd(s,9.,-11.),.85,'DeckSteel',tone('ae3129',1,76),.81)
            for sign in (-1,1):
                beam(sign*10.18,.046,3.11,.324,'Pavement','dcdbcd')
                beam(sign*11.761,-.921,.561,1.771,'Concrete','b7a995')
                beam(sign*12.045,-.873,.185,1.698,'Truss',tone('fe183f',1.,127))
                beam(sign*12.031,-1.637,.306,.421,'Truss',tone('c3142c',1.,111))
                beam(sign*12.167,-.168,.115,.088,'Strip',tone('fc133b',1.,79))
                beam(sign*12.183,-1.515,.116,.101,'DeckSteel',tone('6a171c',1.,47))
                for t0 in np.arange(s,t,4.016):
                    m.beam(bd(t0,sign*12.137,-1.474),bd(t0,sign*12.137,-.203),.132,'DeckSteel',tone('811120',1.,72),.821)
                beam(sign*8.175,.315,.352,.549,'Concrete','cec7ba')
                beam(sign*8.165,.683,.106,.114,'Metal','848886')
                if ii>0:
                    mark(m,*edge(sign*4.199,0),.109,'efefef',lift=.008)
                    for r in [.419,7.835]:mark(m,*edge(r*sign,0),.137,'fff6d5',lift=.011)
                handrail(m,*edge(11.799*sign,.218),h=1.30,spacing=1.84 if near else 3.66,kind='road',collision=False)
                if near:
                    for p in np.arange(s,t,.18):
                        m.beam(bd(p,sign*11.823,.288),bd(p,sign*11.823,1.38),.025,'Metal','aeaaa4',.052)
                # Narrow vertical acoustic screen and joints visible along Q15.
                for st,et in pairs(fseq(s,t,3.21)):
                    for h0,h1,a0,a1 in [(.36,1.82,0.,0.),(1.82,2.314,.0,.174)]:
                        m.beam(bd(st,sign*(11.667-a0),h0),bd(st,sign*(11.667-a1),h1),.058,'Metal','867f77',.059)
                    m.beam(bd(st,sign*11.619,1.807),bd(et,sign*11.619,1.807),.053,'Metal','a19d94',.053)
                    if et<-135.:
                        m.quad(bd(st,sign*11.65,1.788),bd(et,sign*11.65,1.788),bd(et,sign*11.481,2.316),bd(st,sign*11.481,2.316),'AmberRail',tone('ddad7d',1.,107))
                for tr,h in [(-2.36,1.431),(-11.213,1.515)]:
                    beam(8.565*sign,tr,1.184,h,'Truss',tone('bb1924',1,118 if tr>-5. else 78))
                    beam(9.172*sign,tr+.38,.093,.183,'Truss',tone('f92935',1,115))
                bay=(s+t)*.5
                # Vertical plate joins and a Warren truss in hot orange shop paint
                for st in (s,t):
                    a=bd(st,8.569*sign,-10.873);b=bd(bay,8.569*sign,-2.43)
                    m.beam(a,b,1.161,'Truss',tone('ae1921',1.,88),1.093)
                    m.beam(add(a,(sign*.539,0,0)),add(b,(sign*.539,0,0)),.186,'Truss',tone('dc1c26',1.,133),1.185)
                    m.beam(add(a,(sign*.556,0,0)),add(b,(sign*.556,0,0)),.231,'Truss',tone('b52019',1.,91),.927)
                    # Fill plates and service-bay accents. Spatial lighting tapers up the braces.
                    for u in [.041,.861]:
                        m.beam(add(mix(a,b,u),(sign*.689,0,0)),add(mix(a,b,u+.111),(sign*.689,0,0)),.064,'Truss',tone('a82122',1,113),1.051)
                    m.beam(bd(st,sign*8.03,-3.25),bd(st,sign*11.79,-1.697),.211,'DeckSteel','9b211c',.483)
                m.beam(bd(s,sign*8.571,-10.992),bd(s,sign*8.571,-2.49),.246,'DeckSteel',tone('861f21',1.,80),.253)
                m.box(bd(s,sign*8.5,-10.87),(1.255,1.25,.749),'Truss',tone('cb1934',1.,92))
                for y in [s,bay]:
                    m.orb(bd(y,sign*9.359,-10.37),(.174,.339,.134),'Lamps','ff6552',10,6)
                    m.box(bd(y,sign*9.309,-10.58),(.747,.954,.204),'Metal','812627')
                if sign<0 and near and k%2==0:
                    # Illuminate the red braces through a true, spatially limited source.
                    w.light(bd(s,sign*9.876,-10.61),'ff1634',1753,10.12,bd(s,sign*8.48,-3.17),source=.205,outer=42,inner=10,group='Bridge')
                for u in (2.182,5.792):
                    beam(sign*u,-10.799,.153,.267,'WeatherSteel','c6c5b7')
                    beam(sign*u,-10.694,.146,.082,'Metal','aeaba7')
                for u in (3.99,7.294):
                    beam(u*sign,-8.527,.052,.058,'Metal','727882')
            if k%2==0:
                for sign in (-1,1):
                    x=8.223*sign
                    m.tube(bd(s,x,.347),bd(s,x,7.272),.131,'Metal','a4a4a5',10,.077)
                    for j in range(8):
                        def arc(h):return bd(s,x-sign*1.716*(1.-cos(h*pi/2)),7.271+1.29*sin(h*pi/2))
                        m.tube(arc(j/8.),arc((j+1)/8.),.077,'Metal','97938e',9,caps=False)
                    m.beam(bd(s,x-sign*1.719,8.56),bd(s,x-sign*2.703,8.57),.346,'Lamps','fff2d2',.093)
        w.freeze(m)


def pylon(w):
    m=w.mesh('Qian_Pylon','Bridge',origin=bd(-353.),gi=True)
    y=-353.
    # Longitudinally faceted concrete formwork and recessed edges. The two lower
    # limbs join below the lower chord, the sides taper over the carriageway.
    def loft(y,rows,sign,backshade=False):
        x0=bridge_x(y)
        def vertices(z,c,r,d,i):
            X=x0+sign*c
            return [(X+r*u,y+d*v,z) for u,v in ((-1.,-.62),(-.73,-1.),(.73,-1.),(1.,-.62),(1.,.62),(.73,1.),(-.73,1.),(-1.,.62))]
        sets=[vertices(*r) for r in rows]
        for (a,b),(r,q) in zip(pairs(sets),pairs(rows)):
            for k in range(8):
                kk=(k+1)%8
                c='c9c4b9' if k in (1,5) else 'a6a395' if k in (3,7) else 'e0d8c6'
                wcoord=[(u,z/9.33) for u,z in [(0,r[0]),(1,r[0]),(1,q[0]),(0,q[0])]]
                points=[a[k],a[kk],b[kk],b[k]]
                colors=[tone(c,1,r[-1]),tone(c,1,r[-1]),tone(c,1,q[-1]),tone(c,1,q[-1])]
                m.quad(*points,'PaintedPier',c,uv=wcoord,colors=colors)
        for end in (-1,1):
            aa=sets[0] if end<0 else sets[-1]
            for i in range(1,7):
                m.tri(aa[0],aa[i],aa[i+1],'Concrete','b4aba2',front=(0.,0.,end))
    base=[(-55.,0,8.86,7.84,11),(-19.47,0,9.61,7.813,12),(-18.81,0,9.705,7.812,16),
          (-7.43,0,11.23,7.69,31),(3.68,0,12.58,7.32,51),(13.126,0,13.704,7.073,72)]
    loft(y,base,1)
    # The fine tide gauge on the outward face picks up only one side of the flood.
    for j in range(55):
        z=-18.72+.509*j
        d=float(np.interp(z,[r[0] for r in base],[r[3] for r in base]))
        X=bridge_x(y)-.29
        for f in [-1,1]:
            m.box((X,f*(d+.037)+y,z),(.329 if j%4 else .852,.088,.163),'Matte','403e39')
            if j%4==0:m.box((X+.733,f*(d+.047)+y,z+.136),(.192,.094,.53),'Matte','4c4a43')
    for sign in (-1,1):
        segments=[(13.098,6.85,6.85,7.073,72),(13.412,7.54,6.201,7.02,71),
                  (14.45,8.37,5.527,6.949,68),(16.31,9.449,4.68,6.64,63),(19.73,10.895,3.639,6.365,56),
                  (23.2,12.005,2.872,6.069,49),(27.3,12.972,2.249,5.872,41),(34.1,14.084,1.95,5.644,32),(43.,14.611,1.91,5.57,63),
                  (52.4,14.313,1.832,5.51,71),(63.,12.872,1.834,5.45,96),(73.,10.228,1.987,5.33,123),
                  (80.7,7.554,2.113,5.259,119),(89.91,4.641,2.256,5.133,105),
                  (97.,2.54,2.54,4.987,133),(101.22,2.534,2.534,4.86,116),(120.61,2.38,2.11,4.31,75),
                  (126.92,2.72,1.523,4.111,86)]
        loft(y,segments,sign)
        for ix,(z,c,r,d,i) in enumerate(segments):
            if ix and z>=70:
                t,o,a,b,j=segments[ix-1]
                for s in (-1,1):
                    p=(bridge_x(y)+sign*(c+.728*r),y+s*d,z)
                    q=(bridge_x(y)+sign*(o+.728*a),y+s*b,t)
                    m.tube(p,q,.055,'Trace',tone('efdfee',1.,114),7,caps=False)
        m.orb((bridge_x(y)+sign*2.27,y-2.,127.24),.258,'Lamps','fe1607')
        for yy in (y+1.76,y-1.76):
            w.light((bridge_x(y)+sign*13.2,yy,42.67),'ffe1c4',30313,49.16,(bridge_x(y)+sign*10.4,yy,75.43),outer=21,inner=12,source=.532,group='Bridge')
    # Single plane fan. Stay anchor numbers interpolate the visible main and side span.
    for side,length in ((1.,312.),(-1.,240.)):
        for i in range(10):
            a=y+side*((96. if side>0 else 80.)+16.*i)
            b=y+side*4.57
            top=94.51+3.4*i
            p=bd(a,0,.54)
            q=(bridge_x(b),b,top)
            m.tube(p,q,.133 if i<5 else .142,'PylonLight',tone('d5a46d',1,66+i*9),10)
            m.tube(p,mix(p,q,.043),.351,'Metal','807770',12,.235)
            m.tube(q,mix(q,p,.021),.349,'Metal','8d7965',12,.273)
            m.box(bd(a,0,.694),(.784,1.309,1.462),'Concrete','b99776',bevel=.072)
            m.orb(bd(a,0,1.439),(.22,.31,.14),'Strip','f9c46d')
    for pier in (-41.,-593.,-673.):
        x=bridge_x(pier);z=deck_z(pier)-11.88
        loft(pier,[(-31.,0,5.194,3.64,9),(-5.,0,4.877,3.46,13),(17.,0,4.356,3.36,24),(22.,0,4.35,3.28,22),
                   (z-1.72,0,8.988,3.08,36),(z-.28,0,9.86,3.063,21)],1)
        for s in (-1,1):
            m.box((x+s*8.334,pier,z-.056),(1.822,3.83,.676),'Metal','7b7263')
        m.box((x,pier,-14.1),(11.768,8.,15.64),'Moss','c1bfae',bevel=.34)
        if pier>-60:
            for s in [-1,1]:
                w.light((x+s*4.27,pier-4.78,-5.47),'acc8fe',10226,34.,(x+4.76*s,pier-2.15,22.),outer=34,inner=17,source=.684,group='Bridge')
    w.freeze(m)

def bridge(w):
    add_axis(w);footbridge(w);pylon(w)


def float_point(x,y,z):return tuple(map(float,(x,y,z)))
def quay_access(w):
    # Ways 1416968881 and 1416968880. Flush top landing coincides with the gap in the road guard.
    m=w.mesh('Docks_Steps','Quay',origin=(-47.,-66.,-11.63))
    a,b,c=way(1416968881)[::-1];d=way(1416968880)[0]
    high,mid,bottom=-9.96,-13.55,-16.99
    H0=kerb(a[0])
    terrace(m,-6.56,-2.01,-27.955,-26.01,H0-.004,.49,'c8b99a','Limestone')
    A=(a[0],-27.858,H0);C=(*c,-5.041);D=(*d,high)
    for x in (-6.412,-2.134):
        handrail(m,(x,towpath(x)+.197,H0),(x,-27.91,H0),1.17,kind='quay')
    for p,q,side in [(A,C,0),(C,D,1)]:
        x=unit(p,q);y=norm((x[0],x[1],0))
        st=add(p,mul(y,1.153 if side else -.02));end=add(q,mul(y,-1.14 if side else -1.154))
        steps(m,st,end,3.91,kind='quay',lights=3,material='Limestone')
    m.box(add(C,(0,0,-.227)),(4.617,2.344,.47),'Pavement','ccbda8',rot=-34.75)
    w.collide(add(C,(0,0,-.227)),(4.611,2.34,.47),-34.75)
    terrace(m,-19.455,-15.276,-48.414,-43.666,high,.496,'cec2b1')
    for p in [A,C,D]:
        lo=add(p,(1.974,0,.02))
        w.light(add(lo,(0,0,.943)),'ffe7ba',243,4.3,p,outer=69,inner=31,group='Quay')
    plaque(m,(-6.968,-26.154,H0+1.041),1.58,.554,'游船码头 ↓',2,180,board='174952',ink='fbe6b7')
    for x in [-7.54,-6.4]:m.tube((x,-26.154,H0),(x,-26.154,H0+1.113),.037,'Metal','616268',12)
    # Three tier paths cut into the bank. Keep the step throats and access ramps clear.
    pathrows=[np.array(way(i)) for i in [809713502,1416968883,1416968882]]
    pathrows[2]=pathrows[2][::-1]
    stairs=[way(i) for i in range(1416968875,1416968880)]
    gang=[way(i) for i in [1423501054,1423501058,1423501059,1423501060]]
    rows=[high,mid,bottom]
    # Follow actual nodes for the walkable decks. Use closely fitted sealed bulkheads at the waterline.
    for i,(pts,z) in enumerate(zip(pathrows,rows)):
        xs=[float(p[0]) for p in pts]
        dx=2.27 if i==0 else 2.147
        openings=[s[i][0] for s in stairs] if i<2 else [s[1][0] for s in gang]
        x0=xs[0]-dx; x1=xs[-1]+dx
        def py(x):return float(np.interp(x,pts[:,0],pts[:,1]))
        knots=sorted(set(xs+fseq(x0,x1,6.447)+[p+v*2.386 for p in openings for v in (1,-1) if x0<p+v*2.386<x1]))
        for a,b in pairs(knots):
            open0=any(abs(.5*(a+b)-p)<2.386 for p in openings)
            y=py(a);q=py(b)
            def seg(o,zz=z):return (a,y+o,zz),(b,q+o,zz)
            for s in (-1,1):
                A0,B0=seg(s*dx)
                vertical(m,A0,B0,2.49 if i!=2 else 4.18,'Moss','c1bba7',(0,s,0))
                m.beam(add(A0,(0,0,-.214)),add(B0,(0,0,-.214)),.23,'Stone','ccc1a4',.393)
                if s==-1 and not open0:
                    handrail(m,*seg(s*(dx-.172)),1.104,spacing=1.91,kind='quay')
                if s==1 and i>0 and all(abs((a+b)*.5-u[i][0])>4.2+(b-a)*.5 for u in stairs):
                    m.beam(*seg(1.943,z+.176),.413,'Concrete','b1a28d',.347)
            for r in [-.33,1.24]:
                mark(m,*seg(r),.104,'eed3a2','Limestone',.007)
        # One continuous deck mesh with exact polygon collision. No hidden curb between pieces.
        m2=w.mesh('Quay_Course_%d'%i,'Quay',origin=(*pts[0],z),nanite=False,collision=True)
        ribbon(m2,[(x,py(x)-dx,z) for x in knots],[(x,py(x)+dx,z) for x in knots],'Pavement','d3cfba')
        w.freeze(m2)
        for a,b in pairs(xs):
            for x in fseq(a,b,14.6)[:-1]:
                k=x+1.965
                if k>x1 or min(abs(k-s[i][0]) for s in stairs)<2.3:continue
                point=(k,py(k)+1.75,z)
                m.tube(point,add(point,(0,0,3.374)),.072,'Metal','636464',12,.048)
                m.tube(add(point,(0,0,3.316)),add(point,(0,0,3.756)),.124,'Lamps','ffe7bb',16)
                m.tube(add(point,(0,0,3.756)),add(point,(0,0,3.812)),.168,'Metal','584b3f',14)
                w.collide(add(point,(0,0,1.41)),(.147,.146,2.83))
                w.light(add(point,(0,-.134,3.44)),'ffc780',816,6.336,add(point,(.37,-2.68,.37)),outer=66,inner=19,group='Quay',source=.124)
        for x in [x0,x1]:
            if x==x1 and i==0:continue
            handrail(m,(x,py(x)-dx,z),(x,py(x)+dx,z),h=1.081,kind='quay')
        if i!=2:
            # Inclined natural stone between the paved landings, with periodic drainage grooves.
            xs2=np.linspace(max(xs[0],pathrows[i+1][0,0]),min(xs[-1],pathrows[i+1][-1,0]),102)
            V=[(float(x),py(x)-dx+.03,z-.136) for x in xs2]
            T=[(float(x),float(np.interp(x,pathrows[i+1][:,0],pathrows[i+1][:,1]))+1.768,rows[i+1]-.107) for x in xs2]
            for a,b in zip(range(len(xs2)-1),range(1,len(xs2))):
                surf(m,V[a],V[b],T[b],T[a],'Moss',tone('aba686',.874+.118*sin(a*.557)))
                if not a%6:m.beam(V[a],T[a],.304,'Concrete','9a886c',.19)
    for j,st in enumerate(stairs):
        for i in [0,1]:
            p=(*st[i],rows[i]);q=(*st[i+1],rows[i+1])
            vec=norm((q[0]-p[0],q[1]-p[1],0))
            begin=add(p,mul(vec,2.07));finish=add(q,mul(vec,-1.986))
            steps(m,begin,finish,3.817,kind='quay',support=True,lights=3,material='Limestone')
    for j,(a,b) in enumerate(gang):
        p=(*b,bottom);q=(*a,-17.622)
        vec=norm((q[0]-p[0],q[1]-p[1],0))
        p=add(p,mul(vec,1.83));q=add(q,mul(vec,.45))
        deck=add(mix(p,q,.5),(0,0,-.163))
        yaw=degrees(atan2(vec[1],vec[0]))
        w.collide(deck,(mathdist(p,q)+.26,3.566,.328),yaw,degrees(atan2(q[2]-p[2],mathdist(p,q))))
        m.beam(add(p,(0,0,-.162)),add(q,(0,0,-.162)),3.57,'Metal','64676a',.332)
        for a0,b0 in pairs(fseq(0.,1.,.0182)):
            m.box(mix(p,q,.49*(a0+b0)),(.056,3.17,.023),'WeatherSteel','a59771',rot=yaw)
        for sign in [-1,1]:
            off=mul(cross(UP,vec),sign*1.704)
            A1=add(p,off);A2=add(q,off)
            handrail(m,A1,A2,h=1.167,kind='road',lamps=3)
            m.beam(add(A1,(0,0,.24)),add(A2,(0,0,.24)),.119,'Truss',tone('305079',1,42),.318)
            glow_line(m,add(A1,(0,0,1.128)),add(A2,(0,0,1.128)),.016,129,'b0efff')
    w.freeze(m)


def pontoon(w):
    # The exact outlines of the floating piers include the narrow extension on the western barge.
    gang=[way(k)[0] for k in [1423501054,1423501058,1423501059,1423501060]]
    z=-17.622
    for i in range(3):
        path=way(1430569102+i)
        m=w.mesh('Pier_%02d'%i,'Quay',origin=(*path[0],z))
        floor=w.mesh('Pier_walk_%02d'%i,'Quay',origin=(*path[0],z),collision=True,nanite=False)
        horizontal_poly(floor,Polygon(path),z,'Pavement','949796')
        w.freeze(floor)
        guide={j for j,p in enumerate(path) if min(math.dist(p,q) for q in gang)<.28}
        for j,(a,b) in enumerate(pairs(path)):
            A=(*a,z);B=(*b,z);D=mathdist(A,B)
            along=unit(A,B);front=cross(UP,along)
            for top,drop,mat,tint in [(0,.334,'Oxide','676766'),(-.332,.319,'Paint','1e4954'),(-.64,1.524,'WeatherSteel','3a3e3f')]:
                m.beam(add(A,(0,0,top-drop*.5)),add(B,(0,0,top-drop*.5)),.269,mat,tint,drop)
            for a1,b1 in pairs(fseq(0.,D,1.432)):
                c='efdb91' if int(a1/1.4)%2 else '313337'
                mark(m,add(A,mul(along,a1)),add(A,mul(along,b1)),.248,c,'Paint',.014)
            U=add(A,mul(along,2.151 if j in guide else .0));V=add(B,mul(along,-2.151 if j+1 in guide else .0))
            if dot(sub(V,U),along)>.33:
                handrail(m,U,V,1.088,kind='quay',lamps=6)
                for k in range(max(1,int((D-2.1)/3.353))):
                    p=add(mix(U,V,(k+.51)/max(1,int((D-2.1)/3.353))),mul(front,.31))
                    # Rubber fenders and brackets, chain attachment either side
                    m.orb(add(p,(0.,0.,-.915)),(.386,.404,.685),'Matte','27262a',12,6)
                    for s in (-.13,.13):
                        m.tube(add(p,(0,0,-.733)),add(add(p,mul(along,s)),mul(front,-.394)),.021,'Metal','72614d',8)
                if j in (0,1,2):
                    glow_line(m,add(U,(0,0,.153)),add(V,(0,0,.153)),.028,134,'cddfee')
        # Small ticket office, grooved siding, door and open waiting shelter
        F=Frame(([-.045,-78.7,-173.82][i],[-95.972,-108.654,-117.866][i],z),8.74)
        T=Frame(F.pt(-.416,.37,0),188.74)
        F.box(m,(.41,-.56,1.316),(7.73,3.164,2.648),'Tunnel','9eacae',bevel=.094)
        w.collide(F.pt(.41,-.56,1.316),(7.73,3.164,2.648),8.74)
        for j in range(63):F.box(m,(-3.373+.12*j,-2.196,1.34),(.036,.117,2.556),'Enamel','97b4c1')
        F.box(m,(.22,-.49,2.789),(8.41,4.273,.274),'Metal','263e59',bevel=.091)
        for u in [-2.987,-1.212,.497,2.069]:
            ww=1.449
            T.box(m,(u,-.682,1.524),(ww,.127,1.15),'Metal','3e494d',bevel=.016)
            T.box(m,(u,-.76,1.53),(ww-.096,.041,1.067),'FacadeGlass',tone('97cbe9',1.,133))
            T.box(m,(u,-.81,1.53),(.034,.031,1.069),'Metal','455454')
        plaque(m,T.pt(-.5,-.851,2.474),6.62,.551,['嘉陵江   观光游船','候船处   水上巴士','江岸服务站'][i],2,T.angle,board='103764',ink='c2e8ff')
        T.box(m,(0,-.891,.913),(7.384,.365,.033),'Metal','52585b')
        w.light(T.pt(0,-1.13,2.42),'b4dafe',997,6.25,T.pt(0,-2.53,.097),type='rect',group='Quay',size=[3.78,.289])
        for s in (-1,1):
            for x in (5.86,9.22,12.604):
                for y in (-1.388,1.42):
                    F.tube(m,(s*x,y,0),(s*x,y,2.935),.07,'Metal','697472',12)
                F.box(m,(s*x,0,2.87),(.221,3.236,.116),'Metal','627076')
                F.box(m,(s*x,0,2.767),(.106,1.626,.052),'Lamps','e3eaff')
            F.box(m,(s*9.204,0,2.992),(7.713,3.331,.147),'Enamel','245477',bevel=.034)
            for j in range(9):
                u=s*(6.133+j*.687)
                F.box(m,(u,-.702,.481),(.589,.596,.105),'Enamel','6b92b0',bevel=.042)
                F.box(m,(u,-.977,.756),(.611,.106,.558),'Enamel','6294b4',bevel=.044)
                F.box(m,(u,-.702,.213),(.167,.317,.478),'Metal','849092')
            w.collide(F.pt(s*8.893,-.7,.436),(6.197,.618,.875),8.74)
        w.freeze(m)


def promenade(w):
    # D17: tall concrete pilasters descend to a lower covered gallery, two levels below the road.
    # N16: pier letter groups are separated by the structural columns. Deck outline uses the same
    # edge definition as the road above, including the taper toward Qiansimen.
    rng=random.Random(3750336)
    w.mat(spec('RiverType',base='Assets/Derived/Signs.png',kind='sign',two=True,glow=5.23,rough=.25))
    w.mat(spec('PierGlass',rough=.266,metal=.46,glow=.526))
    w.mat(spec('BayLamp',rough=.27,metal=.197,glow=4.77))
    w.mat(pbr('MarketWall','concrete_wall_004',3.33,rough=.749,strength=1.58,glow=.27))
    w.mat(pbr('Shutter','painted_metal_shutter',2.551,strength=1.44,rough=.631))
    for segment,(lo,hi) in enumerate(pairs([-345.,-222.,-159.,-85.,-12.42,48.,85.7,112.95,142.28,172.78,202.33,249.,315.])):
        x=(lo+hi)*.5
        m=w.mesh('Pier_Bays_%02d'%segment,'Quay',origin=(x,towpath(x),-6.))
        def f(q):
            return lerp(towpath(q),outer(q)-.16,fade(q,205.,218.))
        def portal(k,offset,depth):
            y=f(k)+offset;top=low(k)-1.38
            c=(k,y,(top-23.88)*.5)
            dims=(1.603,depth,top+23.88)
            a=yaw_at(f,k)
            m.box(c,dims,'Moss','b3ac97',rot=a,bevel=.119)
            m.box((k,y,-14.983),(1.95,depth+.41,12.89),'Concrete','938c7c',rot=a,bevel=.144)
            m.box((k,y,top-.66),(3.216,depth+.703,1.407),'Concrete','aba79b',rot=a,bevel=.102)
            m.box((k,y,top-1.579),(2.616,depth+.381,.457),'Concrete','b9b9aa',rot=a,bevel=.115)
            for u in [-.683,.683]:
                m.tube((k+u,y-.538*depth,top),(k+u,y-.538*depth,-18.643),.072,'Metal','676966',9)
            w.collide(c,dims,a)
        open0=-230<lo<202.3
        n=max(1,round((hi-lo)/29.))
        for k in fseq(lo,hi,30.88)[:-1]:
            portal(k,2.338,1.882)
            portal(k,14.38,1.96)
            a=yaw_at(f,k);s=Frame((k,f(k),low(k)),a)
            s.box(m,(0,8.973,-1.922),(1.831,17.77,1.254),'Concrete','b0ad9c')
            s.box(m,(0,8.866,-10.996),(1.302,16.636,1.389),'Concrete','959384')
            if -22.<k<=179.:
                w.light(s.pt(0,-.621,-.715),'baf0ff',1792,12.8,s.pt(0,1.374,-6.68),outer=43,inner=18,source=.304,group='Quay')
        knots=fseq(lo,hi,4.66)
        for a,b in pairs(knots):
            for dist0,mat,c in [(1.28,'Moss','ccc6b5'),(4.396,'Concrete','9d9a8e'),(12.86,'Concrete','918f81')]:
                m.beam((a,f(a)+dist0,low(a)-1.3),(b,f(b)+dist0,low(b)-1.3),.947,mat,c,1.111)
            # Cover the bottom of the observation deck
            points=[(a,f(a),low(a)-1.27),(b,f(b),low(b)-1.27),(b,outer(b)+.228,low(b)-1.27),(a,outer(a)+.228,low(a)-1.27)]
            m.quad(*points,'Concrete','afa78d',front=(0,0,-1))
            if open0:
                U=(a,f(a)+1.68,-9.523);V=(b,f(b)+1.68,-9.523)
                m.beam(add(U,(0,0,-.597)),add(V,(0,0,-.597)),.752,'Moss','b7ac93',1.302)
                handrail(m,U,V,h=1.19,kind='road',collision=False)
                surf(m,U,V,add(V,(0,14.,0)),add(U,(0,14.,0)),'Concrete','a5a39a')
                # Secondary cooling-water and service pipes
                for dy,r,tint in [(2.074,.137,'cebea6'),(2.407,.063,'a18f78'),(3.721,.26,'98989a')]:
                    m.tube((a,f(a)+dy,-10.87),(b,f(b)+dy,-10.87),r,'WeatherSteel',tint,9,caps=False)
                # Led tubes recessed at joist bays under the road
                loc=(a+b)*.5
                m.beam((a+.389,f(a)+1.522,low(a)-1.811),(b-.33,f(b)+1.522,low(b)-1.811),.184,'Lamps',tone('a3d7ff',1.,rng.randint(100,181)),.078)
                m.beam((a+.207,f(a)+3.526,-6.083),(b-.224,f(b)+3.526,-6.083),.13,'Trace',tone('b5e1ff',1.,rng.randint(164,213)),.086)
            # Waterproof retaining wall on the inland side of the road
            YA=inner(a)+1.08;YB=inner(b)+1.08
            m.beam((a,YA,-11.64),(b,YB,-11.64),.776,'Moss','b1ac99',21.471)
        if open0:
            for j,(a,b) in enumerate(pairs(fseq(lo+1.132,hi-.892,6.096))):
                cx=(a+b)*.5
                F=Frame((cx,f(cx)+5.533,-9.523),yaw_at(f,cx))
                L=mathdist((a,f(a),0),(b,f(b),0))
                front=rng.choice(['91ceeb','adc6da','86c4d4','b6a584','bbd9e9'])
                score=(3*j+5*segment)%13
                closed=score in (0,4,5,8,9,11,12)
                F.box(m,(0,1.637,3.734),(L,3.341,7.58),'MarketWall',tone(front,1,rng.randint(18,37)),omit='DB')
                F.box(m,(L*.48,-.207,2.018),(.189,.295,4.193),'WeatherSteel','8e8174')
                if rng.random()<.191 or closed:
                    F.box(m,(0,-.092,1.33),(L*.87,.197,2.64),'Shutter','c8c0ad')
                else:
                    F.box(m,(0,-.107,1.48),(L*.939,.171,2.68),'PierGlass',tone(front,1,rng.randint(30,122)),omit='B')
                    for k in range(5):
                        F.box(m,((k-2)*L*.233,-.226,1.418),(.054,.109,2.828),'Metal','5a656b')
                    for z in (.066,2.336,2.792):
                        F.box(m,(0,-.221,z),(L*.969,.09,.063),'Metal','5a656b')
                    F.box(m,(0,-.621,2.917),(L*.947,1.21,.124),'Enamel','284f82')
                    F.box(m,(0,-1.166,2.844),(L*.854,.081,.049),'Lamps',tone(front,1,165))
                    if rng.random()>.35:
                        plaque(m,F.pt(0,-.249,3.443),L*.878,.746,rng.choice(['游船售票处','候船大厅','江边凉茶','山城小面','渔港饭馆','观光码头','江岸茶铺','滨江步道']),2,F.angle,board=rng.choice(['194570','942623','253855']),ink=front)
                # The flood deck has continuous deep horizontal openings,
                # islands of lit clerestories, columns and exposed drainage.
                score=(3*j+5*segment)%13
                wash=['a4e4fc','6ac5e3','cff3fb','9bc9ef','d9e8d6','5d9eff','7799eb','f49543','ffd291','802e37','757b8c','847068','cbb6aa'][score]
                bright=score<9
                F.box(m,(0,-.247,5.286),(L*.987,.389,2.628),'Glass','19303e',omit='TB')
                for t in range(5):
                    u=(t-2)*L*.186
                    F.box(m,(u,-.472,5.418),(L*.175,.139,1.779),'BayLamp',tone(wash,.713,(49+28*((score+2*t)%5)) if bright and (score+t)%7 else 4),omit='BDT')
                    F.box(m,(u,-.553,5.852),(L*.178,.024,.087),'Metal','535454')
                    if (t+score)%4==2:
                        F.box(m,(u,-.577,5.49),(L*.163,.042,.967),'Panel','656b71',omit='B')
                for k in range(2):
                    F.box(m,(0,-.775,6.479+k*.168),(L,.384,.124),'Metal','343841')
                    if score<7:F.box(m,(0.,-.969,6.428+k*.168),(L*.931,.164,.077),'Lamps',tone(wash,.944,151))
                if score in (2,5,8,10):
                    F.box(m,(L*.455,-1.282,3.842),(.305,2.438,7.862),'Moss','8f8b73')
                    F.tube(m,(L*.455,-2.537,.07),(L*.455,-2.537,7.22),.082,'Enamel','766650',9)
                if score in (2,3,4,5,6) and not (95.<cx<141.):
                    caption=['候船大厅','夜游两江','游船售票处','茶水','观光码头'][score-2]
                    F.box(m,(0,-2.234,3.964),(L*.924,.364,1.128),'Enamel','143e66')
                    text(m,F.pt(0.,-2.433,3.938),caption,1.036,'dcf5ff',2,F.angle,width=min(L*.823,1.144*len(caption)),mat='PaperLetters')
                if score in (0,3,5,8,9,10,12):
                    # Openings on the riverside are interrupted by bracing, closed bays and pipes.
                    for k in [-1,1]:
                        F.beam(m,(-L*.47,-3.51,3.45+k*2.78),(L*.47,-3.51,3.45-k*2.78),.214,'WeatherSteel','606d74',.321)
                    if score in (0,3,8):
                        F.box(m,(0.,-3.63,3.46),(L*.94,.25,6.456),'Shutter','434a4f')
                if score in (1,2,5,7,10):
                    F.box(m,(0,-3.817,7.342),(L,.309,.164),'Lamps',tone('97cffa',.951,86))
                    F.box(m,(.452*L,-3.813,5.583),(.129,.21,3.619),'Trace',tone('71b8ff',1.,148))
                if j%2==0 and 0<cx<180:
                    w.light(F.pt(0,-1.48,2.737),front,1752,8.037,F.pt(0,-3.177,.052),outer=63,inner=32,source=.324,group='Quay')
            # Anchored braces appear at the primary bays.
            for a in [lo+3.62,hi-3.62]:
                sign=1 if a<x else -1
                m.beam((a,f(a)+2.46,-10.43),(a-3.144*sign,f(a)+2.46,-13.41),.479,'Concrete','838474',.74)
        w.freeze(m)
    m=w.mesh('Riverfront_Type','Quay',origin=(125.,-25.,-5.61),shadow=False)
    for a,b,caption in [(115.701,141.129,'洪崖洞民俗'),(95.0,111.669,'风貌区')]:
        cx=(a+b)*.5;F=Frame((cx,towpath(cx)+.481,-5.432),yaw_at(towpath,cx))
        for Hz in (-1.68,-.402,.548,1.495):
            F.box(m,(0,.285,Hz),(b-a+.64,.188,.104),'Metal','4c4e49')
        for xx in np.linspace(a-cx,b-cx,len(caption)*2+1):
            F.box(m,(xx,.529,.19),(.106,.196,6.737),'Metal','4b5157')
        text(m,F.pt(0,-.156,0.),caption,4.157,'a3fff8',0,F.angle,width=b-a,mat='RiverType')
        for u in np.linspace(a-cx+1.073,b-cx-1.073,len(caption)):
            w.light(F.pt(u,-.491,-1.976),'54d6f8',1410,8.213,F.pt(u,-.846,-6.034),group='Quay',outer=58,source=.365)
    w.freeze(m)


def ferry(w):
    """River tour vessels present in D18 and N16. Positive local X is the bow."""
    w.mat(spec('CabinBlue',rough=.168,metal=.578,glow=.254))
    w.mat(spec('RopeLights',rough=.317,metal=.351,glow=7.957,kind='light'))
    for i in (0,1,2):
        m=w.mesh('Tour_Boat_%d'%i,'Quay',auto=False,cull=1590,
                 tag='Move_Ship' if i==0 else '',gi=True)
        shell=('c6d4e2','d4d1c3','9badba')[i]
        band=('063462','326b65','215471')[i]
        neon=('89bdef','bbe9ff','8e8df7')[i]
        rand=random.Random(7801+i)
        # Long hull, a broad square stern and rounded flare toward the bow.
        def plan(u,v,h):
            x=lerp(-21.37,22.673,u)
            curve=1.-.159*fade(u,.146,0.)-.926*fade(u,.768,1.008)
            return (x+(h-1.84)*.717*fade(u,.704,1.), v*curve*(4.37-.436*fade(h,.994,-.832)),h+.336*fade(u,.82,1.))
        us=fseq(0.,1.,.035)
        for u,v in pairs(us):
            for s in [-1,1]:
                for h1,h2,mat,c in [(-1.382,.206,'WeatherSteel','7d3222'),(.206,.894,'Paint',band),(.894,1.45,'Paint',shell),(1.45,1.712,'Metal','434342'),(1.712,1.88,'Paint',shell)]:
                    m.quad(plan(u,s,h1),plan(v,s,h1),plan(v,s,h2),plan(u,s,h2),mat,c,front=(0,s,0))
                glow_line(m,plan(u,s*1.015,1.798),plan(v,s*1.015,1.798),.146,211,'fffadf' if not i else neon,'RopeLights')
                if i!=1:glow_line(m,plan(u,s*1.009,.867),plan(v,s*1.009,.867),.064,153,neon,'RopeLights')
                a=plan(u,s*.964,1.88);b=plan(v,s*.964,1.88)
                handrail(m,a,b,1.024,1.73,kind='road',collision=False)
            surf(m,plan(u,-1,1.869),plan(v,-1,1.869),plan(v,1,1.869),plan(u,1,1.869),'Pavement','c6b795')
        for u in (0,1):
            m.quad(plan(u,-1,-1.326),plan(u,1,-1.326),plan(u,1,1.886),plan(u,-1,1.886),'Paint',shell,front=(2*u-1,0,0))
        decks=[[(1.874,35.73,-1.486,6.938,.65),(4.485,32.491,-1.064,6.236,.71),(7.051,23.12,.473,5.87,.75)],
               [(1.874,31.193,-1.665,6.962,.59),(4.485,17.173,2.684,5.76,.83),(7.051,7.439,4.982,5.358,.52)],
               [(1.874,36.091,-1.721,6.738,.68),(4.485,32.682,-2.456,6.118,.76),(7.051,14.94,1.328,5.331,.57)]][i]
        for z,L,x0,D,night in decks:
            m.box((x0,0,z+1.198),(L,D,2.399),'Paint',('26334a','293d41','3c4645')[i],bevel=.286)
            m.box((x0,0,z+2.391),(L+2.,D+1.36,.296),'Metal','afb8b4',bevel=.089)
            for s in [-1,1]:
                y=s*(D*.5+.031)
                N=round(L/1.289)
                for j in range(N):
                    x=x0+L*((j+.5)/N-.5)
                    grade=night*(.371+.214*sin(j*.756-z)+.106*cos(j*.32)+.071*sin(j*3.+z))
                    if j%7==3:grade*=.167
                    m.box((x,y,z+1.277),(L/N-.142,.094,1.318),'CabinBlue',tone('7cb7e6' if (j+i)%7 else 'fab785',.863,int(207*grade)),bevel=.039)
                    m.box((x-.349,y+s*.05,z+1.366),(.037,.033,1.162),'Metal','333b40')
                    if j%3==2:m.box((x,y+s*.085,z+1.708),(.816,.064,.142),'Trace',tone('fbde91',1.,67))
                    if (2*j+i)%9<4:
                        # Passenger shadows at varying scale, kept behind the handrails.
                        tx,ty=x+rand.uniform(-.143,.39),y+s*.138
                        h=rand.uniform(1.31,1.639)
                        m.orb((tx,ty,z+h),(.112,.096,.143),'Matte','211f28',9,5)
                        m.orb((tx,ty,z+h-.399),(.223,.134,.314),'Matte',rand.choice(['353242','273856','465350','542c28']),8,5)
                    if j%2:
                        m.tube((x,y+s*.568,z+.064),(x,y+s*.568,z+1.045),.031,'Metal','d6d4ce',7)
                m.box((x0,y+s*.057,z+.388),(L-.176,.1,.223),'Enamel',band)
                m.box((x0,y+s*.565,z+1.039),(L-.115,.059,.049),'Metal','99b8cb')
                if i!=1 or z<4.5:
                    m.box((x0,y+s*.604,z+.119),(L+.883,.143,.119),'RopeLights',tone(neon,1.,152))
                m.box((x0,y+s*.679,z+2.334),(L+1.78,.147,.137),'RopeLights',tone('dab990' if i==1 else 'd8f2ff',1.,151))
                m.box((x0,y+s*.667,z+2.495),(L+1.84,.1,.064),'RopeLights',tone(neon,1.,157))
                for j in range(6):
                    y0=(j-2.5)*D/6.2
                    m.box((x0+s*(L*.5+.061),y0,z+1.306),(.132,D/6-.145,1.248),'CabinBlue',tone('7296b1',1.,44),bevel=.027)
                m.box((x0+s*(L*.5+.999),0,z+2.405),(.11,D+1.095,.12),'Lamps','ffda89')
                if z>2.:
                    for k in fseq(-L*.5,L*.5,4.535):
                        m.tube((x0+k,s*(D*.5+.495),z),(x0+k,s*(D*.5+.495),z+2.347),.053,'Metal','e1ded8',9)
        # Skylight rims, forward antenna rails, liferaft capsules and tyre fenders.
        for s in (-1,1):
            for u in (.076,.19,.354,.59,.688,.837):
                X,Y,Z=plan(u,s*1.019,1.039)
                def ring(a):return (X+.289*cos(a),Y,Z+.289*sin(a))
                for u0,u1 in pairs(np.linspace(0,2*pi,15)):
                    m.tube(ring(u0),ring(u1),.105,'Matte','181d21',8,caps=False)
                m.tube(ring(pi*.5),(X,Y-.239*s,Z+.875),.032,'WeatherSteel','bba895',7)
            for j in range(3):
                x=decks[2][2]-decks[2][1]*.5+1.282+j*1.785
                m.tube((x-.582,s*2.236,9.767),(x+.582,s*2.236,9.767),.231,'Paint','bdc3bf',12)
                for h in (-.277,.277):
                    m.tube((x+h-.04,s*2.236,9.767),(x+h+.04,s*2.236,9.767),.244,'Enamel','7b4a2c',10)
        m.box((4.487,0,9.984),(9.986,1.03,1.216),'Metal','282129',bevel=.074)
        for s in [-1,1]:
            text(m,(4.487,s*.588,10.054),'嘉陵夜游' if not i else '山城水巴',1.35,'ff402a' if not i else 'edfaff',0,angle=180 if s>0 else 0,width=7.7)
            text(m,(-16.64,s*4.391,.995),'雾江'+str(i+1)+'号',.458,'d4e8ec',2,angle=180 if s>0 else 0,width=2.384,mat='Print')
            m.orb((7.083,s*2.75,9.875),.131,'Strip','8ed256' if s>0 else 'ff391e',12,6)
        for x in (-1.816,-3.105):
            m.tube((x,0.,9.166),(x,0.,11.192),.422,'Metal',band,16)
            m.tube((x,0.,10.973),(x,0.,11.592),.461,'Metal','333435',16)
        m.tube((.34,0,10.),(.34,0.,12.256),.08,'Metal','aaaca7',10,.054)
        m.box((.35,0,11.823),(1.833,.273,.157),'Enamel','dfe2d7')
        m.orb((.34,0.,12.319),.16,'Strip','ff463b')
        if i==0:
            w.place(m,(114.,-154.71,-19.529),yaw=182.)
        elif i==1:
            for point,angle,size in [((-5.26,-103.743,-19.54),189.06,.912),((-172.41,-129.88,-19.53),8.7,.782)]:
                w.place(m,point,yaw=angle,scale=size)
        else:
            w.place(m,(-82.3,-118.65,-19.57),yaw=8.74,scale=.957)
        w.freeze(m)

def wharf(w):
    bridge(w);quay_access(w);pontoon(w);promenade(w);ferry(w)
    w.cams.extend([
        dict(id='Qian',loc=[53.,-27.144,1.636],aim=[196.,-146.,32.],hfov=74.),
        dict(id='Ship',loc=[-19.46,-82.948,-14.717],aim=[-2.456,-99.737,-14.366],hfov=72.11),
        dict(id='Piers',loc=[-64.88,-166.2,4.672],aim=[4.61,-47.33,-4.16],hfov=65.),
        dict(id='Balcony',loc=[-14.58,-94.735,-15.464],aim=[115.,17.2,24.03],hfov=67.54),
        dict(id='Mouth',loc=[-1.56,-24.08,2.197],aim=[-9.173,-37.99,-3.682],hfov=72.3)])

