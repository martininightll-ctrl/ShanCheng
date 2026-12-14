"""Printed packets, crimped edges, turned soda bottles and sloping magazine rows.
All artwork shares the same atlas. The geometry is instanced on the shelves.
"""
from craft import *
from bazaartype import PRODUCTS
from tableware import bowl,cup,chilli,sticks
def artwork(w):
    w.mat(spec('Vitrine',rough=.106,metal=.068,two=True,kind='vitrine'))
    w.mat(spec('Packet',stage/'Pantry.png',rough=.373,metal=.014,strength=1.14,two=True))
    w.mat(spec('Foil',stage/'Pantry.png',rough=.268,metal=.225,strength=1.22,two=True))
    w.mat(spec('ShelfSign',stage/'Pantry.png',rough=.37,glow=.52,strength=1.12,two=True))
    w.mat(spec('DeliTub',rough=.189,metal=.282))
    w.mat(spec('Newsprint',base=stage/'Signs.png',kind='sign',glow=.015,rough=.677,two=True))
    for path in (stage/'Stockprints').glob('*.jpg'):
        w.mat(spec(path.stem,path,strength=1.06,rough=.328,two=True,glow=.835))
def uv(k,u,v):
    return ((k%8+.014+u*.972)/8,(k//8+.007+v*.986)/4)
def label(m,F,p,width,height,k,mat='Packet',tint='ffffff'):
    W=width*.5;H=height*.5
    pts=[F.at(add(p,q)) for q in [(W,0,-H),(-W,0,-H),(-W,0,H),(W,0,H)]]
    uvs=[uv(k,a,b) for a,b in [(0,1),(1,1),(1,0),(0,0)]]
    m.quad(*pts,mat,tint,uv=uvs,front=F.front())
def atlaspack(m,F,k,r):
    w=.148;h=.223;d=.042
    tint=PRODUCTS[k][3];flop=r.uniform(-.013,.015);dye=tone('ffffff',r.uniform(.956,1.))
    zz=[0,.022,.042,.105,.277,.512,.768,.932,.95,.978,1.]
    size=[.23,.272,.37,.68,.93,1.,.84,.321,.142,.064,.055]
    for sign in [-1,1]:
        points=[];indices=[];tex=[]
        n=18
        for j,t in enumerate(zz):
            for i in range(n+1):
                u=i/n;x=2*(u-.5)
                bulge=(max(.0,1.-abs(x)**2))**.366
                width=.5*w*(1.-.127*size[j])
                bend=.0064*sin(k+1.46*x+.28*sin(k*t))*t
                ripple=.0015*sin(33.*x+t*.73+k)+.002*sin(10.*x-1.6*t+k)*(1.-size[j]*.8)
                crimp=.00118*((i%2)*2-1) if j in [0,1,9,10] else 0.
                pt=(x*width+flop*t*.45,sign*(.001+d*.59*size[j]*bulge)+bend+ripple+crimp,
                   t*h+(t**4)*(.0037*sin(6.*x+k)+.008*x)+(.0014*(i%2) if j in (0,10) else 0))
                points.append(F.at(pt))
                tex.append(uv(k,u if sign>0 else 1.-u,1.-t))
                if i<n and j<len(zz)-1:
                    a=j*(n+1)+i
                    indices.extend([(a,a+1,a+n+2),(a,a+n+2,a+n+1)])
        p=np.array(points);f=np.array(indices)
        if sign>0:f=f[:,[0,2,1]]
        normal=np.zeros_like(p);a,b,c=p[f].transpose(1,0,2)
        face=np.cross(b-a,c-a)
        for ids in f.T:np.add.at(normal,ids,face)
        normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1.e-12)
        m.addraw('Foil' if k%3!=1 else 'Packet',p,normal,np.array(tex),np.tile(col(dye),(len(p),1)),f)
    for i in [0,n]:
        for j in range(len(zz)-1):
            a=j*(n+1)+i;b=a+n+1
            o=mul(F.y,-.0022)
            m.quad(p[a],p[b],add(p[b],o),add(p[a],o),'Panel',tint,front=mul(F.x,1 if i else -1))
def drink(m,F,k,r):
    c,ink,trim=PRODUCTS[k][3:6]
    h=.211 if k!=17 else .181
    rb=.033
    body=('c3bc79','471e10','9f8734','b7d1dc','df6711','552114','5d1b13','ddbd7e')[(k-16)%8]
    roller(m,F.o,rb,h,[(0,.02),(.008,.811),(.035,.971),(.087,1.),(.119,.914),(.132,.934),(.149,1.),(.153,.953),
        (.621,.961),(.634,1.),(.655,.968),(.681,1.),(.707,.935),(.735,.974),(.77,.923),(.829,.678),(.876,.493),
        (.901,.433),(.929,.459),(.952,.391),(1.,.388)],'DeliTub',body,24)
    roller(m,F.pt(0,0,h*.934),rb*.496,h*.087,[(0,.947),(.143,1.),(.25,.873),(.35,.964),(.875,.979),(1,.831),(1,.002)],'Enamel',trim if k%2 else c,20)
    # Wrap the printed label with two front and two rear panels.
    N=12
    for section in range(3):
        for i in range(N):
            row=[];UV=[];normals=[]
            for t,hp in [(i/N,.152),((i+1)/N,.152),((i+1)/N,.631),(i/N,.631)]:
                ang=2*pi*(section+t-.5)/3
                x,y=sin(ang),-cos(ang)
                row.append(F.pt(rb*.991*x,rb*.991*y,h*hp))
                UV.append(uv(k,1.-t,1. if hp<.3 else 0.))
                normals.append(add(mul(F.x,x),mul(F.y,y)))
            m.quad(*row,'Packet','ffffff',uv=UV,normals=normals,front=norm(add(normals[0],normals[1])))
def boxprint(m,F,k,d=.082,h=.205,width=.123):
    cl=PRODUCTS[k][3]
    F.box(m,(0,0,h*.5),(width,d,h),'Charcoal',cl,bevel=.0025)
    label(m,F,(0,-.5*d-.0004,h*.5),width-.003,h-.003,k)
    for a in [-1,1]:
        F.box(m,(a*width*.5,0,h*.327),(.0013,d-.009,.034),'Matte',PRODUCTS[k][4],omit='TD')
        F.box(m,(a*width*.5,0,h*.863),(.0016,d-.01,.007),'Bronze','c78643',omit='TD')
    F.box(m,(0,.02*d,h),(.77*width,.025,.001),'Panel',PRODUCTS[k][5])
def shelfset(w):
    artwork(w);r=random.Random(3223)
    # Three quarter metre units can be carried by a trolley or an upright display.
    # Each record has a 73 x 23 x 24 cm maximum envelope.
    for a in range(20):
        m=w.mesh(f'Grocer_{a}','Markets',auto=False,cull=66.,gi=False)
        if a>=16:
            for y in [-.06,.028]:
                for j in range(5):
                    k=(24,28,0,8)[a-16]+(j+int(y>0))%4
                    F=Frame((.143*(j-2),y,0),r.uniform(-4,4))
                    boxprint(m,F,k,d=.077,h=.197+.023*(a==16))
        elif a>=10:
            for j in range(9):
                k=16+((a-10)*2+j//4)%8
                for y in [-.063,.016]:
                    if r.random()<.094 and y<0:continue
                    F=Frame((.08*(j-4),y+r.uniform(-.005,.005),0),r.uniform(-24,21))
                    drink(m,F,k,r)
        else:
            for j in range(5):
                for b,y in enumerate([-.061,.021]):
                    if b==0 and r.random()<.085:continue
                    k=(a%4)*4 if a<8 else (24 if a==8 else 28)
                    k+=(1*(j>=3)+2*int(a>=4)+a+b)%4
                    F=Frame(((j-2)*.144+r.uniform(-.003,.003),y+r.uniform(0,.013),0),r.uniform(-9,12))
                    atlaspack(m,F,k,r)
        w.freeze(m)
    # Metal and wicker bakery trays.
    recipe(w,r)
def recipe(w,r):
    for idx,(dough,crust) in enumerate([('dda757','b25e25'),('f7d492','dfa048'),('ce8038','843716')]):
        m=w.mesh('DimSum%d'%idx,'Markets',auto=False,gi=False,cull=54.)
        m.box((0,0,.009),(.421,.297,.018),'DeliTub','91877b',bevel=.006)
        for s in [-1,1]:
            m.box((s*.21,0,.024),(.008,.299,.041),'Metal','d4bf9f',bevel=.003)
            m.box((0,s*.147,.024),(.418,.008,.039),'Metal','cabfae',bevel=.003)
        m.box((0,0,.019),(.396,.267,.006),'Silk','e4cbaa',bevel=.002)
        for i in range(4):
            for j in range(3):
                if idx==2 and (i,j) in [(1,0),(3,1),(3,0)]:continue
                x=(i-1.5)*.097+r.uniform(-.004,.004);y=(j-1)*.087+r.uniform(-.003,.003)
                p=(x,y,.021)
                size=r.uniform(.036,.043)
                roller(m,p,size,size,
                  [(0,.06),(.01,.671),(.074,.914),(.166,.943),(.249,1.),(.464,.922),(.561,.98),
                   (.756,.871),(.831,.72),(.923,.681),(.998,.14),(1.,.01)],'Matte',tone(dough,r.uniform(.76,1.)),24)
                top=add(p,(0,0,size*.927))
                m.orb(top,(size*.63,size*.642,.0054),'Enamel',crust if idx!=1 else 'e89a40',17,7)
                for g in range(8 if idx!=1 else 3):
                    q=(r.uniform(-.015,.015),r.uniform(-.015,.015),.0047)
                    m.orb(add(top,q),(.00093,.00235,.0007),'Matte','3a2419' if idx==2 else 'eed3a5',5,3)
        w.freeze(m)

