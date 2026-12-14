"""The views along the west road and over the water. D21, D22, D10, J07, G08.
The top of the graded DEM anchors the scans. No ground mesh replaces the river."""
from streets import *
from scipy.ndimage import map_coordinates
import random
from shapely.geometry import Point
from shapely import STRtree
def groundreader():
    terrain=np.fromfile(H/'HYC_play.r16',dtype='<u2').reshape(1009,1009).astype(float)/128.-256.
    def ground(x,y):
        X=min(1007.,max(0.,(x+530.)/1.25));Y=min(1007.,max(0.,(y+930.)/1.25))
        ix=int(X);iy=int(Y)
        p=terrain[iy:iy+2,ix:ix+2]
        return float(lerp(lerp(p[0,0],p[0,1],X-ix),lerp(p[1,0],p[1,1],X-ix),Y-iy))
    return ground

def trim_covers(groups):
    from scipy.spatial import cKDTree
    # The twin bores are composed of two decks plus a manufactured roof.
    # The excavated DEM under the roof is not the top of the planted berm.
    way=np.vstack([INBOUND,OUTBOUND])
    spatial=cKDTree(way[:,:2])
    total=0
    for row in groups:
        if not row['name'].startswith('FarCrown_'):continue
        positions=np.array(row['instances'])
        d,j=spatial.query(positions[:,:2])
        radius=3.95+np.maximum(positions[:,6],positions[:,7])*3.42
        bad=(d<radius)&(positions[:,2]<way[j,2]+6.16)
        total+=int(sum(bad))
        row['instances']=[p for p,flag in zip(row['instances'],bad) if not flag]
    print('Clipped crowns below cutting roof',total,flush=True)
