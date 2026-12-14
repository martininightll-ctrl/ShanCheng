"""Street section and traffic furniture for the stepped road network.
All road dimensions in metres. Kerb-to-kerb lines are tied to the centreline functions in routes.py."""
from routes import *
from lettering import letters,text,plaque

def surf(m,a,b,c,d,mat,tint,uv=None):
    m.quad(a,b,c,d,mat,tint,uv=uv,front=UP)
def vertical(m,a,b,t,mat,c,normal=OUT):
    m.quad(a,b,add(b,(0,0,-t)),add(a,(0,0,-t)),mat,c,front=normal)
def ribbon(m,A,B,mat,tint,texture_offset=0.,ts=None):
    if len(A)!=len(B):raise ValueError('paired strips')
    scale=m.world.mats[mat]['size']
    first=np.array(A);second=np.array(B)
    d=distlist((first+second)*.5) if ts is None else np.asarray(ts)
    widths=np.linalg.norm(first-second,axis=1)
    for i in range(len(A)-1):
        u0=d[i]/scale+texture_offset;u1=d[i+1]/scale+texture_offset
        uv=[(u0,0),(u1,0),(u1,widths[i+1]/scale),(u0,widths[i]/scale)]
        surf(m,A[i],A[i+1],B[i+1],B[i],mat,tint,uv=uv)
def mark(m,a,b,width=.13,color='eeeeea',mat='Paint',lift=.012):
    line=unit(a,b);side=mul(norm(cross(UP,line)),width*.5)
    base=add(a,(0,0,lift));end=add(b,(0,0,lift))
    surf(m,sub(base,side),sub(end,side),add(end,side),add(base,side),mat,color)
def guard(m,a,b,height=.77,salt=0,white=False,collide=True,reflect=True):
    w=m.world;L=mathdist(a,b)
    yaw=degrees(atan2(b[1]-a[1],b[0]-a[0]))
    q='eee7d4' if white else '979697'
    kind='Paint' if white else 'Metal'
    for dh in (.35,.59,height):
        lo=add(a,(0,0,dh));hi=add(b,(0,0,dh))
        m.beam(lo,hi,.087,kind,q,.079 if dh>=height else .062,omit='LR')
    if collide:w.collide(add(mix(a,b,.5),(0,0,height*.441)),(L+.063,.122,height*.939),yaw,degrees(atan2(b[2]-a[2],L)))
    n=max(1,round(L/(2.04 if white else 2.6)))
    for j in range(n):
        p=mix(a,b,j/n)
        m.box(add(p,(0,0,height*.5)),(.107,.112,height+.106),kind,q,rot=yaw)
        m.box(add(p,(0,0,.073)),(.188,.157,.136),'Metal','4e4e4c',rot=yaw)
        if reflect and (j+salt)%2==0:
            m.box(add(p,(0,0,height+.042)),(.061,.145,.129),'Trace',tone('ffa326',1,55),rot=yaw)
        if white:
            div=max(2,round(L/n/.143))
            for z in range(1,div):
                pp=add(mix(a,b,(j+z/div)/n),(0,0,(height+.154)*.5))
                m.box(pp,(.025,.022,height-.15),kind,q,rot=yaw,omit='TD')
    if white:m.beam(add(a,(0,0,.161)),add(b,(0,0,.161)),.061,'Paint',q,.046)
def parapet(m,a,b,h=.756,solid=True,accent=True,tint='b5b2a4',profile=True):
    w=m.world;L=mathdist(a,b)
    if L<.06:return
    yaw=degrees(atan2(b[1]-a[1],b[0]-a[0]))
    for z,wdt,t,mat in [(.13,.466,.262,'Concrete'),(.417,.281,.366,'Concrete'),(.623,.245,.131,'Concrete')]:
        m.beam(add(a,(0,0,z)),add(b,(0,0,z)),wdt,mat,tint,t,omit='LR')
    m.beam(add(a,(0,0,h)),add(b,(0,0,h)),.098,'Metal','797469',.092,omit='LR')
    for k in range(max(1,round(L/2.1))):
        p=mix(a,b,k/max(1,round(L/2.1)))
        m.box(add(p,(0,0,.687)),(.099,.102,.267),'Metal','85827e',rot=yaw)
        if accent:m.box(add(p,(0,0,.45)),(.11,.297,.159),'Trace',tone('ff9421',1,91),rot=yaw)
    if solid:w.collide(add(mix(a,b,.5),(0,0,h*.46)),(L+.06,.366,h*.989),yaw,degrees(atan2(b[2]-a[2],L)))
