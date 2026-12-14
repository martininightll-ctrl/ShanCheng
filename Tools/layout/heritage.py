"""Bronze bells and festival drums. D03 + D24 control ratios and spacing.
The small cast decoration is original river scrollwork, no retail logos."""
from markets import *
def curve_wire(m,pts,r,mat,c,n=9,r2=None):
    for j,(a,b) in enumerate(pairs(pts)):
        thick=r if r2 is None else r+(r2-r)*j/(len(pts)-1)
        end=thick if r2 is None else r+(r2-r)*(j+1)/(len(pts)-1)
        m.tube(a,b,thick,mat,c,n,end,caps=False)
def bell(w):
    m=w.mesh('Chime','Tradition',auto=False,cull=112.,gi=False)
    # Cast rim, bosses, central ridge, etched archaic rows and open lip.
    roller(m,(0,0,0),.201,.531,[(0.,.99),(.052,1.),(.146,.916),(.273,.87),(.673,.784),(.956,.756),(1.,.683),(1.,.17),(.978,.03)],'Cast','dd9b50',29)
    m.tube((0,0,.413),(0,0,.697),.045,'Cast','dd9f53',19,.039)
    for k in range(12):
        a=2*pi*k/12
        if k%3==0:
            m.tube((.196*cos(a),.196*sin(a),.034),(.156*cos(a),.156*sin(a),.489),.012,'Bronze','c99a56',7)
        else:
            for j in range(5):
                s=.184-j*.006
                m.orb((s*cos(a),s*sin(a),.132+j*.067),.018,'Bronze','caa15c',10,6)
    for z,r in [(.042,.201),(.108,.183),(.203,.175),(.318,.165),(.431,.159),(.484,.155)]:
        m.tube((0,0,z),(0,0,z+.007),r*1.022,'Bronze','e4ae69',30,caps=False)
    arc=[(.075*cos(t),.004,.68+.126*sin(t)) for t in np.linspace(-pi,pi,22)]
    curve_wire(m,arc,.014,'Bronze','dbb77a')
    w.freeze(m)
def spiral(m,F,p,r,phase=0.,turns=1.54,thick=.017,material='Bronze',color='dcad5a',xscale=1.):
    x,y,z=p
    a=[F.pt(x+xscale*r*k*cos(phase+k*turns*2*pi),y+.003*k,z+r*k*sin(phase+k*turns*2*pi)) for k in np.linspace(.04,1.,45)]
    curve_wire(m,a,thick*.446,material,color,8,thick)
def drumset(w):
    w.mat(pbr('Cast','rusty_metal_02',.49,rough=.378,metal=.677,strength=2.75))
    w.mat(pbr('Hide','grey_plaster',1.873,rough=.64,strength=2.094))
    bell(w)
    m=w.mesh('Red_Drum','Tradition',auto=False,cull=156.)
    for s in [-1,1]:
        for yy in [-.313,.313]:
            m.beam((s*1.071,yy,.041),(s*.644,yy,1.331),.098,'Lacquer','ae4432',.126,bevel=.011)
            m.box((s*1.068,yy,.066),(.157,.173,.132),'Bronze','8e6334',bevel=.014)
        m.beam((s*.854,-.39,.691),(s*.854,.39,.691),.118,'Lacquer','982e25',.13)
    for y in [-.318,.318]:m.beam((-1.,y,.722),(1.,y,.722),.095,'Beam','bc6947',.162)
    for j in range(10):
        y=-.421+.0842*j
        def R(d):return 1.133+.109*(1.-(d/.421)**2)
        m.tube((0,y,1.886),(0,y+.0842,1.886),R(y),'Lacquer','a13324',52,R(y+.0842),caps=False)
    for d in [-1,1]:
        m.tube((0,d*.418,1.886),(0,d*.453,1.886),1.139,'Metal','482c20',57)
        m.tube((0,d*.451,1.886),(0,d*.465,1.886),1.083,'Hide','ebe5d2',57)
        for i in range(62):
            a=2*pi*i/62
            m.orb((1.109*cos(a),d*.467,1.886+1.109*sin(a)),.019,'Bronze','ddb370',8,5)
            m.orb((1.048*cos(a),d*.467,1.886+1.048*sin(a)),.012,'Metal','705439',8,5)
        text(m,(0,d*.469,1.926),'洪崖',.659,'8c2315',0,180 if d>0 else 0,True,mat='Print')
        m.tube((0,d*.304,.782),(0,d*.305,.823),.039,'Bronze','bd8953',12)
    w.freeze(m)
