"""Original tableware, individual ingredients and service details.
Cookware is local to the serving surface, in metres."""
from craft import *
def bowl(m,p,r=.076,h=.066,ink='29455e',sauce=True):
    ceramic='dfdcd0'
    roller(m,p,r,h,[(0,.39),(.08,.42),(.16,.42),(.187,.55),(.4,.833),(.72,.956),(.955,1.),(1.,.995),(.989,.97),(.568,.863),(.236,.34),(.225,.003)],'Enamel',ceramic,24)
    for z,rad,t in [(.833,.981,.064),(.925,.996,.028),(.128,.43,.063)]:
        m.tube(add(p,(0,0,z*h)),add(p,(0,0,(z+t)*h)),rad*r,'Enamel',ink,24,r2=(rad+.009)*r,caps=False)
    if sauce:
        m.tube(add(p,(0,0,h*.764)),add(p,(0,0,h*.805)),r*.936,'Broth','5f2109',48)
        rng=random.Random(int(abs(p[0]*1930+p[1]*587)))
        for j in range(47):
            a=rng.random()*2*pi;b=r*.78*sqrt(rng.random())
            q=add(p,(b*cos(a),b*sin(a),h*.823))
            m.orb(q,(rng.uniform(.002,.004),rng.uniform(.002,.0037),.0031),'Enamel',rng.choice(['5e8029','96a954','46802a','c4a075','6c662a','9d731c']),7,4)
def saucer(m,p,w=.09):
    roller(m,p,w,.022,[(0,.40),(.19,.62),(.87,.976),(1.,1.),(1.,.91),(.43,.642),(.38,.002)],'Enamel','d7d7cb',24)
    m.tube(add(p,(0,0,.021)),add(p,(0,0,.0217)),.883*w,'Enamel','354867',26)
    m.tube(add(p,(0,0,.0214)),add(p,(0,0,.0221)),.862*w,'Enamel','dfd9cc',26)
def cup(m,p,r=.042,pour=True):
    roller(m,p,r,.072,[(0,.664),(.035,.713),(.34,.779),(.89,.96),(1.,1.),(1.,.924),(.08,.61),(.066,.002)],'Enamel','e7d7bb',24)
    if pour:m.tube(add(p,(0,0,.054)),add(p,(0,0,.055)),r*.866,'Film','4f2c0d',37)
    for z in [.872,.939]:
        m.tube(add(p,(0,0,.072*z)),add(p,(0,0,.072*(z+.022))),(.683+.329*z)*r,'Enamel','30465d',24,caps=False)
def sticks(m,p,yaw=0,la=.22):
    f=Frame(p,yaw)
    f.box(m,(-.046,0,.009),(.024,.054,.018),'Enamel','48524e',bevel=.004)
    for d in (-1,1):f.tube(m,(-la*.5,.005*d,.034),(la*.5,.0081*d,.004),.00265,'Oiled','eccf9f',10,.004)
def carafe(m,p,c='296048',stamp='山泉',angle=0):
    # Reusable dark bottle with a pale paper label, rolled neck and metal rim.
    roller(m,p,.032,.231,[(0,.871),(.035,.996),(.614,1.),(.67,.941),(.745,.505),(.813,.445),(.941,.437),(.963,.481),(1,.406)],'BottleGlass',c,18)
    m.tube(add(p,(0,0,.038)),add(p,(0,0,.127)),.0329,'Panel','eacfa2',22,caps=False)
    m.tube(add(p,(0,0,.219)),add(p,(0,0,.233)),.0168,'Bronze','b79148',20)
    text(m,Frame(p,angle).pt(0,-.0338,.083),stamp,.028,'5a2513',0,angle,True,mat='Print')