def hardware(w):
    m=w.mesh('QuayLight','StreetItems',auto=False,cull=410)
    # Paired outreach luminaires and a sealed access hatch at the foot
    for z,r,t,r2,mat,c in [(0,.275,.151,.275,'Metal','343335'),(.15,.241,.347,.187,'Metal','605e5a'),(.497,.184,1.196,.145,'Metal','535456'),(1.677,.122,7.93,.069,'Metal','6b6b68'),(9.544,.091,.191,.078,'Metal','bbb6ab')]:
        m.tube((0,0,z),(0,0,z+t),r,mat,c,20,r2)
    for z in [.585,1.613,4.658,6.824,8.704,9.392]:
        rr=.192 if z<1.67 else .13 if z<6 else .103
        m.tube((0,0,z),(0,0,z+.041),rr,'Bronze','72644e',16)
    m.box((0,-.152,1.126),(.182,.041,.489),'Metal','685f51',bevel=.016)
    for x in [-.061,.061]:
        for z in [.954,1.307]:m.orb((x,-.17,z),.013,'Metal','989a95',8,5)
    m.tube((0,0,8.862),(0,-3.58,9.441),.074,'Metal','959790',10,.063)
    m.tube((0,0,8.23),(0,-2.134,9.217),.039,'Metal','787976',10,.034)
    m.box((0,-3.326,9.408),(.448,1.323,.139),'Metal','777879',bevel=.044)
    m.box((0,-3.47,9.314),(.32,.954,.078),'Lamps','fff2d2',bevel=.018)
    for y in (-3.78,-3.64,-3.51,-3.38,-3.25,-3.12):
        m.box((0,y,9.472),(.327,.029,.048),'Metal','48494a')
    m.tube((0,0,6.67),(0,1.893,7.043),.057,'Metal','898680',10,.044)
    m.box((0,1.851,7.017),(.329,.882,.092),'Metal','756f68',bevel=.032)
    m.box((0,1.94,6.951),(.251,.61,.055),'Lamps','ffdc9b')
    w.freeze(m)
    m=w.mesh('BlueMedian','StreetItems',auto=False,nanite=True,cull=164,gi=False)
    # Street furniture and mounting weights
    m.box((0,0,.059),(.275,.316,.116),'Enamel','203853',bevel=.023)
    m.box((0,0,.147),(.143,.138,.176),'Paint','ebedef',bevel=.022)
    m.tube((0,0,.198),(0,0,.956),.049,'Paint','f2f5f3',12)
    for z in (.257,.677,.88):m.tube((0,0,z),(0,0,z+.069),.051,'Enamel','213e63',12)
    m.orb((0,0,.953),.061,'Bronze','d5caa4',12,7)
    w.freeze(m)
    m=w.mesh('DrainGrille','StreetItems',auto=False,gi=False,cull=91,shadow=False)
    m.box((0,0,.003),(.84,.385,.006),'Metal','272424',bevel=.002)
    for i in range(18):
        m.box(((i-8.5)*.045,0,.009),(.018,.335,.008),'WeatherSteel','726953',bevel=.002)
    for s in (-1,1):
        m.box((0,s*.172,.011),(.811,.026,.01),'Metal','51483b')
    w.freeze(m)
    m=w.mesh('Manhole','StreetItems',auto=False,cull=75.,gi=False,shadow=False)
    for i,r in enumerate([.389,.366,.341,.322,.296,.268,.203,.151,.088]):
        m.tube((0,0,.002+i*.001),(0,0,.007+i*.001),r,'WeatherSteel','4f473c' if i%2 else '938e7f',36)
    for i,(c,s) in enumerate(circle(24)[:-1]):
        m.box((c*.234,s*.234,.016),(.05,.035,.009),'WeatherSteel','989083',rot=15*i+14)
    m.box((0,0,.016),(.157,.091,.01),'WeatherSteel','544c42',bevel=.003)
    w.freeze(m)
    m=w.mesh('Bollard','StreetItems',auto=False,cull=171,gi=False)
    m.tube((0,0,0),(0,0,.088),.139,'Metal','4b4642',16,.136)
    m.tube((0,0,.067),(0,0,.623),.101,'Metal','a99c84',20,.084)
    m.orb((0,0,.625),(.082,.082,.043),'Metal','b1aaa1',16,8)
    for z in (.457,.548):
        m.tube((0,0,z),(0,0,z+.049),.094,'Trace',tone('e38829',1.,56),18)
    w.freeze(m)
    m=w.mesh('Cone','StreetItems',auto=False,cull=181,gi=False)
    m.box((0,0,.033),(.362,.362,.068),'Matte','221e1b',bevel=.021)
    for a,b,code in [(0,.18,'c8451a'),(.18,.276,'fbf3cd'),(.276,.416,'cc481b'),(.416,.549,'eadcc1'),(.549,.665,'ca4115')]:
        m.tube((0,0,a+.067),(0,0,b+.067),.146-.167*a,'Enamel',code,14,.146-.167*b)
    m.tube((0,0,.721),(0,0,.736),.023,'Metal','231e1d',12)
    w.freeze(m)
    m=w.mesh('RoadArrow','StreetItems',auto=False,cull=182,gi=False,shadow=False,nanite=False)
    for s in [-1,1]:
        m.tri((2.22,0,.017),(.26,s*.781,.017),(.838,0,.017),'Paint','deddd1',front=UP)
    surf(m,(-2.23,-.197,.017),(1.32,-.197,.017),(1.32,.197,.017),(-2.23,.197,.017),'Paint','e9e5da')
    w.freeze(m)
    m=w.mesh('SpeedSign','StreetItems',auto=False,gi=False,cull=161.)
    m.tube((0,0,0),(0,0,3.447),.048,'Metal','acac9d',14)
    for i,(r,mat,tint) in enumerate([(.448,'Metal','747571'),(.441,'Enamel','ca2018'),(.367,'Paint','f1ebe0')]):
        m.tube((0,-.062-.023*i,3.009),(0,-.094-.023*i,3.009),r,mat,tint,48)
    text(m,(0,-.162,3.009),'40',.532,'282521',2,width=.642,mat='Print')
    w.freeze(m)

