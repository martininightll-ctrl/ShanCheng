"""Go around the outside of the west gate along the mapped service slip.
The 1418261459 stairs join the long hillside walk behind the old western block.
All grades are photo estimates and constrained to join the shared street surfaces."""
from falls import *
from streets import surf,ribbon,mark
def walk_surface(x,y):
    if x<-144.:return lerp(walk_top(x,back(x)),1.198,fade(y,back(x),max(back(x)+1.,paths(x)[0])))
    if x< -67.:return lerp(walk_top(x,back(x)),1.17,fade(y,back(x),max(back(x)+3.17,paths(x)[0]-5.367)))
    return walk_top(x,y)
def lowwall(m,A,B,d=2.,c='c4c0b1',mat='Cliff'):
    L=hypot(A[0]-B[0],A[1]-B[1]);r=m.world.mats[mat]['size']
    m.quad(A,add(A,(0,0,-d)),add(B,(0,0,-d)),B,mat,c,uv=[(0,0),(0,d/r),(L/r,d/r),(L/r,0)],front=(0,-1,0))
def apron(w,K):
    c=w.mesh('Lower_west_apron','Roads',origin=(-156.,-1.,1.128),nanite=False,collision=True)
    m=w.mesh('West_retaining','Geology',origin=(-158.,-3.,4.82))
    R=random.Random(853)
    for a,b in pairs(fseq(-286.118,-45.835,1.317)):
        def row(x,u):
            y,z=paths(x)
            y=lerp(back(x)-.031,max(y+7.5,back(x)+2.62),u)
            return (x,y,walk_surface(x,y)-.013)
        for u,v in pairs([0,.21,.5,.723,1.]):
            P=[row(a,u),row(b,u),row(b,v),row(a,v)]
            surf(c,*P,'Limestone' if u<=.5 else 'Moss','b9b4a5',uv=[(x*.421,y*.421) for x,y,z in P])
        if a<-85.5:
            p,z=paths(a);q,h=paths(b)
            base=min(walk_surface(a,p),walk_surface(b,q))-.091
            if -266.173<b<-148.559 or a>-136.625:
                lowwall(m,(a,p-.691,z-.18),(b,q-.691,h-.18),h-base+.198)
                if z-base>.23:
                    w.collide(((a+b)*.5,(p+q)*.5,z*.5+base*.5-.165),(1.461,1.302,z-base-.297 if z-base>.53 else .17),yaw=degrees(atan2(q-p,b-a)))
                    m.box((a,p-.684,(base+z-.319)*.5),(.223,.257,z-base-.193),'WeatherSteel','8a8069',bevel=.023)
            # A sloped embankment on the back of the path fills the space
            # between the masonry edge and the mapped exposed rock face.
            p1=shelf(a,.419);p2=shelf(b,.419)
            rear1=(a,p+.716,z-.188);rear2=(b,q+.716,h-.188)
            surf(m,rear1,rear2,p2,p1,'Understory','b19d72',uv=[(x*.17,y*.17) for x,y,t in [rear1,rear2,p2,p1]])
            if -266.<a< -158 or a>-132:
                if R.random()<.332:
                    K.place('tree' if R.random()<.41 else 'plane',(a,p+2.86,z-.619),R.uniform(-180,180),R.uniform(1.17,2.014))
                if R.random()<.278:
                    for jx in range(3):
                        w.place('Creeper_%d'%jx,(a+jx*.43,p-.747,z-.263),yaw=R.uniform(-13,16),scale=R.uniform(1.1,2.48))
            if -128.<a<-78. and R.random()<.079:K.place('bush_1',(a,p-1.338,.934),R.uniform(-36,36),1.83)
    # End caps behind the shops. Their OSM footprint is not rectangular.
    from site_frame import W
    for key,lift,sink in [('809713509',1.206,1.81),('809713507',21.867,23.31),('809713538',17.11,19.42)]:
        poly=W[key][0]
        for a,b in pairs(poly):
            if mathdist((*a,0),(*b,0))<.061:continue
            base=lift
            if key=='809713538':
                from district import skyline
                base=next(t['z'] for t in skyline() if t['key']==key)+.04
            lowwall(m,(*a,base),(*b,base),sink,'bfb39e','Stone')
    # Low traffic service forecourt. Keep paving continuous at the crossing.
    def band(points,half,flag):
        D=distlist(np.array(points))
        def sample(P,Q):
            n=max(1,ceil(hypot(Q[0]-P[0],Q[1]-P[1])))
            return [np.asarray(P)+i/n*(np.asarray(Q)-np.asarray(P)) for i in range(n)]
        series=[q for p,v in pairs(points) for q in sample(p,v)]+[np.asarray(points[-1])]
        def side(k,u,z):
            a=series[k];d=series[min(k+1,len(series)-1)]-series[max(0,k-1)]
            d/=np.linalg.norm(d)
            x,y=(a+np.array([-d[1],d[0]])*u)
            if not flag and (k==0 or k==len(series)-1):
                # Miter the end of each slip against the curved kerb.
                for _ in range(3):
                    jump=(inner(x)+.024-y)/d[1]
                    x+=jump*d[0];y+=jump*d[1]
            return (x,y,walk_top(x,y)+z)
        strip=lambda u,z:[side(j,u,z) for j in range(len(series))]
        top=.022+flag*.012
        ribbon(m,strip(-half,top),strip(half,top),'Asphalt','cec8bb')
        for s in (-1,1):
            ribbon(m,strip(s*half,top+.004),strip(s*(half+.183),top+.004),'Pavement','898780')
            ribbon(m,strip(s*(half-.097),top+.006),strip(s*(half-.171),top+.006),'Paint','cfad60')
    main=way(809713506)
    def at_lip(a,b):
        x,y=a
        d=np.array(b)-a
        for k in range(5):x,y=np.array([x,y])+d*(inner(x)+.034-y)/d[1]
        return float(x),float(y)
    ends=[at_lip(main[2],main[1]),at_lip(main[8],main[9])]
    band([ends[0],*main[2:9],ends[1]],1.854,0)
    for i,(x,y) in enumerate(ends):
        for j in range(6):
            X=x+(j-2.5)*.647-(.781 if not i else 0.);Y=inner(X)+1.42
            mark(m,(X,Y-.822,walk_top(X,Y-.822)),(X,Y+.822,walk_top(X,Y+.822)),.329,'dfdbcc',lift=.038)
        for q in (-1,1):
            X=x+q*2.67-(.381 if not i else 0.);Y=inner(X)+.526
            a=(X,Y,walk_top(X,Y))
            if i or q>0:
                w.place('Bollard',a)
                w.collide(add(a,(0.,0.,.34)),(.174,.174,.68))
        rampA=[(x+u,inner(x+u)-.544,low(x+u)+.009) for u in [-2.17,-.73,.73,2.17]]
        rampB=[(x+u,inner(x+u)+.044,kerb(x+u)+.023) for u in [-2.17,-.73,.73,2.17]]
        ribbon(c,rampA,rampB,'Pavement','a29b8b')
        for side in (-1,1):
            a,b=(rampA[0],rampB[0]) if side<0 else (rampA[-1],rampB[-1])
            m.tri(a,b,(b[0],b[1],a[2]),'Pavement','91836f',front=(side,0,0))
    band(way(1416968843),1.383,1)
    # The mapped short spur ends at a hard stop. Parked two-wheelers fit
    # within its side markings without blocking through pedestrian traffic.
    for x in (-17.31,-18.013):
        mark(m,(x,-4.939,walk_top(x,-4.939)),(x,-2.273,walk_top(x,-2.273)),.102,'d9c48b',lift=.051)
    for n in range(8):
        x=-20.266-2.108*n;y=-3.676
        mark(m,(x-.54,y-1.124,walk_top(x-.54,y-1.124)),(x+.382,y+.94,walk_top(x+.382,y+.94)),.058,'c4bb94',lift=.048)
        if n in (0,3,4,6):
            K.place('scoot'+str(1+(n%3)),(x+.89,y,walk_top(x+.89,y)+.038),-20+n*.91,.943,True)
    for y in (-4.171,-3.006):
        x=-17.424;z=walk_top(x,y)+.032
        m.box((x,y,z+.078),(.295,1.105,.154),'Concrete','bfb69f',bevel=.035)
        for u in (-.317,0,.317):m.box((x,y+u,z+.147),(.256,.123,.033),'Paint','bda24d',bevel=.01)
        w.collide((x,y,z+.068),(.301,1.111,.145))
    for i in range(10):
        x=-44.667+i*2.744;y=2.948-.019*(x+31.)
        if i<3 or i>6:continue
        z=walk_top(x,y)+.003
        m.tube((x,y,z),(x,y,z+.623),.094,'Oxide','a2a897',12)
        m.tube((x,y,z+.48),(x,y,z+.549),.099,'Paint','e2b929',12)
        w.collide((x,y,z+.304),(.217,.217,.641))
    w.freeze(m);w.freeze(c)
    w.cams.extend([dict(id='WestYard',loc=[-28.779,-2.524,1.944],aim=[-44.212,6.03,3.176],hfov=81.6),
        dict(id='WestBlock',loc=[-152.732,-10.53,1.966],aim=[-133.123,1.537,3.077],hfov=76.13)])