def fish(w):
    # A golden carp crest between two curling waves.
    m=w.mesh('River_crest','Tradition',auto=False,cull=329.)
    F=Frame((0,0,0))
    for j,s in enumerate((-1,1)):
        for k in range(4):
            x=s*(.48+.732*k)
            z=.618+.24*cos(k*4.934)
            r=.397+.427*abs(sin(13.245*k+.873))
            m.orb((x,0,z),(r*1.168,.368,r*.917),'Cast','b7844f',21,9)
            spiral(m,F,(x,-.362,z),r*.789,.772*j,1.688,.124,'Cast','e3b376',s)
        pts=[F.pt(s*(1.081+t*1.517),-.025,.241+t*(1.442+.517*abs(s))) for t in np.linspace(0.,1.,14)]
        curve_wire(m,pts,.421,'Cast','dbb577',12,.114)
    # Profile along a parabolic, upturned spine, scales and three swept fins.
    def spine(t):
        return np.array([-.734+1.461*t+.224*sin(t*4.9),.0,.512+2.996*t])
    for j in range(28):
        t=j/28;t1=(j+1)/28
        r=.108+.531*sin(pi*t)**1.16;r1=.108+.531*sin(pi*t1)**1.16
        p=spine(t);q=spine(t1)
        m.tube(p,q,r,'Cast','dd9f5d',23,r1)
        if 5<j<23 and j%2==0:
            for k in range(9):
                a=-pi+(k+.5*(j%4==2))*pi/9
                m.orb(add(p,((r+.014)*cos(a),r*sin(a),0)),(.099,.073,.132),'Cast','e8b56f',9,6)
    m.orb(spine(.862),(.558,.506,.581),'Cast','dfac62',24,12)
    for s in (-1,1):
        m.orb(add(spine(.90),(.307,s*.342,.105)),.097,'Bronze','4a3223',12,9)
        for j in range(7):
            k=j/6
            a=spine(.42+.266*k)
            b=add(a,(s*(.84+.55*k),-.2-.113*k,.402*k-.73))
            curve_wire(m,[bezier(a,add(a,(s*1.222,-.135,.387)),b,t) for t in np.linspace(0.,1.,11)],.113,'Cast','ce994e',8,.016)
    for j in range(13):
        a=spine(.076)
        b=(-2.381+1.844*j/12,0.,1.67-.461*sin(j*.27))
        curve_wire(m,[bezier(a,(-1.324,-.137,.05),b,t) for t in np.linspace(0.,1.,14)],.121,'Cast','dfab69',9,.019)
    w.freeze(m)
def court_relics(w,K):
    drumset(w);fish(w)
    m=w.mesh('Courtyard_bells','Tradition',origin=(-31.36,10.31,1.78))
    F=Frame((-31.441,11.411,.338),2.111)
    for d in [-1,1]:
        F.place(w,'Red_Drum',(d*4.663,.512,0.),1.21,d*(-9.71))
        w.collide(F.pt(d*4.663,.512,1.61),(2.814,1.349,3.26),F.angle-d*9.71)
        F.box(m,(d*2.217,.021,1.512),(.094,.129,3.025),'Lacquer','b76657',bevel=.013)
        F.box(m,(d*2.218,.027,.061),(.288,.552,.122),'Bronze','bda275',bevel=.01)
        for j in range(3):K.local(F,'green',(d*(3.02+j*.623),-.302,.002),41.+j*73.,1.379)
    for z in [1.577,2.961]:F.box(m,(0,0,z),(4.761,.12,.124),'Lacquer','bd826b',bevel=.02)
    for j in range(7):
        s=1.+.119*j
        F.place(w,'Chime',((j-3)*.585,0.,2.928-.801*s),s,0.)
    for j in [0,1,2,5,6]:
        s=.717+.073*j
        F.place(w,'Chime',((j-3)*.61,0.,1.525-.802*s),s,0.)
    w.collide(F.pt(0,.032,1.431),(4.55,.344,2.861),F.angle)
    for d in [-1,1]:
        for b in [-1,1]:
            F.box(m,(d*.704,-.937+b*.31,.371),(.16,.156,.742),'Cast','daa16c',bevel=.029)
    for x,y,z in [(1.65,.746,.354),(1.728,.803,.509),(1.766,.858,1.196),(1.871,.898,1.386)]:
        F.box(m,(0,-.946,z),(x,y,.117),'Cast','d1a161',bevel=.041)
    F.box(m,(0,-.946,.877),(1.732,.811,.953),'Bronze','966335',bevel=.067)
    for i in range(4):
        spiral(m,F,((i-1.5)*.402,-1.363,.866),.189,i*pi/2,1.62,.019,'Cast','e7c78f')
    w.collide(F.pt(0,-.958,.686),(1.803,.866,1.381),F.angle)
    for s in (-1,1):
        arc=[F.pt(s*(6.551+.772*cos(t)),.178,5.338+.774*sin(t)) for t in np.linspace(-.041,pi,21)]
        curve_wire(m,arc,.044,'Bronze','dda462')
        F.tube(m,(s*7.324,.178,0.),(s*7.324,.178,5.337),.057,'Bronze','c9974f',14)
        F.place(w,'Lantern_1',(s*5.79,.178,5.301),1.714)
        F.place(w,'Lantern_3',(s*7.315,-.329,2.94),1.454)
        F.tube(m,(s*7.315,.217,2.946),(s*7.315,-.334,2.946),.018,'Bronze','ad7425')
    for u in [-4.69,-1.145,1.145,4.69]:
        F.box(m,(u,-1.107,.094),(.329,.224,.162),'Metal','716454',bevel=.031)
        F.box(m,(u,-1.123,.174),(.271,.172,.019),'Lamps','ff9c42')
        w.light(F.pt(u,-.817,.587),'ffd892',695,5.141,F.pt(u,.668,2.81),outer=42,inner=16,source=.116,group='Cliff',shadow=False)
    w.place('River_crest',(-31.978,18.601,5.916),yaw=-9.46,scale=1.131)
    w.freeze(m)