def place_pole(w,pos,yaw,i,beacons=True):
    # A lower deck pole would pass through the upper car lane on the east ramp.
    if 406.0<pos[0]<407.5 and 10.61<pos[1]<12.26 and pos[2]<3.:return
    w.place('QuayLight',pos,yaw=yaw)
    w.collide(add(pos,(0,0,.986)),(.284,.294,1.956),yaw)
    F=Frame(pos,yaw)
    cool=['ffe3b7','ffe9c5','ffe9d1','ffebce','ffe9bc','edeeff'][i%6]
    w.light(F.pt(0,-3.45,9.261),cool,8210,17.45,F.pt(.16,-4.64,.13),outer=62,inner=22,source=.193,group='Street')
    if beacons:
        w.light(F.pt(0,1.924,6.871),'ffd69d',2614,11.3,F.pt(-.68,2.74,.07),outer=58,inner=16,source=.118,group='Walk')
def roadpieces(w):
    xs=fseq(WEST,EAST,2.)
    det=w.mesh('Jialing_traffic','Roads',origin=(0,-20.,0),nanite=False,collision=False,gi=False)
    road=w.mesh('Jialing_roadbed','Roads',origin=(0,-20.,0),nanite=False,collision=True)
    sidewalk=w.mesh('Quay_paving','Roads',origin=(.0,-20,0),nanite=False,collision=True)
    abut=w.mesh('Riverside_approach','Roads',origin=(0.,-20.,-1.5))
    # Separate mesh sections. The deck itself is continuous across all four carriageway strips.
    Y=[lambda x:outer(x),lambda x:y1(x),lambda x:med(x),lambda x:y0(x),lambda x:inner(x)]
    P=[[(x,q(x),low(x)) for x in xs] for q in Y]
    D=distlist(np.array(P[2]))
    for i in range(4):ribbon(road,P[i],P[i+1],'Asphalt',['e6e0d8','f8f5ec','e7e3da','eeece4'][i],i*.421,D)
    for n,func in enumerate([y0,y1]):
        for i,x in enumerate(fseq(WEST+3.,EAST-7.,8.65)):
            mark(det,(x,func(x),low(x)),(x+3.47,func(x+3.47),low(x+3.47)),.139,'e9e4d6')
            if i%8==2:
                for sign in (-1,1):
                    w.place('RoadArrow',(x,func(x)+1.7*sign,low(x)),yaw=yaw_at(func,x)+n*180)
            if i%4==0:
                w.place('Manhole',(x,func(x)+1.77,low(x)+.006),yaw=yaw_at(func,x)+i*23)
    for side,inside,fromx,tox in [(1,inner,WEST,186.75),(-1,outer,WEST,205.)]:
        for aa,bb in [(fromx,tox),(264,EAST)]:
            X=fseq(aa,bb,2.76)
            for a,b in pairs(X):
                if side>0 and -289<a<-247:continue
                v0=(a,inside(a),low(a));v1=(b,inside(b),low(b))
                vertical(sidewalk,add(v0,(0,0,.175)),add(v1,(0,0,.175)),.19,'Limestone','c9bca7',(0,-side,0))
                u0=(a,inside(a)-.276*side,low(a));u1=(b,inside(b)-.276*side,low(b))
                mark(det,u0,u1,.106,'f0efdd')
                # Individual cap stones and the expansion gap between them
                for j in range(3):
                    b0=mix(v0,v1,(j+.008)/3);b1=mix(v0,v1,(j+.978)/3)
                    d=(0,.11*side,.106)
                    det.beam(add(b0,d),add(b1,d),.213,'Pavement','fcf6dc',.161,omit='D')
        for x in fseq(WEST+9,174,12.44):
            if side>0 and -291<x<-245:continue
            w.place('DrainGrille',(x,inside(x)-side*.56,low(x)),yaw=yaw_at(inside,x))
    # The front apron and the broad observation pavement taper into the bridge junction.
    P0=fseq(WEST,186.75,1.92)
    P1=sorted(set(P0+[177.,179.,183.,186.,-286.,-281.,-279.,-270.,-261.,-253.,-241.]))
    for a,b in pairs(P1):
        def points(x):
            A=inner(x);B=back(x)
            A1=min(B-.027,max(A+.033,-2.627))
            return [(x,A,kerb(x)),(x,A1,walk_top(x,A1)),(x,B,walk_top(x,B))]
        if -288<(a+b)*.5<-244:continue
        U,V=points(a),points(b)
        for j in (0,1):
            corners=[U[j],V[j],V[j+1],U[j+1]]
            uv=[(p[0]/2.43,p[1]/2.43) for p in corners]
            surf(sidewalk,*corners,'Limestone','ded4bf',uv)
        vertical(abut,U[2],V[2],1.46,'Concrete','c1b59a',(0,1,0))
    P2=fseq(WEST,205.,1.94)
    def edge(x):return towpath(x)
    ribbon(sidewalk,[(x,edge(x),kerb(x)) for x in P2],[(x,outer(x),kerb(x)) for x in P2],'Pavement','b6afa2')
    for a,b in pairs(P2):
        u=(a,edge(a),kerb(a));v=(b,edge(b),kerb(b))
        vertical(abut,u,v,1.46,'Concrete','f1d4ad')
        if a<205:
            A0=(a,outer(a)-1.167,kerb(a));A1=(b,outer(b)-1.167,kerb(b))
            mark(det,A0,A1,.258,'d7a553','Pavement',.006)
        if a> -168:
            glow_line(det,add(u,(0,-.084,-.426)),add(v,(0,-.084,-.426)),.081,132,'bef1ff','Lamps')
            det.beam(add(u,(0,-.02,-.607)),add(v,(0,-.02,-.607)),.128,'Metal','909796',.14,omit='LR')
    for a,b in pairs(xs):
        leftA=(a,outer(a),low(a)-.036);leftB=(b,outer(b),low(b)-.036)
        rightA=(a,inner(a),low(a)-.036);rightB=(b,inner(b),low(b)-.036)
        for q,r,s in [(leftA,leftB,-1),(rightA,rightB,1)]:
            vertical(abut,q,r,1.393,'Concrete','ada491',(0,s,0))
        abut.quad(*[add(p,(0,0,-1.32)) for p in [leftA,leftB,rightB,rightA]],'Concrete','96846b',front=(0,0,-1))
        for side in [-.152,.152]:
            u0=(a,med(a)+side,low(a));v0=(b,med(b)+side,low(b))
            mark(det,u0,v0,.109,'e3a639')
    rail_knots=sorted(set(fseq(WEST+2.,205.,6.21)+[-6.45,-2.075]))
    for a,b in pairs(rail_knots):
        if -6.45<.5*(a+b)<-2.075:continue
        # Openings and temporary turnarounds are deliberately kept free of physical obstructions
        handrail(abut,(a,towpath(a)+.21,kerb(a)),(b,towpath(b)+.21,kerb(b)),h=1.174,spacing=1.76,kind='quay')
    for a,b in pairs(fseq(WEST+1.,EAST-.15,4.23)):
        if -326<a<-282 or 157<a<179 or 89<a<104 or -62<a<-45 or 265<a<296:continue
        u=(a,med(a),low(a));v=(b,med(b),low(b))
        guard(det,u,v,.916,0,True)
        for f in [0,.5]:w.place('BlueMedian',mix(u,v,f),yaw=yaw_at(med,a))
    for a,b in pairs(fseq(-212.,175.6,6.45)):
        if -9<a<13 or 88<a<125 or 152<a<170:continue
        if -183<a<-152 and a<-166:continue
        c=(a,outer(a)-.39,kerb(a));d=(b,outer(b)-.39,kerb(b))
        guard(det,c,d,.879,white=False,reflect=False)
    # Two marked crossings at the principal pedestrian entrances
    for x in (96.372,-53.81,165.635):
        H=inner(x)-outer(x)
        for k in range(max(1,int((H-.872)/.811))):
            y=outer(x)+.837+k*.811
            mark(det,(x-2.933,y,low(x-2.933)),(x+2.933,y,low(x+2.933)),.404,'ddd9cc')
        for j,F in enumerate([y0,y1]):
            X=x+([-5.69,5.65][j])
            mark(det,(X,F(X)-3.16,low(X)),(X,F(X)+3.16,low(X)),.324,'f0ede5')
    for i,x in enumerate(fseq(-322,173.,25.6)):
        if -288<x<-241:continue
        if abs(x-123.5)<.1:x=115.72
        place_pole(w,(x,inner(x)+.618,kerb(x)+.018),yaw_at(inner,x),i)
    for i,x in enumerate(fseq(-312.,183.,31.65)):
        # D14: no foreground mast in front of the central arch. Re-space the
        # estimated posts along the river side of the block, keeping both crossings lit.
        x-=6.73 if abs(x-121.125)<.1 else 2.86 if abs(x-152.063)<.16 or abs(x-90.19)<.15 else 0.
        place_pole(w,(x,outer(x)-.676,kerb(x)),yaw_at(outer,x)+180,i+2)
    for x in fseq(-23.42,175.78,2.711):
        if -10.648<x<-5.633 or 91.72<x<101.2 or 161<x<169 or abs(x-116.63)<1.27 or abs(x-33.13)<1.1:continue
        pos=(x,inner(x)+.787,walk_top(x,inner(x)+.787))
        w.place('Bollard',pos)
        w.collide(add(pos,(0,0,.347)),(.165,.166,.684))
    for x in [-312.,-199.,-17.41,147.6]:
        w.place('SpeedSign',(x,inner(x)+.661,kerb(x)),yaw=-90+yaw_at(inner,x))
    w.freeze(det);w.freeze(road);w.freeze(sidewalk);w.freeze(abut)