def zigzag(w,K):
    m=w.mesh('West_switchbacks','Public',origin=(-143.47,-2.18,4.32))
    P=np.array(way(1418261459))[::-1]
    # Starting from the back of the west sidewalk. Group paired turn nodes
    # into landings and reserve a straight rise between each pair.
    # Two mapped inner pins are closer than the actual width of the
    # ramp. Split the clearance across the two centrelines by 0.34 m.
    P[7,1]-=.293;P[8,1]+=.372
    P[8,0]+=.587;P[9,0]-=.618
    P[10,1]-=.226
    P[11]=(-137.792,4.071)
    z=[.992,2.948,4.794,6.226,6.975,8.466]
    coords=[]
    for i,(a,b) in enumerate([(0,2),(3,4),(5,6),(7,8),(9,10)]):
        lo,hi=P[a],P[b]
        h=z[i]
        u0,u1=sorted([lo[0],hi[0]])
        v0,v1=sorted([lo[1],hi[1]])
        if i in (1,3):u0-=1.423
        elif i!=4:u1+=1.42
        join=.238 if i==4 else .043
        if i==4:v0-=.143
        terrace(m,u0-join,u1+join,v0-.674,v1+.674,h,.317,'b7ac9c')
        if i>0:
            m.box(((u0+u1)*.5,(v0+v1)*.5,h*.5+.29),(u1-u0+.112,v1-v0+1.147,h-.856),'Stone','b3a88c',bevel=.043)
            if i!=4:
                side=u0+.061 if i in (1,3) else u1-.062
                handrail(m,(side,v0-.631,h),(side,v1+.636,h),kind='iron',spacing=1.311)
                x=(u0+u1)*.5
                coords.extend([[float(x),float(v0),h],[float(x),float(v1),h]])
                w.place('LampTip',(float(side),float(v0),h+1.083),scale=.783)
                w.light((side,v0,h+1.345),'ffdcac',176,4.38,source=.19,group='Steps')
        coords.append([*map(float,hi),h])
        p=(*hi,h);q=(*P[b+1],z[i+1])
        steps(m,p,q,1.208,kind='iron',lights=4,side=(-1,) if i==4 else (-1,1))
        coords.append(list(map(float,q)))
    terrace(m,-137.824,-136.262,3.514,4.913,8.466,.246,'aeaa95')
    coords.extend([[-137.18,4.027,8.466],[-136.803,5.394,8.466]])
    # The hairpin faces away from the shops. Beam across the walking line,
    # with a cooler fixture on the final approach for legibility from below.
    for index,(p,aim,c,lm) in enumerate([
            ((-140.173,-7.693,.955),(-142.438,-6.091,1.968),'ffe1b8',1391),
            ((-149.641,-5.033,2.731),(-146.488,-4.317,3.209),'ffd494',1585),
            ((-137.565,-1.14,4.704),(-141.944,-1.612,4.887),'ffdfb8',1267),
            ((-149.541,.797,6.076),(-145.876,.964,6.239),'ffd8ad',1438),
            ((-142.213,5.062,7.803),(-142.858,2.857,7.865),'fff0ce',1381),
            ((-135.082,6.307,8.308),(-138.288,4.977,8.892),'e2ecff',1753)]):
        d=norm((aim[0]-p[0],aim[1]-p[1],0))
        F=Frame(p,degrees(atan2(d[1],d[0])));tall=3.877 if index%2==0 else 4.182
        F.tube(m,(0.,0.,-1.919),(0.,0.,tall),.067,'WeatherSteel','686053',12,.041)
        F.tube(m,(0.,0.,-.493),(0.,0.,.517),.145,'Lacquer','905837',12,.104)
        for z in [.144,.48,2.676,tall-.1]:
            F.tube(m,(0.,0.,z),(0.,0.,z+.042),.118 if z<1. else .068,'Bronze','d2af72',12)
        F.tube(m,(0.,0.,tall-.611),(.469,0,tall-.051),.021,'Metal','7a6851',8)
        F.box(m,(.379,0.,tall),(.927,.145,.117),'WeatherSteel','664e39',bevel=.017)
        F.box(m,(.686,0.,tall-.105),(.712,.34,.171),'Oxide','665541',bevel=.028)
        F.box(m,(.686,0.,tall-.195),(.603,.264,.036),'Lamps',tone(c,1.,169),bevel=.011)
        w.light(F.pt(.686,0.,tall-.23),c,lm,9.374,aim,outer=67,inner=27,source=.183,shadow=True,group='Steps',type='rect',size=[.585,.252])
        w.collide(F.pt(0.,0.,tall*.5),(.134,.134,tall),F.angle)
    w.play['quay_hairpins']=coords
    w.freeze(m)

