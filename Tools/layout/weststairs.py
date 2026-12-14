"""End bay and stairs along OSM ways 1446709314, 1446709315, 1418261460.
Landing heights estimated from D04 D05 and the three common retail datums."""
from markets import *
def west_approach(w,K):
    m=w.mesh('West_Fort','Public',origin=(-5.26,13.,6.49))
    # Rear of the castellated base. An arched pedestrian entrance and the store under the terrace.
    terrace(m,-12.18,.32,6.22,17.917,12.5,.481,'dfceb4')
    terrace(m,-11.83,-3.858,17.906,24.739,12.5,.472,'ccba95')
    terrace(m,-7.208,-3.748,24.73,33.461,12.5,.472,'d8cbb1')
    handrail(m,(-7.08,24.673,12.5),(-7.08,33.349,12.5),kind='stone',lamps=2)
    handrail(m,(-3.84,18.201,12.5),(-3.84,30.576,12.5),kind='stone',lamps=3)
    handrail(m,(-7.05,33.411,12.5),(-3.849,33.411,12.5),kind='stone')
    handrail(m,(-11.762,24.661,12.5),(-7.102,24.661,12.5),kind='stone')
    handrail(m,(-11.787,18.22,12.5),(-11.787,24.65,12.5),kind='stone')
    handrail(m,(-12.051,6.398,12.5),(-12.051,13.689,12.5),kind='stone')
    handrail(m,(.146,6.41,12.5),(.146,13.779,12.5),kind='stone')
    arch(m,(-3.947,6.346,.336),4.267,3.377,1.616,1.276,7.15,2.276,0.,style='Stone')
    terrace(m,-12.24,-.51,6.079,12.876,.345,.546,'dbcba9')
    terrace(m,-5.763,-.412,12.876,13.84,.336,.536)
    for d in (-1,1):
        x=-3.94+d*2.731
        w.light((x,5.891,.787),'ffba68',738,7.92,(x,6.55,4.483),outer=33,inner=11,source=.16,group='Arch',shadow=True)
    m.box((-11.66,10.963,6.217),(.989,9.12,11.732),'Stone','c7b59c')
    w.collide((-11.66,10.963,6.217),(.989,9.12,11.732))
    m.box((-8.584,10.552,6.315),(5.233,4.964,11.697),'Stone','c4b396')
    w.collide((-8.584,10.552,6.315),(5.233,4.964,11.697))
    m.box((-7.514,18.646,6.111),(6.927,11.655,11.876),'Stone','c1ae8d')
    w.collide((-7.514,18.646,6.111),(6.927,11.655,11.876))
    for j,(x,width) in enumerate([(-9.754,4.54),(-.435,.48)]):
        m.box((x,6.789,3.903),(width,.859,7.136),'Stone','edd8b0')
        w.collide((x,6.789,3.903),(width,.859,7.136))
    m.box((-.392,10.64,6.206),(.633,7.481,11.921),'Stone','e0d1b8')
    w.collide((-.392,10.64,6.206),(.633,7.481,11.921))
    plaque(m,(-9.66,6.173,4.358),3.788,.765,'两江茶馆',0,board='614321',ink='ffc16e')
    for j in range(4):
        x=-11.484+j*1.166
        m.box((x,6.305,1.859),(1.06,.129,2.94),'Lacquer',VARNISH)
        m.box((x,6.226,2.266),(.896,.063,1.835),'FacadeGlass',tone('f6ba6f',1.,113))
        w.place('Carving_1',(x,6.152,2.263),scale=(.852,1.,1.728))
        w.place('Carving_5',(x,6.189,.873),scale=(.875,1.,.694))
    base=Frame((-9.743,6.188,.334))
    fabric(m,base,0.,4.131,3.522,.932,'285968','ecd399',True)
    plaque(m,(-3.987,6.239,6.376),3.716,.763,'山城步道',1,board='5f5142',ink='dfcf9e',emit=False)
    for j in range(3):
        x=-9.766+j*3.861
        arch(m,(x,6.41,7.475),2.563,1.991,.988,.649,4.58,3.636,0,True,True)
        w.place('Lantern_1',(x,6.915,10.184),scale=.986)
    for k in range(14):
        a=-11.783+.879*k
        m.box((a,6.258,12.793),(.897,.447,.813),'Brick','e2cead')
        m.box((a,6.253,13.354),(.529,.473,.356),'Stone','eee2c6',bevel=.016)
        m.box((a,6.253,13.558),(.593,.553,.079),'Stone','eee2c6',bevel=.021)
        if k%2:
            m.box((a,6.004,12.798),(.226,.028,.437),'DarkSlot','211e1b')
    w.collide((-5.987,6.276,12.972),(12.648,.462,.937))
    F=Frame((-.873,5.812,12.59),0.)
    F.box(m,(0,0,4.047),(2.131,1.07,8.141),'Beam','bf966a',bevel=.107)
    for k,c in enumerate('全景楼'):
        F.box(m,(0,-.521,6.415-2.352*k),(1.898,.249,2.087),'BulbGlass','e5dbbc',bevel=.061)
        text(m,F.pt(0,-.656,6.415-2.352*k),c,1.677,'ad2212',0,0,mat='Print')
    roof(m,F.pt(0,0,8.166),2.72,2.107,.847,'hip',seed=782,hero=True)
    w.collide(F.pt(0,0,3.771),(2.058,1.052,7.52))
    K.place('plant',(-7.462,5.975,.335),-79,1.533,True)
    for k in range(3):
        K.place('green',(-11.292+.591*k,5.974,.337),48*k,1.259)
    w.freeze(m)
