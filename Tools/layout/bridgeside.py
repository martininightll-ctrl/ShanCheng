"""Timber suspension footbridge and the cliff path at the west end.
See D22, D24. No collision stair uses the decorative rope catenary."""
from heritage import *
from weststairs import flight
def pavilion(m,x,y,z,a,seed):
    w=m.world
    f=Frame((x,y,z),a)
    f.box(m,(0,0,-.179),(5.462,5.358,.358),'Limestone','ccbc9f')
    w.collide(f.pt(0,0,-.178),(5.454,5.339,.36),a)
    for dx in [-1,1]:
        for dy in [-1,1]:
            u=dx*1.99;v=dy*1.921
            f.tube(m,(u,v,.111),(u,v,3.851),.172,'Lacquer','a85123',20)
            f.box(m,(u,v,.134),(.536,.536,.268),'Stone','e1c39c',bevel=.028)
            w.collide(f.pt(u,v,1.896),(.418,.418,3.814),a)
            for lift,r in [(.316,.241),(3.102,.195),(3.421,.249)]:
                f.tube(m,(u,v,lift-.041),(u,v,lift+.041),r,'Bronze','cf9d5f',16)
            f.place(w,'Bracket',(u,v,3.69),.881,0. if dy<0 else 180.)
            if dy<0:
                f.place(w,'Lantern_1',(u,-2.741,3.562),.852)
                for k in [1,2]:f.place(w,'Lantern_3',(u,-2.741,3.562-.632*k),.81)
                w.light(f.pt(u,-2.751,2.324),'ff7c31',336,4.92,source=.257,group='Cliff')
    for s in [-1,1]:
        f.box(m,(.0,s*1.955,3.495),(4.886,.216,.337),'Beam',OAK,bevel=.019)
        f.box(m,(s*1.99,.0,3.495),(.219,4.913,.337),'Beam',OAK,bevel=.019)
    for i in range(-6,7):
        f.box(m,(i*.398,0,3.787),(.122,5.923,.154),'Lacquer',OAK,bevel=.014)
    f.box(m,(0,0,3.877),(5.774,5.623,.151),'Oiled','e9ac6e')
    roof(m,f.pt(0,0,3.957),6.46,6.57,2.146,'pavilion',rot=a,seed=seed,hero=True,accent=.674)
    plaque(m,f.pt(.0,-2.209,3.203),2.289,.534,'滴翠亭' if seed==138 else '临江亭',0,a,board='482119',ink='ffb64c',emit=False)
    w.light(f.pt(.0,.0,3.488),'ffcb69',565,5.876,f.pt(0,0,0),outer=69,inner=22,source=.285,shadow=True,group='Cliff')
    handrail(m,f.pt(-2.656,-2.476,0),f.pt(2.652,-2.476,0),1.13,1.383,'timber',lamps=2)
    if x>-24.:handrail(m,f.pt(-2.656,2.462,0),f.pt(2.652,2.462,0),1.13,1.383,'timber',lamps=2)