def distant_ground(w,elev,rows):
    # Distant instanced crowns use the same three scanned tree shapes as the
    # apron. Keep them planted at the street's side of the retaining wall.
    from vista import shapes
    e=groundreader()
    def ground(x,y):
        return e(x,y) if -530<=x<=730 and -930<=y<=330 else elev(x,y)
    rng=random.Random(54897)
    limits=STRtree([r['foot'].buffer(1.7) for r in rows if r['x']<-264 or r['y']<-477])
    def cluster(x,y,h):
        z=ground(x,y)
        if z< -12.45 or len(limits.query(Point(x,y),predicate='intersects')):return 0
        if -349.<x<-295. and y<back(x)+6.312:return 0
        w.place(rng.choice(['FarCrown_tree','FarCrown_fiddle','FarCrown_plane']),(x,y,z-h*.56),rng.uniform(-180,180),(h,h,h*rng.uniform(.82,1.31)))
        return 1
    k=0
    for j in range(34):
        for i in range(80):
            x=-315.-6.786*i+rng.uniform(-3.23,3.23)
            y=-83.21+.337*(x+315.)+j*5.681+rng.uniform(-2.47,2.47)
            if y>97.413 or x>-350.88 and y>25.:continue
            # Avoid the road, trail and the two approaches behind the tunnel portals.
            if -515.<x and y>26.031:continue
            if rng.random()<.319:continue
            h=rng.uniform(1.037,2.174)
            if x>-361:h*=.784
            if x>-447 and y<-34.:continue
            if (i+j)%7==1:h*=1.21
            k+=cluster(x,y,h)
    # The western cutting is viewed almost along its slope. Position
    # low opaque crown clusters under the individual scans. This keeps
    # the mass of undergrowth where the thin leaves become subpixel.
    # Stay outside every mapped building and behind the road ends.
    for a,b,c,d,step in [(-463.,-355.,-124.,-36.,3.027),(-447.,-338.,-36.,22.,4.013),(-387.,-235.,25.,89.,4.477)]:
        for j,y0 in enumerate(np.arange(c,d,step)):
            for i,x0 in enumerate(np.arange(a,b,step)):
                x=x0+rng.uniform(-.49,.49)*step
                y=y0+rng.uniform(-.47,.47)*step
                z=ground(x,y)
                if z<2.66 or (x>-351. and y<9.+(x+364.)*.216):continue
                if x>-370. and y<0. and y>back(x)-1.922 and x>-353.:continue
                if x>-345. and y>24 and z<11.848:continue
                if x>-344. and -11.688<y<30.863:continue
                if -295.<x<-258. and y>28. and y<41.2:continue
                if 2.<z<8.23 and x>-368. and y<-100.:continue
                if rng.random()<.123:continue
                size=rng.uniform(.781,1.629)*step*.321
                if (i+3*j)%8==3:size*=1.38
                k+=cluster(x,y,size)
    # Layers of the riverbank landscaping in front of the glass theatre.
    # Use its OSM ring, the near river edge from the DEM and the shore path.
    theatre=shapes['486221629'][0]
    path=[shapes[k][0] for k in ['176512377','819801616']]
    for j in range(25):
        for i in range(83):
            x=263.+i*5.93+rng.uniform(-2.,2.)
            y=-503.-j*6.13+.204*(x-531.)+rng.uniform(-2.9,2.9)
            p=Point(x,y)
            if theatre.distance(p)<11.3 or min(g.distance(p) for g in path)<6.06:continue
            if rng.random()<.314:continue
            if ground(x,y)<-13.75:continue
            h=rng.uniform(.78,1.47)
            k+=cluster(x,y,h)
    m=w.mesh('Bank_Theatre_Terraces','Vista',origin=(548.,-631.,5.),shadow=False,gi=False,cull=1930.)
    # Light the supporting edge independently. The podium reaches below the
    # seasonal minimum waterline even on the outside corner of the theatre.
    ring=list(theatre.buffer(7.14,join_style=2).exterior.coords)
    for a,b in pairs(ring):
        length=hypot(b[0]-a[0],b[1]-a[1])
        if length<.06:continue
        for z,height,th,c in [(13.011,1.73,1.274,'716966'),(7.67,1.16,.733,'867756'),(2.28,.43,.825,'695c52')]:
            m.beam((*a,z),(*b,z),th,'Concrete',c,height)
        m.quad((*a,-25.),(*b,-25.),(*b,15.24),(*a,15.24),'Cliff','8a877f')
        for z in (4.81,11.87,13.87):
            m.beam((*a,z),(*b,z),1.398,'VistaLine',tone('ffd090' if z<13. else 'f2ca8d',1.,88),.182)
        for d in np.arange(.03,length,4.98):
            x,y=(np.asarray(a)+(np.asarray(b)-np.asarray(a))*(d/length)).tolist()
            m.box((x,y,8.61),(.931,.931,11.12),'Concrete','726c69')
            m.orb((x,y,13.962),.37,'Lamps',tone('ffdc9f',1.,162),6,4)
    # Small lines of recessed lamps pick out the real river terrace. No
    # artificial continuous stripe is drawn over the water.
    last=None
    for i,x in enumerate(np.arange(247.2,721.,3.36)):
        Y=np.arange(-462.,-782.,-2.)
        anchor=next((y for y in Y if ground(x,y)>-9.8),None)
        if anchor is None:continue
        y=anchor-3.972
        z=ground(x,y)
        if z<-13.4 or z>8.41:continue
        a=(x,y,z+.524)
        if last is not None and mathdist(a,last)<11.84:
            m.beam(last,a,2.873,'Stone','b3a990',.719)
            if i%12 in (2,3,4,6,7,8):
                m.beam(add(last,(0.,1.244,.448)),add(a,(0.,1.244,.448)),.316,'VistaLine',tone('d6d5c1',1.,110),.199)
            if i%4==1:
                m.tube(a,add(a,(0,0,4.292)),.119,'Metal','59574a',7)
                m.orb(add(a,(0,.48,4.294)),(.439,.571,.283),'Lamps',tone('fff3c9',1.,187),8,5)
        last=a
    w.freeze(m)
    trim_covers(w.groups.values())
    print('Additional crowns, both banks',k,flush=True)

