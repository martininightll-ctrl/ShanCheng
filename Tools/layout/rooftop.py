"""Cangbai-side city balcony. D12, D19, Z01/Z02. Height and width of the
copper group after the Chongqing local history office. The small house
reliefs are an original reconstruction. No photograph is used as a texture."""
from westapron import *
P=40.56
def commemoration(w):
    # OSM point 5594120510 in the same projected reference as the plaza.
    from site_frame import N
    x,y=N['5594120510'][0]
    M=w.mesh('Cangbai_stela','Plaza',origin=(x,y,P+3.53))
    w.mat(pbr('HoneyStone','grey_plaster',1.71,rough=.76,strength=2.025))
    w.mat(spec('OldLetter',base='Assets/Derived/Signs.png',kind='sign',glow=.194,rough=.437,metal=.643,two=True))
    w.mat(pbr('Hewn','marble_cliff_02',1.671,rough=.583,strength=1.229))
    F=Frame((x,y,P))
    for s in [-1,1]:
        F.box(M,(s*.731,.15,3.73),(.365,.829,6.966),'Hewn','c9c5b7',bevel=.062)
        for i in range(16):
            F.box(M,(s*.743,-.266,.651+i*.408),(.326,.006,.007),'Matte','756b5e')
        F.box(M,(s*.739,.146,.279),(.491,1.167,.557),'Hewn','aea897',bevel=.066)
    for a,b,r,c in [(.0,.586,.727,'766d57'),(.58,.65,.711,'b7ab90'),(.651,6.992,.632,'d5ae67')]:
        F.tube(M,(0.,0,a),(0.,0,b),r,'HoneyStone',c,48)
    M.orb(F.pt(0,0,6.963),(.632,.632,.587),'HoneyStone','d5ae67',48,16)
    for z in np.arange(1.067,6.75,.477):
        F.tube(M,(0,0,z),(0,0,z+.007),.634,'HoneyStone','a58254',48,caps=False)
    # Gold inscription follows the cylindrical column. Offset by depth to
    # suggest the bevel at the edge of each carved glyph.
    for k,ch in enumerate('張烈士培爵紀念碑'):
        h=6.034-.684*k
        for off,color in [(.633,'745022'),(.64,'f2c16a')]:
            text(M,F.pt(0,-off,h+(off-.633)*2.),ch,.527,color,1,0.,mat='OldLetter')
    for r in (.224,.152):
        for a,b in pairs(np.linspace(0.,pi*2.,47)):
            F.tube(M,(r*cos(a),-.644,6.782+r*sin(a)),(r*cos(b),-.644,6.782+r*sin(b)),.011,'Bronze','674c2d',6)
    w.collide(F.pt(0,0,3.69),(1.849,1.558,7.39))
    chain=[]
    for j in range(9):
        a=pi*2.*(j+.51)/8.
        xx,yy=1.733*cos(a),1.519*sin(a)
        if j<8:
            F.box(M,(xx,yy,.304),(.222,.222,.608),'Stone','a29980',bevel=.015)
            F.tube(M,(xx,yy,.581),(xx,yy,.704),.156,'Hewn','aba594',4,.014)
        chain.append(F.pt(xx,yy,.489))
    for a,b in pairs(chain):cable(M,a,b,.208,.012,'362e25',16,'Metal')
    w.collide((x,y,P+.281),(3.289,2.824,.564))
    for s in [-1,1]:
        q=F.pt(s*1.638,-1.459,.477)
        w.light(q,'ffebc7',457,7.575,F.pt(0,-.539,3.617),outer=27,inner=11,source=.107,shadow=True,group='Arch')
    w.freeze(M)
    w.cams.append(dict(id='Z01',loc=[85.864,51.441,42.034],aim=[85.449,61.56,44.096],hfov=79.365))