def road_patches(w):
    # At the western slip the kerb drops to the road. Keep a continuous apron between both mouths.
    m=w.mesh('West_access_road','Roads',origin=(-270.,-33.,.96),nanite=False,collision=True)
    X=fseq(-289.32,-242.64,1.8)
    ribbon(m,[(x,inner(x)-.346,low(x)+.016) for x in X],[(x,back(x)+.244,low(x)+.033) for x in X],'Asphalt','dcdbd6')
    w.freeze(m)
def ramp(w,tag,pts,half,high=False):
    D=distlist(pts);T=directions(pts)
    m=w.mesh(tag,'Roads',origin=tuple(np.mean(pts,axis=0)),nanite=False,collision=True)
    dec=w.mesh(tag+'_cast','Roads',origin=tuple(np.mean(pts,axis=0)))
    def point(i,d=0,h=0):
        x,y,z=pts[i]
        return float(x-T[i,1]*d),float(y+T[i,0]*d),float(z+h)
    def p(i,d,h=0.):return [point(k,d,h) for k in [i,i+1]]
    left=[point(i,-half) for i in range(len(pts))]
    right=[point(i,half) for i in range(len(pts))]
    ribbon(m,left,right,'Asphalt','ece8de',ts=D)
    for i in range(len(pts)-1):
        row=[left[i],left[i+1],right[i+1],right[i]]
        dec.quad(*[add(v,(0,0,-1.429)) for v in row],'Concrete','a49983',front=(0,0,-1))
        if int(D[i])%8<3:mark(dec,*p(i,0),.108,'e5e2d9')
        for s in (-1,1):
            vertical(dec,*p(i,half*s),1.46,'Concrete','bcb296',(0,s,0))
            if not high and (D[i]<48. or D[-1]-D[i]<49.):continue
            mark(dec,*p(i,(half-.433)*s),.102,'ede2c2')
        if not high and (D[i]<53 or D[-1]-D[i]<56):continue
        if i%2==0:
            j=min(len(pts)-1,i+2)
            for s in [-1,1]:
                if high and s==-1 and pts[i][0]<329:continue
                parapet(dec,point(i,s*(half-.113)),point(j,s*(half-.113)),accent=i%6==0)
        if i%11==3 and not high:
            w.place('RoadArrow',point(i,1.47),yaw=degrees(atan2(T[i,1],T[i,0])))
    for i in range(6 if high else 59,len(pts)-(5 if high else 47),15 if high else 22):
        P=point(i)
        if high:
            dist=np.linalg.norm(EASTWAY[:,:2]-pts[i,:2],axis=1).min()
            if dist<8.:continue
        yaw=degrees(atan2(T[i,1],T[i,0]))
        z=min(topo(P[0],P[1])-.62,-1.148)
        dec.tube((P[0],P[1],z),(P[0],P[1],P[2]-1.391),.776,'Concrete','c3b49e',16,.964)
        dec.box(add(P,(0,0,-1.943)),(1.92,5.884,1.17),'Concrete','e9dcc9',rot=yaw,bevel=.103)
        w.collide((P[0],P[1],(P[2]+z)*.5),(1.46,1.46,P[2]-z))
    for i in range(3 if high else 61,len(pts)-(2 if high else 52),16 if high else 26):
        yaw=degrees(atan2(T[i,1],T[i,0]))
        place_pole(w,point(i,half-.17,.724),yaw,i,False)
    if high:
        n=len(pts)
        yaw=degrees(atan2(T[-1,1],T[-1,0]))
        for i in range(9):
            w.place('Cone',point(n-9+(i%2),half*(i/4.2-1)),yaw=yaw)
        a,b=point(n-8,-half),point(n-8,half)
        parapet(dec,a,b)
        plaque(dec,point(n-8,0,1.344),4.285,.73,'前方施工  请绕行',2,yaw-90,'173c4b','ffe9b4')
    w.freeze(m);w.freeze(dec)