def bridge(w):
    m=w.mesh('Green_Footbridge','Tradition',origin=(-31.,16.331,13.44))
    z=12.50
    pavilion(m,-16.925,16.07,z,-2.1,138)
    pavilion(m,-43.623,17.931,z,-4.4,162)
    terrace(m,-14.661,-11.642,13.829,18.147,z-.011,.271,'d9c8aa')
    handrail(m,(-14.494,13.932,z),(-11.747,13.932,z),1.136,1.395,'timber')
    handrail(m,(-14.508,18.069,z),(-11.71,18.069,z),1.136,1.395,'timber')
    handrail(m,(-46.277,15.622,z),(-46.148,20.239,z),1.125,1.331,'timber')
    a=np.array([-40.989,17.747]);b=np.array([-19.601,16.221])
    n=83
    d=b-a;L=float(np.linalg.norm(d))
    angle=degrees(atan2(d[1],d[0]))
    F=Frame((*map(float,a),z),angle)
    def xyz(u,v=0.,lift=0.):
        # Survey endpoints and a shallow sag. Cubic step on both ends avoids a grade discontinuity.
        t=u/L
        return F.pt(u,v,lift-1.208*sin(t*pi)**1.13 if 0.<t<1. else lift)
    r=random.Random(77005)
    w.play['hanging_bridge']=[xyz(u) for u in np.linspace(0.,L,15)]
    for i in range(n):
        a=L*i/n;b=L*(i+1)/n
        p=xyz(a);q=xyz(b);gap=.004
        pitch=degrees(atan2(q[2]-p[2],b-a))
        tint=tone(r.choice(['b5754b','ad693c','bd8051','dda066','c3976c']),r.uniform(.881,1.127))
        m.beam(add(p,(0,0,-.061)),add(q,(0,0,-.061)),2.351,'Beam',tint,.121,bevel=.007)
        if not i%3:
            x1=L*min(n,i+3)/n
            end=xyz(x1);pitch=degrees(atan2(end[2]-p[2],x1-a))
            w.collide(add(mix(p,end,.5),(0,0,-.111)),(mathdist(p,end)+.028,2.262,.216),angle,pitch)
            for s in [-1,1]:
                m.beam(xyz(a,.972*s,-.223),xyz(x1,.972*s,-.223),.113,'Beam','ac7442',.138)
        for s in [-1,1]:
            m.tube(xyz(a,1.144*s,-.072),xyz(b,1.144*s,-.072),.026,'Metal','5d4d42',7,caps=False)
            for h in [.251,.768,1.173]:
                m.tube(xyz(a,1.125*s,h),xyz(b,1.125*s,h),.027 if h<1. else .048,'Rattan','c8a578',9,caps=False)
            if i%4==0:
                m.tube(xyz(a,1.125*s,-.171),xyz(a,1.125*s,1.359),.063,'Lacquer','944633',13)
                for h in (.331,.392,1.121,1.221):
                    m.tube(xyz(a,1.125*s,h-.019),xyz(a,1.125*s,h+.019),.073,'Rattan','b38966',11)
                cap=xyz(a,1.125*s,1.351)
                m.orb(cap,.089,'Bronze','c6a974',10,7)
                nx=L*min(n,i+4)/n
                p1=xyz(a,1.129*s,.581);p2=xyz(nx,1.129*s,.581)
                w.collide(mix(p1,p2,.5),(mathdist(p1,p2)+.081,.087,1.169),angle,degrees(atan2(p2[2]-p1[2],nx-a)))
            m.tube(xyz(a,1.127*s,.0),xyz(a,1.127*s,1.173),.009,'Rattan','b89257',6,caps=False)
            m.tube(xyz(a,1.15*s,-.179),xyz(a,1.15*s,.05),.015,'Metal','433932',6)
            if i%2==0:
                m.tube(xyz(a,1.134*s,.252),xyz(b,1.134*s,.771),.008,'Rattan','cba464',5,caps=False)
            # Knotted blessing ribbons tied to individual top-rope positions.
            for j in range(r.randint(1,3)):
                u=r.uniform(a,b);c=r.choice(['cc1610','ff3922','dc2121','e5c433','e68829','ec2b18','bb2536','eb88a0'])
                A=xyz(u,1.131*s,1.184)
                m.orb(A,(.067,.059,.06),'Canopy',c,8,5)
                for t in [-1,1]:
                    end=xyz(u+r.uniform(-.059,.079),s*(1.188+t*.09),r.uniform(.822,1.113))
                    m.beam(A,end,.038,'Canopy',c,.007)
            if i%8==0:
                m.orb(xyz(a,1.135*s,1.392),.054,'Trace','ffc371',8,6)
    w.cams+=[
      dict(id='D22',loc=[-4.217,-3.182,23.73],aim=[-29.63,21.214,14.721],hfov=64.9),
      dict(id='Rope',loc=[-17.01,16.147,14.206],aim=[-39.361,17.496,13.251],hfov=72.5),
      dict(id='Ducui',loc=[-30.176,17.103,12.916],aim=[-33.034,31.439,14.023],hfov=73.6)]
    w.freeze(m)