def west_ground(w,K):
    e=groundreader();r=random.Random(91474)
    m=w.mesh('Bank_West_Stone','Public',origin=(-312.,-41.,3.974),gi=True,cull=669.)
    # Stone back edge of the pavement against the sloping bank; the two-lane
    # top surface, passing space and all lamp-post positions stay unchanged.
    for i,(a,b) in enumerate(pairs(fseq(-345.241,-286.636,2.81))):
        x=(a+b)*.5;y=back(x)+.296;z=walk_top(x,y)-.094
        F=Frame((x,y,z),yaw_at(back,x))
        l=mathdist((a,back(a),0),(b,back(b),0))
        height=1.625+.55*fade(-x,288.,297.)+1.793*fade(-x,296.,331.)
        F.box(m,(0,.407,.5*height-.174),(l+.088,.973,height+.544),'Stone','ac9881',bevel=.027)
        F.box(m,(0,.353,height+.084),(l+.115,1.177,.226),'Limestone','c0ad98',bevel=.044)
        F.box(m,(0,.026,.261),(l+.153,.528,.627),'Moss','988b74',bevel=.044)
        F.box(m,(l*.5,-.036,height*.49),(.267,.396,height+.187),'Stone','978872',bevel=.022)
        w.collide(F.pt(0,.418,.5*height),(l+.084,.891,height+.331),F.angle)
        for j in range(4):
            u=(j-1.5)*l*.25
            if (j+2*i)%5:
                w.place('Creeper_%d'%r.randrange(3),F.pt(u,-.179,height+.076),yaw=F.angle+r.uniform(-13,14),scale=r.uniform(.684,1.533))
            q=F.pt(u,.626,0.)
            K.place('bush_1',(q[0],q[1],height+z-.223),r.uniform(-175,175),r.uniform(1.016,2.259))
        if i%3==1:
            F.box(m,(.574,-.247,height-.426),(.647,.354,.189),'Oxide','45433a',bevel=.016)
            F.box(m,(.574,-.273,height-.523),(.532,.276,.021),'Strip',tone('f7e3b7',.91,144))
            w.light(F.pt(.574,-.274,height-.579),'ffe4c0',348,5.36,F.pt(.571,-1.098,.067),outer=59,inner=27,source=.152,group='Lane')
        for j in range(3):
            X,Y=F.pt(r.uniform(-1.28,1.28),r.uniform(2.1,12.949),0.)[:2]
            U=max(z+height-.348,e(X,Y)-.454)
            size=r.uniform(.937,1.556)
            key='tree' if (j+i)%4 else 'plane'
            if j==2 and i%2:key='bush_1';size*=1.55
            K.place(key,(X,Y,U),r.uniform(-175,175),size)
    # The final roadway has a controlled end; soften the transition beyond
    # it on the real descending shore and leave enough clearance on the south side.
    for j in range(19):
        for i in range(22):
            x=-353.17-4.284*i+r.uniform(-2.04,2.04)
            y=-51.58+.318*(x+355.)-3.168*j+r.uniform(-1.844,1.844)
            z=e(x,y)
            if z<-14.98 or x<-386. and y>-85.:continue
            if x>-363. and j<8:continue
            if i%3==1 and j%2 or (i+3*j)%11==1:continue
            if (i*3+j)%4==0:
                size=r.uniform(1.131,2.423)
                K.place('bush_1',(x,y,z-.464),r.uniform(-180,180),size)
            else:
                key=r.choice(['plane','tree','tree','fiddle'])
                size=r.uniform(.918,1.788)*(1. if z>2.4 else .756)
                K.place(key,(x,y,z-.457*size),r.uniform(-180,180),size)
    # Staggered planted flanks of the mapped twin cuttings. Keep a gap of
    # over three metres to each driving centre line and a clear walking lane.
    for p in [(-282.993,-25.117),(-281.217,-19.818),(-284.348,-13.917),(-287.071,-16.443),
              (-288.623,-25.919),(-289.582,-31.007),(-291.44,-23.4),(-293.212,-26.179)]:
        a,b=p
        K.place('tree' if r.random()<.717 else 'plane',(a,b,max(1.087,e(a,b)-.665)),r.uniform(-162,178),r.uniform(1.33,1.769))
        for j in range(4):
            x=a+r.uniform(-2.,1.61);y=b+r.uniform(-2.1,2.91)
            K.place('bush_1',(x,y,max(1.106,e(x,y)-.376)),r.uniform(-173.,178.),r.uniform(1.324,2.012))
    # Plant the wedge between the two diverging entries. The existing
    # divider is stone-backed along its full height instead of two fins.
    rows=[]
    for y in np.linspace(-31.377,-19.281,9):
        def line(A,width):
            B=A[:24] if A[0,1]<0. else A[-24:]
            if B[0,1]>B[-1,1]:B=B[::-1]
            B=B[B[:,1]<0.]
            return float(np.interp(y,B[:,1],B[:,0]))+width
        a=line(INBOUND,3.271);b=line(OUTBOUND,-4.311)
        if b-a<.39:break
        rows.append((a,b,y))
    for i,(a,b,y) in enumerate(rows):
        x=(a+b)*.5;z=6.11+.0134*(y+31.)
        if i:
            A,B,Y=rows[i-1]
            m.quad((A,Y,z-.031),(B,Y,z-.031),(b,y,z),(a,y,z),'Understory','958251',front=UP)
        else:
            F=Frame((x,y,z))
            F.box(m,(0,.15,-2.612),(b-a,.366,5.213),'Stone','b0ab91',bevel=.073)
            F.box(m,(0,.15,.156),(b-a+.081,.411,.212),'Stone','d5c4a8',bevel=.038)
            w.collide(F.pt(0,.15,-2.331),(b-a,.357,4.77))
            if b-a>2.23:plaque(m,F.pt(0,-.195,-2.036),min(b-a-.276,4.12),.872,'洪崖洞地下道',2,F.angle,'1d4c44','d8fff7')
            for k in range(max(1,int((b-a)/.58))):
                w.place('Creeper_%d'%r.randrange(3),F.pt(-(b-a)*.435+.57*k,-.082,.083),yaw=r.uniform(-9.,7.),scale=r.uniform(.39,.728))
        for j in range(max(1,round((b-a)/1.081))):
            u=lerp(a+.23,b-.23,(j+.5)/max(1,round((b-a)/1.081)))
            K.place('bush_1',(u,y+.091,z-.116),r.uniform(-180,180),r.uniform(.775,1.295))
    for pts in (INBOUND,OUTBOUND[::-1]):
        dist=distlist(pts)
        i=np.where(dist>=11.8)[0][0]
        d=pts[i+1]-pts[i]
        F=Frame(tuple(pts[i]),degrees(atan2(d[1],d[0])))
        b=2.26+.452*(1.-fade(dist[i],2,32))
        for s in (-1,1):
            v=s*(b+.251)
            F.box(m,(.042,v,2.435),(.534,.631,5.27),'Limestone','c7b795',bevel=.065)
            for k in range(7):
                F.box(m,(-.241,v,.331+.25*k),(.051,.591,.244),'Paint','dfb133' if k%2 else '302d24',bevel=.003)
            for k in range(6):
                F.box(m,(-.238,v,2.361+k*.463),(.043,.511,.046),'Metal','65452f')
            F.tube(m,(-.268,v,4.533),(-.309,v,4.533),.136,'Lamps','ffbc52',11)
            F.tube(m,(0,v,4.935),(0,v,6.046),.043,'Metal','685946',8)
        # Full width surface from the outer road to the first wall segment
        for j in range(max(1,i-4),i+1):
            a=pts[j-1];b0=pts[j];v=b0-a;v=v/np.linalg.norm(v)
            side=np.asarray([-v[1],v[0],0.])
            def qp(p,sign):
                x,y,z=p+side*2.73*sign
                return (x,y,max(z+.023,low(x)+.071))
            if j>i-3:
                surf(m,qp(a,1),qp(a,-1),qp(b0,-1),qp(b0,1),'Asphalt','d8d4ca')
    w.freeze(m)