def jug(m,p):
    roller(m,p,.075,.135,[(0,.55),(.045,.67),(.24,.924),(.39,1.),(.71,.886),(.878,.52),(.9,.479),(.925,.511),(.944,.498),(.982,.291),(1.,.053)],'Enamel','61392d',28)
    m.orb(add(p,(0,0,.139)),(.011,.011,.009),'Enamel','894e32',13,8)
    for i in range(14):
        a,b=[j*pi/14 for j in (i,i+1)]
        m.tube(add(p,(-.048-.062*sin(a),.004,.069+.038*cos(a))),add(p,(-.048-.062*sin(b),.004,.069+.038*cos(b))),.006,'Enamel','643321',9,caps=False)
    for a,b in zip([(0.,0.,.035),(.073,0,.062),(.10,0,.104)],[(.073,0,.062),(.10,0,.104),(.138,0,.126)]):
        m.tube(add(p,a),add(p,b),.019 if b[0]<.09 else .012,'Enamel','723f2a',12,.010)
def serve(m,p,angle=0):
    F=Frame(p,angle)
    bowl(m,F.pt(.011,-.015,0),.061,.06)
    cup(m,F.pt(-.116,.037,0),.039)
    sticks(m,F.pt(.015,-.139,0),angle+4.,.24)
    m.box(F.pt(.089,.013,.005),(.064,.107,.009),'Panel','d5b897',angle+3,bevel=.004)
def chilli(m,p,theta,L,shade):
    v=Frame(p,theta)
    pts=[v.pt(*a) for a in [(-.53*L,0,.002),(-.34*L,-.04*L,.003),(-.05*L,-.057*L,.0005),(.26*L,.01,.0046),(.41*L,.029*L,.014*L)]]
    r=[.0031,.0074,.0077,.0048,.0009]
    for i,(a,b) in enumerate(zip(pts,pts[1:])):m.tube(a,b,r[i],'Enamel',shade,9,r[i+1],caps=False)
    m.tube(v.pt(-.68*L,.005,.012),pts[0],.0014,'Matte','4f6225',6,.0025)
def pot(m,p,r):
    # Stainless nine-cell partition, iron pot and enamel stove.
    rng=random.Random(5216)
    m.tube(p,add(p,(0,0,.026)),r*1.15,'Metal','434543',48)
    m.tube(add(p,(0,0,.025)),add(p,(0,0,.069)),r*.774,'Oxide','ac7958',46,r*.968)
    m.tube(add(p,(0,0,.043)),add(p,(0,0,.056)),r*.917,'Trace','ff7122',48)
    roller(m,add(p,(0,0,.066)),r,.096,[(0,.795),(.15,.878),(.72,.967),(.89,1.),(1.,1.046),(.996,.974),(.911,.95),(.31,.772)],'SteelPot','8a827b',92)
    for s in (-1,1):
        for k in (-1,1):
            m.beam(add(p,(s*r*.851,k*.066,.115)),add(p,(s*(r+.056),k*.066,.124)),.017,'SteelPot','d3d1c7',height=.007,bevel=.0021)
        m.tube(add(p,(s*(r+.058),.081,.124)),add(p,(s*(r+.058),-.081,.124)),.013,'Matte','342d29',12)
    m.tube(add(p,(0,0,.133)),add(p,(0,0,.135)),r*.921,'RollingBroth','731308',92)
    for sign in [-1,1]:
        for d in [0,1]:
            x=sign*r*.314
            m.box(add(p,(x*d,x*(1-d),.142)),(.004 if d else 1.774*r,.004 if not d else 1.774*r,.023),'SteelPot','bbac98',bevel=.0011)
    from boil import seasoning
    seasoning(m,p,rng)
def deli(m,p):
    from boil import platter
    platter(m,p)