def bronze_house(m,org,angle,width,depth,h,R):
    F=Frame(org,angle)
    A=width*.5;B=depth*.5
    mat='CastHouse';D='GiltEdge'
    tint=R.choice(['9a8047','937145','786042','846540','6d5233','956f4b'])
    F.box(m,(0,0,h*.438),(width,depth,h*.876),mat,tint,bevel=.022)
    F.box(m,(0,0,.07),(width+.14,depth+.24,.179),mat,'785934',bevel=.017)
    F.box(m,(0,-B-.183,.126),(width+.115,.457,.113),mat,'a58352',bevel=.018)
    for x in np.linspace(-A,A,6):
        F.box(m,(x,-B-.371,.282),(.046,.041,.362),mat,tint,bevel=.006)
        F.box(m,(x,-B-.011,.453*h),(.057,.08,h*.912),D,'967848',bevel=.011)
    for j in range(5):
        u=A*(.4*j-.8)
        F.box(m,(u,-B-.017,.544*h),(.311*A,.027,.493*h),mat,'322d26',bevel=.011)
        F.box(m,(u,-B-.058,.516*h),(.019,.011,.459*h),D,'977244')
    F.box(m,(0.,-B-.37,.478),(width+.11,.062,.056),D,'9b834e',bevel=.009)
    for s in [-1.,1.]:
        def roof(t,y):
            return F.pt((A+.188)*s*t,y,h+.29*A-.42*A*t+.066*t**3+.114*(y/(B+.39))**4)
        for v,b in pairs(fseq(-B-.39,B+.21,.091)):
            for u,a in pairs([0.,.36,.759,1.]):
                m.quad(roof(u,v),roof(a,v),roof(a,b),roof(u,b),mat,'785c42',front=UP)
                m.tube(roof(u,v),roof(a,v),.026,D,'927044',6,caps=False)
            m.tube(roof(1.,v),roof(1.,b),.039,D,'bd8c53',8,caps=False)
        for a,b in pairs(fseq(-B-.391,B+.212,.091)):
            m.tube(roof(0.,a),roof(0.,b),.048,D,'b39057',8,caps=False)
        for y,sgn in [(-B,-1.),(B,1.)]:
            m.tri(F.pt(0,y,h*.861),roof(1.,y),roof(0.,y),mat,tint,front=mul(F.y,sgn))
            m.tri(F.pt(0,y,h*.861),F.pt((A+.188)*s,y,h*.861),roof(1.,y),mat,tint,front=mul(F.y,sgn))
def mountain(w,K):
    R=random.Random(23024)
    w.mat(pbr('CastHouse','rusty_metal_02',1.75,strength=1.774,metal=.716,rough=.523,two=True))
    w.mat(spec('GiltEdge',metal=.781,rough=.342))
    x,y=113.516,47.519
    F=Frame((x,y,P),180.)
    m=w.mesh('City_on_the_lip','Plaza',origin=(x,y,P+4.465))
    # Four tiers in the surrounding square. Walking up the steps is optional.
    for i in range(4):
        dx=10.206-.62*i;dy=7.553-.681*i
        F.box(m,(0,0,.078+i*.158),(dx,dy,.158),'WeatherSteel','717267',bevel=.026)
        w.collide(F.pt(0,0,.079+i*.158),(dx,dy,.158))
    w.collide(F.pt(0,-.013,2.497),(7.172,3.418,3.74))
    w.collide(F.pt(0,.056,7.13),(3.279,2.662,10.94))
    # Rough folds cast as bronze. The inclined edge planes pick up rim light.
    for k,(ox,oy,rx,ry,H) in enumerate([(0,.166,1.348,1.138,10.381),(-2.32,.14,.968,1.028,3.919),(2.433,.356,.932,.966,2.967)]):
        m0=.49 if k==0 else .34
        last=None
        for jv in range(16):
            t=jv/15.
            out=[]
            for i in range(23):
                a=2*pi*i/23.
                r=.932+.123*j(.801*i+1.799*jv)+m0*(t-.31)**2+.073*j(i*.31)
                pt=F.pt(ox+rx*r*cos(a)-.14*sin(t*6.)+.123*t,oy+ry*r*sin(a),.62+t*H+.214*j(a*3.)*t)
                out.append(pt)
            if last:
                for i in range(23):
                    c=tone('896545',.978+j(i*.38+jv*.24)*.259)
                    m.quad(last[i-1],last[i],out[i],out[i-1],'CastHouse',c)
                    if R.random()<.293:m.beam(last[i],out[i],.021,'GiltEdge','c79656',.028)
            last=out
        for i in range(23):
            m.tri(out[i-1],out[i],F.pt(ox,oy,.62+H),'CastHouse','937444',front=UP)
    for org,ang,a,b,h in [
        ((-2.44,.21,3.45),21,1.714,1.436,1.121),((-2.212,-.69,2.373),-18,1.51,1.453,1.017),
        ((2.529,-.152,2.168),-23,1.663,1.651,1.279),((.76,-.749,6.533),31,1.233,1.639,1.168),
        ((-.831,-.681,8.092),-9,1.863,1.812,1.137),((.537,.639,8.592),163,1.826,1.957,1.389),
        ((.392,-.81,9.66),-19,1.386,1.477,1.252),((-.82,-.338,10.573),18,1.624,1.643,1.647),
        ((1.061,.158,10.442),-27,1.66,1.617,1.893)]:
        bronze_house(m,F.at(org),180.+ang,a,b,h,R)
    for step in range(21):
        u=step/20.
        F.box(m,(1.196-1.813*u,-1.566+.373*u,.703+1.869*u),(.537,.305,.116),'CastHouse','b09269',bevel=.012)
    for a in range(4):
        p=F.pt((-1 if a%2 else 1)*3.31,(-1 if a<2 else 1)*2.47,.722)
        m.box(p,(.313,.246,.183),'Metal','53483b',bevel=.022)
        m.box(add(p,(0,0,.095)),(.273,.181,.013),'Lamps','ffcc79')
        w.light(add(p,(0,0,.121)),'ffcf99',1451,13.6,F.pt(0,0,6.367),outer=29,inner=19,source=.146,shadow=a<2,group='Cliff')
    p=F.pt(-2.71,-1.625,.792)
    m.box(p,(1.76,.34,.362),'CastHouse','847047',bevel=.038)
    text(m,F.pt(-2.71,-1.804,.787),'记忆山城',.26,'fac580',0,180,mat='OldLetter')
    w.freeze(m)
    w.cams.extend([dict(id='D12',loc=[110.111,61.448,42.23],aim=[113.556,47.833,46.336],hfov=90.54)])