def zone_end(w,m,x,func,height,width,yaw=0):
    F=Frame((x,func(x),height(x)),yaw)
    parapet(m,F.pt(0,-width*.5,0),F.pt(0,width*.5,0))
    plaque(m,F.pt(.196,0,1.667),4.43,.614,'施工路段  请掉头',2,yaw+90,'315653','fed891')
    for k in (-1,1):F.tube(m,(0,k*1.636,.687),(0,k*1.636,1.89),.047,'Metal','898078',10)
    for i in range(max(5,round(width/.859))):
        y=(i/(max(5,round(width/.859))-1)-.5)*width
        F.place(w,'Cone',(1.247+abs(y)*.235,y,.005))
def bridges(w):
    road_patches(w)
    ramp(w,'East_return',EASTWAY,3.521)
    ramp(w,'High_in',N_HIGH,3.588,True)
    ramp(w,'High_out',S_HIGH,3.588,True)
    m=w.mesh('Junctions','Roads',origin=(0,-15,1.))
    for s,Y in [(1,inner),(-1,outer)]:
        for a,b in pairs(fseq(242.44 if s>0 else 249.37,315.2,4.39)):
            parapet(m,(a,Y(a)-s*.128,low(a)),(b,Y(b)-s*.128,low(b)))
    zone_end(w,m,-337.,med,low,16.22,yaw_at(med,-337.))
    w.freeze(m)