def cafe(w):
    w.mat(spec('SteelPot',rough=.284,metal=.865))
    w.mat(spec('Broth',rough=.126,metal=.0))
    w.mat(spec('RollingBroth',rough=.125,metal=0.,kind='simmer'))
    w.mat(spec('ChilliSkin',rough=.227,metal=.0,two=True))
    w.mat(spec('Beef',rough=.337,metal=.0,two=True,kind='marbled'))
    m=w.mesh('Dining_Nine','Kitchen',auto=False,cull=72.,gi=True)
    # Chamfered table, trim, patterned skirt, folding joints, gas controls.
    for x in (-.48,.48):
        for y in (-.486,.486):
            m.box((x,y,.351),(.099,.099,.702),'Oiled','cf995a',bevel=.007)
            m.box((x,y,.044),(.105,.105,.088),'Bronze','714537',bevel=.004)
    for j in [0,90]:
        F=Frame((0,0,0),j)
        for k in (-1,1):
            F.box(m,(0,k*.481,.625),(.911,.067,.157),'Beam','dda468',bevel=.009)
            F.tube(m,(-.461,k*.517,.576),(.461,k*.517,.576),.008,'Bronze','b58f56')
            F.box(m,(0,k*.486,.162),(.916,.043,.07),'Oiled',OAK,bevel=.007)
            F.box(m,(0,k*.534,.632),(.226,.041,.073),'Metal','594635',bevel=.008)
            F.tube(m,(0,k*.545,.634),(0,k*.58,.634),.025,'Bronze','cf9b5d',16)
    m.box((0,0,.711),(1.204,1.204,.063),'Polished','c8ab8a',bevel=.011)
    m.box((0,0,.754),(1.217,1.217,.036),'Oiled','ecc59d',bevel=.013)
    t=.772
    pot(m,(0,0,t),.241)
    for j in range(4):
        a=j*90;F=Frame((0,0,t),a)
        serve(m,F.pt(0,-.423,0),a)
        if j%2==0:deli(m,F.pt(.376,-.354,.001))
    carafe(m,(-.431,-.475,t),'3a5036','青梅')
    carafe(m,(-.513,-.401,t),'303530','山泉',28)
    bowl(m,(-.355,-.345,t),.081,.052)
    carafe(m,(.356,.294,t),'234e49','山泉',182)
    m.box((.373,.457,t+.06),(.192,.137,.121),'Lacquer',OAK,bevel=.005)
    m.box((.369,.438,t+.123),(.151,.027,.006),'Matte','494239',bevel=.003)
    m.quad((.301,.438,t+.123),(.442,.436,t+.123),(.431,.461,t+.188),(.308,.446,t+.162),'Silk','faf1da')
    w.freeze(m)
    m=w.mesh('Drinking_Tea','Kitchen',auto=False,cull=54.,gi=False)
    m.box((0,0,.012),(.575,.406,.024),'Lacquer','94694d',bevel=.008)
    for k in range(7):m.box((0,-.155+k*.05,.029),(.534,.044,.015),'Oiled','c59952',bevel=.003)
    jug(m,(.112,.011,.036))
    for j in range(4):
        p=(-.207+.132*(j%2),.088-.176*(j//2),.037)
        saucer(m,p,.059)
        cup(m,add(p,(0,0,.022)),.041)
    w.freeze(m)
    m=w.mesh('Chili_Vinegar','Kitchen',auto=False,cull=41.,gi=False)
    for j in range(3):
        y=.103*(j-1)
        carafe(m,(0.,y,0),('4e331a','482012','495031')[j],('花椒','陈醋','青梅')[j])
    m.tube((.103,0,0),(.103,0,.119),.037,'Enamel','794335',23,.042)
    rng=random.Random(436)
    for j in range(21):
        phi=rng.random()*6.283
        L=rng.uniform(.18,.24)
        m.tube((.103+.017*cos(phi),.017*sin(phi),.03),(.103+.048*cos(phi),.048*sin(phi),.033+L),.00275,'Beam','e1b77b',7)
    w.freeze(m)
    m=w.mesh('Floor_Service','Kitchen',auto=False,cull=47.,gi=False)
    for j in range(2):
        cup(m,(j*.093,0,0),.037,False)
    bowl(m,(.24,0,0),.073,.067)
    sticks(m,(.219,-.103,0))
    w.freeze(m)