def flight(w,m,a,b,z1,z2,width=2.165,rail='timber',pad=1.11,last=None,lights=4):
    A=np.asarray(a,dtype=float)[:2];B=np.asarray(b,dtype=float)[:2]
    d=(B-A)/np.linalg.norm(B-A)
    lo=(*map(float,A+d*pad),z1);hi=(*map(float,B-d*(pad if last is None else last)),z2)
    count=ceil((z2-z1)/.181)
    steps(m,lo,hi,width,count,rail,lights=lights)
    # Recessed tread illumination and structure under the flights.
    span=np.linalg.norm(B-A);n=max(1,round(span/3.087))
    dx,dy=d
    for j in range(n):
        pts=[]
        for s in (-1,1):
            p=add(mix(lo,hi,(j+.5)/n),(-dy*s*width*.426,dx*s*width*.426,-.275))
            pts.append(p)
        m.beam(*pts,.119,'Oxide','744832',.16,bevel=.006)
    w.play.setdefault('west_runs',[]).append([list(lo),list(hi)])
def hillside(w,K):
    w.mat(spec('DarkSlot',rough=.774))
    west_approach(w,K)
    m=w.mesh('West_Ascend','Public',origin=(3.91,24.08,21.567))
    A,B,C,D,E,F,G=way(1446709315)
    cut=np.interp(31.971,[A[1],B[1]],[A[0],B[0]])
    T=(float(cut),31.971)
    z=[.336,12.5,16.81,27.857,34.211,40.56]
    flight(w,m,A,T,z[0],z[1],width=2.169,pad=.84,last=1.182)
    flight(w,m,T,B,z[1],z[2],width=2.08,pad=1.131,last=1.03)
    flight(w,m,C,D,z[2],z[3],width=2.252,pad=1.07,last=1.067)
    flight(w,m,E,F,z[3],z[4],width=2.187,pad=1.09,last=.99)
    flight(w,m,F,G,z[4],z[5],width=2.187,pad=.99,last=1.116)
    # Mid and end landings stay clear of the continuation run and the fourth floor corridor.
    for x0,x1,y0,y1,zz in [
        (-4.274,.06,30.75,33.237,z[1]),(-1.887,1.596,37.806,39.931,z[2]),(1.596,6.508,37.258,39.931,z[2]),
        (2.645,8.884,19.087,21.958,z[3]),(8.319,11.217,29.217,31.245,z[4]),
        (8.466,14.388,39.128,47.755,z[5]),(-2.615,8.638,44.057,47.8,z[5])]:
        terrace(m,x0,x1,y0,y1,zz,.282,'d6c09e')
    def rail(a,b,zz,kind='timber'):
        handrail(m,(*a,zz),(*b,zz),h=1.104,spacing=1.309,kind=kind,lamps=3)
    for lo,hi,i in [
       ((-3.813,30.825),(-2.306,30.825),1),((-3.813,33.12),(-2.248,33.12),1),
       ((-1.815,39.859),(6.456,39.859),2),((-1.812,37.809),(-1.812,39.828),2),
       ((6.404,37.327),(6.404,39.832),2),((.474,37.888),(1.594,37.888),2),((1.594,37.888),(1.594,37.352),2),((1.594,37.352),(3.842,37.352),2),
       ((2.841,19.235),(8.76,19.235),3),((2.707,19.32),(2.707,21.893),3),
       ((8.757,19.23),(8.832,21.264),3),((5.399,21.777),(6.319,21.777),3),
       ((8.482,29.185),(8.859,31.28),4),((10.963,29.2),(11.152,31.211),4),
       ((8.584,39.215),(9.337,39.215),5),((11.797,39.215),(14.172,39.215),5),
       ((8.568,39.177),(8.568,44.055),5),((-2.307,44.196),(8.548,44.196),5),
       ((-2.45,47.677),(4.,47.677),5)]:
        rail(lo,hi,z[i])
    # Interior timber mullions, galleries and amber enamel directions.
    for j in range(6):
        zz=12.768+j*4.107
        if j>0:m.box((6.654,18.115,zz+.161),(11.744,.226,.186),'Oiled',OAK)
        for side,x in [(-1,1.093),(1,12.301)]:
            for k in range(4):
                y=19.356+3.36*k
                if y>30:break
                m.box((x,y,zz+2.04),(.209,.241,4.095),'Oiled',tone(OAK,.785),bevel=.017)
                m.box((x,y,zz+.357),(.229,.254,.063),'Bronze','927447')
                if j>=5:continue
                m.box((x,23.85,zz+3.847),(.152,11.69,.273),'Beam','be8e62')
            if j in (1,2,4,5):
                F0=Frame((x,25.207,zz+1.999),90 if side<0 else -90)
                displaybox(m,F0,(0,-.14,0),.733,1.432,'692e16','山城',0,illum=False)
    for p in [(1.61,34.81),(7.22,37.44),(3.032,34.07),(12.,32.709),(13.887,37.11),(13.781,46.538)]:
        a,b=p
        z0=16.77 if a<8 else 23.268
        top=35.7 if a<8 else 42.85
        m.tube((a,b,z0),(a,b,top),.178,'Beam',OAK,14)
        if b<35:m.box((a,b,16.423),(1.087,1.092,32.211),'Stone','ad9985')
    # Western covered top bay with an open doorway to the actual city pavement.
    for x0,x1 in [(3.198,8.489),(11.448,14.112)]:
        run=x1-x0
        m.box(((x0+x1)*.5,32.647,32.384),(run,.315,20.332),'Stucco','d59b75')
        w.collide(((x0+x1)*.5,32.647,32.384),(run,.307,20.332))
        for k in range(4):
            zz=22.857+k*4.317
            m.box(((x0+x1)*.5,32.478,zz),(run,.217,.232),'Beam','ac8256')
            m.box(((x0+x1)*.5,32.469,zz+1.89),(run*.826,.224,2.546),'FacadeGlass',tone('efbc92',1,112))
            for j in range(7):
                x=x0+run*j/6
                m.box((x,32.286,zz+1.986),(.088,.131,3.946),'Beam','c2946a')
        for k in [z[3],z[4],40.483]:
            glow_line(m,(x0,32.159,k),(x1,32.159,k),.039,147,'ff9645')
    for x,y,h,angle,label in [(-3.402,32.73,12.5,0.,'四楼风味街'),(2.282,39.634,16.81,0,'往沧白路'),
                                (5.97,19.408,27.857,180,'山城步道'),(11.68,42.02,40.56,-90,'十一楼出口')]:
        plank=Frame((x,y,h),angle)
        for s in (-1,1):
            plank.tube(m,(s*.594,0.,0),(s*.594,0.,1.44),.039,'Metal','644238')
        displaybox(m,plank,(0,0,1.362),1.431,.397,'29514d',label,2)
    for j,(lo,hi) in enumerate(w.play['west_runs']):
        a,b=np.array(lo),np.array(hi)
        n=max(2,round(np.linalg.norm(a-b)/4.31))
        for k in range(n):
            p=mix(lo,hi,(k+.5)/n)
            x,y,h=p
            s=-1 if j<2 else 1.
            u=x+s*1.118
            m.tube((u,y,h+.976),(u,y,h+2.416),.027,'Metal','6b3b26',10)
            m.box((u,y,h+2.318),(.247,.239,.359),'BulbGlass','ffe7b8',bevel=.042)
            for t in (2.112,2.527):m.box((u,y,h+t),(.317,.32,.069),'Bronze','745539',bevel=.009)
            w.light((u-s*.236,y,h+2.365),'ffbe6b',498,5.36,(x,y,h+.44),outer=79,source=.184,group='Lane',shadow=(j==2 or k%2==0))
    for x,y,h in [(-8.778,14.361,12.5),(-4.022,7.123,12.501),(2.422,38.389,16.81),(5.644,20.114,27.857),(10.499,44.26,40.56)]:
        if h<36:w.place('Lantern_1',(x,y,h+3.75),scale=.874)
        w.light((x,y,h+2.624),'ffb35f',372,5.375,source=.249,group='Lane')
    for x,y,h in [(-4.46,8.121,12.5),(-11.224,7.426,12.5),(-6.347,24.06,12.5),(-6.553,32.821,12.5),(5.883,39.291,16.81),(12.746,39.953,40.56)]:
        K.place('plant',(x,y,h),yaw=x*73.,scale=1.447,block=True)
    w.cams+=[
        dict(id='WestGate',loc=[-6.873,-2.47,1.921],aim=[-3.976,8.24,5.774],hfov=72.1),
        dict(id='Ascent',loc=[-2.445,15.82,4.383],aim=[-1.311,28.96,11.773],hfov=76.3),
        dict(id='Switch',loc=[2.84,38.121,18.45],aim=[4.617,24.96,26.23],hfov=75.6),
        dict(id='Exit',loc=[10.24,44.816,42.031],aim=[9.772,34.362,37.771],hfov=73.2)]
    w.freeze(m)