def overburden(w):
    cut,height,lowered=cover_bore()
    # Retain the original envelope above the road except at its two open portals.
    m=w.mesh('Tunnel_cover','Terrain',origin=(-255,99,32),collision=True,nanite=False)
    cells=np.argwhere(cut[:-1,:-1] | cut[1:,:-1] | cut[1:,1:] | cut[:-1,1:])
    for i,j in cells:
        x=-530+j*1.25;y=-930+i*1.25
        if y<25.191:continue
        pts=[]
        for u,v in [(0,0),(1,0),(1,1),(0,1)]:
            xx=x+1.25*u;yy=y+1.25*v
            z=float(height[i+v,j+u])
            if yy<61.:
                z=max(z,8.6+max(yy-25.,0)*.09)
            pts.append((xx,yy,z+.016))
        m.quad(*pts,'Moss','b7ad94',uv=[(q[0]/3.2,q[1]/3.2) for q in pts],front=UP)
    # Backing behind the portal lintel and over the open cutting
    a=(-329.,25.1,9.52);b=(-283.,25.1,9.52)
    w.freeze(m)
def tunnel(w,name,pts,back=False):
    D=distlist(pts);T=directions(pts)
    def now(i):return D[-1]-D[i] if back else D[i]
    def F(i):
        return Frame(tuple(pts[i]),degrees(atan2(T[i,1],T[i,0])))
    def width(i):
        a=now(i)
        if a<32:return 2.26+.452*(1.-fade(a,2,32))
        if a>D[-1]-99:return 2.261+2.152*fade(a,D[-1]-103,D[-1]-51)
        return 2.26
    def shared(i):return now(i)>D[-1]-112.2
    def p(i,sign,z=0,off=0):
        return F(i).pt(0,sign*(width(i)+off),z)
    def q(i,sign,z=0,off=0):
        # Open flared service bay in the last paired section
        if sign<0 and shared(i):
            return F(i).pt(0,-3.369,z+(.012 if back else 0))
        return p(i,sign,z,off)
    m=w.mesh(name,'Tunnel',origin=(-242.,79.,9.),nanite=False,collision=True)
    deco=w.mesh(name+'_details','Tunnel',origin=(-242.,79.,9.),gi=True)
    ribbon(m,[q(i,-1) for i in range(len(pts))],[q(i,1) for i in range(len(pts))],'Asphalt','eee9dc',ts=D)
    # Continuous gasket lines, perforated panels and luminaires; cambered walls clear both cars.
    for i in range(len(pts)-1):
        u=F(i);v=F(i+1)
        a,b=now(i),now(i+1)
        if min(a,b)<11.8:continue
        open_end=shared(i) or shared(i+1)
        for s in (-1,1):
            if s<0 and open_end:continue
            A=p(i,s);B=p(i+1,s)
            normal=mul(u.y,-s)
            for z0,z1,offset,mat,c in [(0,.34,-.109,'Concrete','b2aea3'),(.34,1.629,.0,'Tunnel','f4e9db'),(1.629,1.892,-.011,'Enamel','0e776f'),(1.892,3.02,.0,'Tunnel','edd9c1'),(3.02,4.978,.0,'Concrete','b6b094')]:
                uv=[(D[i]/3.,-z0/3.),(D[i+1]/3.,-z0/3.),(D[i+1]/3.,-z1/3.),(D[i]/3.,-z1/3.)]
                m.quad(p(i,s,z0,offset),p(i+1,s,z0,offset),p(i+1,s,z1,offset),p(i,s,z1,offset),mat,c,uv=uv,front=normal)
            deco.beam(p(i,s,.182,-.131),p(i+1,s,.182,-.131),.184,'Concrete','cbc1ac',.356,omit='LR')
            deco.beam(p(i,s,1.574,-.038),p(i+1,s,1.574,-.038),.054,'Trace',tone('9bd9d9',1.,38),.068,omit='LR')
            mark(deco,p(i,s,0,-.369),p(i+1,s,0,-.369),.112,'e9e3c9')
            if i%6==0:
                deco.box(p(i,s,.568,-.047),(.324,.053,.167),'Trace','eaa746',rot=u.angle)
            if min(a,b)<28.6:
                # A sided retaining wall and coping at the open throat. Full-height
                # material is on both faces so the approach never becomes a card.
                deco.beam(p(i,s,2.387,.26),p(i+1,s,2.387,.26),.502,'Moss','a9a486',5.093)
                deco.beam(p(i,s,4.972,.189),p(i+1,s,4.972,.189),.682,'Limestone','e3dfca',.174)
                deco.beam(p(i,s,5.428,.241),p(i+1,s,5.428,.241),.071,'Metal','a0a39b',.056)
                deco.beam(p(i,s,5.972,.241),p(i+1,s,5.972,.241),.074,'Metal','9d9d99',.067)
                deco.tube(p(i,s,4.942,.241),p(i,s,6.036,.241),.043,'Metal','737976',9)
                deco.beam(p(i,s,.551,.574),p(i+1,s,.551,.574),.578,'Concrete','a59b8d',1.444)
                if i%2:
                    deco.box(p(i,s,1.034,.868),(.391,.11,.222),'Trace',tone('ffb238',1.,149),rot=u.angle)
                    deco.box(p(i,s,1.894,-.031),(.372,.079,.172),'Lamps',tone('ffeecc',1.,78),rot=u.angle)
            if a>=27.5:
                deco.beam(p(i,s,3.99,-.218),p(i+1,s,3.99,-.218),.124,'Metal','4c524e',.262,omit='LR')
                deco.beam(p(i,s,4.313,-.172),p(i+1,s,4.313,-.172),.166,'Metal','262e36',.123,omit='LR')
                if i%3==1:
                    deco.beam(p(i,s,3.843,-.216),p(i+1,s,3.843,-.216),.153,'Lamps',tone('fff2c9' if (i//11)%2 else 'dcf7ff',1.,173),.091,omit='LR')
        if min(a,b)<27.5:continue
        # Interior roof with a reverse face to ensure an opaque top
        ca=q(i,-1,4.94);cb0=q(i+1,-1,4.94);da=q(i,1,4.94);db=q(i+1,1,4.94)
        m.quad(ca,cb0,db,da,'Oxide','857c6d',front=(0,0,-1))
        m.quad(add(ca,(0,0,.412)),add(cb0,(0,0,.412)),add(db,(0,0,.412)),add(da,(0,0,.412)),'Moss','999c80',front=UP)
        if open_end and i%2==0:mark(deco,u.pt(0,-1.878,.012),v.pt(0,-1.878,.012),.112,'dfaf54')
        if i%7==3:
            u.box(deco,(0,0,4.793),(.328,2*width(i)-.055,.286),'Concrete','746d61')
            if not shared(i) or not back:
                w.light(u.pt(0,0,4.42),'ffe6bf' if i%14>6 else 'dbeeff',2830 if not open_end else 4153,12.214,u.pt(.67,0,.16),outer=72,inner=23,source=.231,group='Tunnel')
        if i%26==11:
            u.box(deco,(0,0,3.997),(.118,1.643,.449),'Enamel','16474b')
            txt='嘉滨路' if back else '洪崖洞'
            text(deco,u.pt(-.072,0,3.997),txt,.307,'d6ffe5',2,u.angle-90)
            text(deco,u.pt(.072,0,3.997),txt,.307,'d6ffe5',2,u.angle+90)
            for side in (-1,1):u.tube(deco,(0,side*.41,4.111),(0,side*.41,4.914),.025,'Metal','817d6f',8)
            u.place(w,'RoadArrow',(0,0,.025),(.642,.763,1.))
    # Portal location from the first node flagged tunnel=yes
    ix=min(range(len(pts)),key=lambda i:abs(now(i)-28.34))
    p0=F(ix)
    if back:p0=Frame(p0.o,p0.angle+180)
    p0.box(deco,(0,0,5.665),(1.54,5.168,1.584),'Concrete','eddbbb',bevel=.096)
    plaque(deco,p0.pt(-.815,0,5.728),4.658,.849,'洪崖洞地下道',2,p0.angle-90,'0a4248','d8ffff')
    for s in [-1,1]:
        p0.box(deco,(0,s*2.369,2.475),(1.159,.285,4.965),'Concrete','cfc8ae')
        for j in range(9):p0.box(deco,(-.603,s*2.36,.438+j*.27),(.036,.317,.188),'Paint','db9730' if j%2 else '252a27')
        p0.tube(deco,(-.699,s*1.889,4.791),(-.766,s*1.889,4.791),.098,'Lamps','40d4a1',16)
    j=0 if back else len(pts)-1
    q0=F(j)
    q0.box(deco,(0,0,2.478),(.46,width(j)*2+.59,4.999),'Concrete','938779')
    w.collide(q0.pt(0,0,2.49),(.478,width(j)*2+.63,4.99),q0.angle)
    plaque(deco,q0.pt(.279 if back else -.279,0,2.54),4.431,.774,'道路养护  请掉头',2,q0.angle+(90 if back else -90),'263e44','ffeb81')
    for k in range(7):q0.place(w,'Cone',(1.017 if back else -1.017,-2.577+.744*k,.013))
    w.freeze(m);w.freeze(deco)
def make_tunnel(w):
    overburden(w)
    tunnel(w,'HYC_in',INBOUND)
    tunnel(w,'HYC_out',OUTBOUND,True)


def cangbai(w):
    xs=fseq(-66.65,241.5,1.513)
    bed=w.mesh('Cangbai_pavement','Roads',origin=(100.,78.,40.),nanite=False,collision=True)
    m=w.mesh('Cangbai_trim','Roads',origin=(100.,78.,40.))
    pt=lambda x,d=0.,z=0.: (x,cb(x)+d,bright(x)+z)
    for j in range(4):
        ribbon(bed,[pt(x,(j-2)*3.265) for x in xs],[pt(x,(j-1)*3.265) for x in xs],'Asphalt','e9e9dc',j*.811)
    X=sorted(set(xs+[4.29,186.94]))
    for a,b in pairs(X):
        for s in (-1,1):
            mark(m,pt(a,s*.13),pt(b,s*.13),.107,'ffbe28')
            mark(m,pt(a,s*6.23),pt(b,s*6.23),.107,'e9e4ce')
            A=pt(a,s*6.53,.161);B=pt(b,s*6.53,.161)
            vertical(bed,A,B,.197,'Pavement','d3c5b0',(0,-s,0))
            if s>0:
                C=pt(a,11.626,.161);D=pt(b,11.626,.161)
            elif 4.29<=(a+b)*.5<=186.94:
                C=(a,68.448,40.56);D=(b,68.448,40.56)
            else:C=pt(a,-10.477,.161);D=pt(b,-10.477,.161)
            surf(bed,A,B,D,C,'Pavement','bfb7a3',[(x/1.8,y/1.8) for x,y,z in [A,B,D,C]])
            vertical(m,C,D,2.4,'Brick','aba391',(0,s,0))
            m.beam(add(A,(0,s*.068,-.056)),add(B,(0,s*.068,-.056)),.139,'Limestone','d2c9b2',.116,omit='D')
            if 113.4<a<120.4 or 42.<a<49.9:continue
            mark(m,pt(a,s*7.594,.161),pt(b,s*7.594,.161),.213,'caa158','Pavement',.002)
    for i,x in enumerate(fseq(-63.,231.,9.23)):
        for side in [-1,1]:
            mark(m,pt(x,side*3.265),pt(x+4.,side*3.265),.142)
            if i%5==3:
                w.place('RoadArrow',pt(x,side*4.892),yaw=yaw_at(cb,x)+(180 if side<0 else 0.))
                w.place('RoadArrow',pt(x,side*1.636),yaw=yaw_at(cb,x)+(180 if side<0 else 0.))
            if i%4:
                w.place('DrainGrille',pt(x,side*5.98,.001),yaw=yaw_at(cb,x))
    for i,x in enumerate(fseq(-56.,227.,26.41)):
        for s in (-1,1):
            place_pole(w,pt(x+s*4.12,s*6.996,.176),yaw_at(cb,x)+(180 if s<0 else 0.),i)
    for x in [46,116]:
        for j in range(14):
            y=(j-6.5)*.874
            mark(m,pt(x-3.271,y),pt(x+3.271,y),.431,'e0dbd2')
    for x in fseq(6.,181.,2.396):
        if abs(x-46.)<4.4 or abs(x-116.)<4.4:continue
        pos=pt(x,-6.966,up_floor(x,cb(x)-6.966)-bright(x))
        w.place('Bollard',pos)
        w.collide(add(pos,(0,0,.346)),(.17,.17,.685))
    zone_end(w,m,-61.26,cb,bright,14.624,yaw_at(cb,-61.26))
    zone_end(w,m,238.8,cb,bright,14.525,180+yaw_at(cb,238.8))
    # On the approach, only the side facing the terrace requires a drop barrier.
    for start,end in [(-65.,4.21),(186.974,240.79)]:
        for x,y in pairs(fseq(start,end,3.553)):
            handrail(m,pt(x,-10.281,.161),pt(y,-10.281,.161),kind='iron',spacing=1.89)
    w.freeze(m);w.freeze(bed)
def make_streets(w):
    hardware(w)
    roadpieces(w)
    bridges(w)
    cangbai(w)
    make_tunnel(w)
    route_export(w)
    save_routes(w)
def road_cameras():
    return [dict(id='Drive',loc=[74.4,-9.437,2.469],aim=[109.,-12.78,2.15],hfov=76.),
        dict(id='Race',loc=[191.3,-18.93,2.594],aim=[152.,-15.68,4.81],hfov=81.),
        dict(id='Lift',loc=[95.98,-4.44,1.955],aim=[101.83,1.898,2.82],hfov=82.),
        dict(id='Tunnel',loc=list(INBOUND[158]+[0,0,1.622]),aim=list(INBOUND[167]+[0,0,1.476]),hfov=76.),
        dict(id='West',loc=[-174,-27.,2.85],aim=[85,-2.79,15.36],hfov=45.),
        dict(id='Quay',loc=[215.21,-121.29,5.753],aim=[111.,18.,17.7],hfov=70.),
        dict(id='Junction',loc=[-196.,-67.,82.],aim=[-264.,-35.,.8],hfov=62.),
        dict(id='Loop',loc=[339.,-72.,76.],aim=[320.,-3.,0.3],hfov=79.)]
if __name__=='__main__':
    w=World('street')
    detail_materials(w);make_joinery(w);w.cams=cameras()+road_cameras()
    make_streets(w)
    if 'only' not in sys.argv:
        landmark_pass(w);make_blocks(w)
    letters.save()
    w.keep.update(['Terrain','Rain','Spray','Mist'])
    w.save()