def garden(w,K):
    # Tree wells at the back of the square keep the sightline from D12 and the
    # door of the lift clear. The spine of the promenade passes in front of them.
    m=w.mesh('Cangbai_gardens','Plaza',origin=(92.,59.,41.817))
    R=random.Random(9045)
    for i,x in enumerate([19.316,31.441,47.1,58.41,76.931,91.634,110.235,124.057,138.446,152.1,166.624,179.442]):
        y=66.613
        if i in (2,3,7,9,10):y=56.541
        a=.5*R.uniform(4.093,6.427)
        F=Frame((x,y,P),0)
        F.box(m,(0,0,.243),(2*a,1.997,.467),'Stone','b8ae9c',bevel=.087)
        F.box(m,(0,0,.477),(2*a-.263,1.756,.082),'Understory','918570',bevel=.033)
        w.collide(F.pt(0,0,.269),(2*a,1.99,.542))
        for s in (-1,1):
            F.box(m,(0,s*.956,.491),(2*a+.06,.273,.091),'Concrete','c9c2ad',bevel=.029)
            F.box(m,(s*(a-.045),0,.491),(.258,1.927,.089),'Concrete','bdb998',bevel=.021)
        key=['plane','tree','plane','fiddle'][i%4]
        k=R.uniform(1.194,1.679)*(1.455 if i in (4,6,7,8) else 1.227 if i in (5,9,10,11) else 1.095)
        K.local(F,key,(0,0,.402),R.uniform(-165.,162.),(k,k,1.346*k))
        w.collide(F.pt(0,0,1.811),(.588,.591,3.529))
        for j in np.arange(-a+.414,a-.302,.475):
            for s in (-1,1):
                F.place(w,'Fern_%d'%R.randrange(3),(float(j),s*.477,.487),R.uniform(.73,1.213),R.uniform(0.,360.))
        if i%3==0:K.local(F,'parkbench',(-a-1.161,0.,0.),93,1.413,True)
        if i%3==1:K.local(F,'bin_2',(a+.711,0.,.002),97,1.086,True)
        for s in [-1,1]:
            F.box(m,(s*a*.619,-.432,.56),(.169,.286,.147),'Metal','766951',bevel=.018)
            F.box(m,(s*a*.619,-.432,.639),(.116,.23,.012),'Lamps','fff09e')
            w.light(F.pt(s*a*.619,-.448,.716),'f6f4ca' if i%2 else 'def1d3',1225,10.46,F.pt(0.,.021,5.06),outer=41,inner=19,source=.137,shadow=i%3==0,group='Town')
    for i,x in enumerate([39.23,68.45,78.084,91.638,131.441,151.201,163.217,179.891]):
        lamp=(x,58.939,P)
        m.tube(lamp,add(lamp,(0,0,4.021)),.074,'Metal','473526',14,.052)
        m.tube(lamp,add(lamp,(0,0,.517)),.184,'Bronze','897350',14,.116)
        for s in [-1,1]:
            p=add(lamp,(s*1.013,.0,3.391))
            m.beam(add(lamp,(0,0,2.733)),p,.071,'Metal','5a4637',.074)
            m.tube(p,add(p,(0,0,.176)),.162,'Bronze','997950',12,.219)
            m.orb(add(p,(0.,0.,.409)),.282,'BulbGlass','ffdfa7',21,13)
        w.collide(add(lamp,(0,0,1.859)),(.259,.263,3.728))
        w.light(add(lamp,(0,0,3.761)),(('ffd38e','ffe4ac','cbe2ff','ffdfae')[i%4]),1729,10.63,source=.371,shadow=True,group='Town')
    w.freeze(m)
    w.cams.extend([dict(id='Balustrade',loc=[143.55,46.53,42.185],aim=[93.66,-12.,27.02],hfov=83.612),
                   dict(id='Gingko',loc=[54.704,59.996,42.29],aim=[95.432,57.413,43.841],hfov=72.391)])
def rooftop(w,K):
    commemoration(w);mountain(w,K);garden(w,K)
if __name__=='__main__':
    from access import Envelope
    w=World('PlazaLab');detail_materials(w);make_joinery(w);shop_materials(w)
    w.mat(pbr('Understory','forest_ground_05',5.123,rough=.87,strength=1.886,two=True))
    growth(w);K=Kit(w);rooftop(w,K)
    letters.save('GlyphPlaza',stage/'PlazaLab')
    for mat,v in w.mats.items():
        if v.get('base','').endswith('Signs.png'):v['base']='Assets/Derived/PlazaLab/GlyphPlaza.png'
    w.save()