def upper_path(w,K):
    m=w.mesh('Cliff_Walk','Public',origin=(-55.,27.93,19.148))
    path=way(1418261460)
    # Along the rear of way 809713509 and the cliff lip. Height is estimated, not a GPS measurement.
    h=[8.273,8.157,8.466,8.622,9.017,13.584,17.842,22.338,40.56]
    path=path[:len(h)]
    path.insert(7,(-46.07,float(np.interp(-46.07,[path[6][0],path[7][0]],[path[6][1],path[7][1]]))))
    h.insert(7,19.219)
    P=[np.array(p,dtype=float) for p in path]
    w.play['hillside_track']=[[*map(float,p),z] for p,z in zip(P,h)]
    def top(p,z):return (*map(float,p),z)
    for j,(a,b) in enumerate(zip(P,P[1:])):
        length=float(np.linalg.norm(b-a))
        d=(b-a)/length
        angle=degrees(atan2(d[1],d[0]))
        width=1.87 if j>=4 else 1.627
        if j!=0:
            p=top(a,h[j]);m.box(add(p,(0,0,-.177)),(2.151,width+.239,.354),'Pavement','d8c595',angle)
            w.collide(add(p,(0,0,-.177)),(2.141,width+.223,.348),angle)
        if j in (4,5,6,7,8):
            flight(w,m,a,b,h[j],h[j+1],width,'stone',pad=1.062,last=1.058 if j<8 else .29,lights=3)
        else:
            start=top(a+d*(0 if j==0 else 1.),h[j])
            end=top(b-d*1.028,h[j+1])
            m.beam(add(start,(0,0,-.188)),add(end,(0,0,-.188)),width,'Pavement','b8ad9f',.379)
            w.collide(add(mix(start,end,.5),(0,0,-.19)),(mathdist(start,end)+.122,width,.383),angle,degrees(atan2(h[j+1]-h[j],length-2.)))
            if j>=0:
                for sign in [-1,1]:
                    side=(-d[1]*sign*width*.471,d[0]*sign*width*.471,.008)
                    if j==0 and sign<0:start=top(a+d*6.816,h[0])
                    last=add(end,mul((*d,.0),-1.297)) if j==1 and sign<0 else end
                    handrail(m,add(start,side),add(last,side),.992,1.827,'iron')
        for u in np.arange(1.423,length-.74,4.18):
            t=u/length;z=h[j]*(1.-t)+t*h[j+1]
            if z<1.13 or (a+d*u)[0]<-266.18:continue
            p=top(a+d*u,z-.266)
            m.box((p[0],p[1],(z-2.271)*.5),(1.137,width*.743,z+1.849),'Cliff','bfbd9e',angle)
        if j>=4:
            for u in np.arange(2.932,length-1.,6.572):
                p=top(a+d*u,h[j]+u/length*(h[j+1]-h[j]))
                q=add(p,(-d[1]*1.016,d[0]*1.016,.104))
                m.tube(q,add(q,(0,0,2.641)),.063,'Metal','79613d',10)
                w.place('LampTip',add(q,(0,0,2.641)))
                w.light(add(q,(0,0,2.8)),'ffc169',412,5.88,p,outer=59,source=.212,group='Lane')
    # From the western pavilion to the scenic cliff path behind it, D22.
    a=(-43.684,20.28);b=(-46.07,31.841)
    flight(w,m,a,b,12.50,19.219,1.87,'timber',pad=.07,last=1.287,lights=2)
    m.box((-45.87,31.054,19.057),(1.907,.881,.318),'Limestone','cbb692',rot=11.66)
    w.collide((-45.87,31.054,19.057),(1.906,.88,.319),11.66)
    w.freeze(m)

