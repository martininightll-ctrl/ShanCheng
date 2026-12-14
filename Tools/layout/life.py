"""Chongqing streets in use. Day and night traffic, brollies, personal belongings and hand props."""
from streets import *
from scans import car,Source,assignmodel,cycles,car_ids
from story import pavement,bank,upper,gallery,people
def carsurface(m):
    # Locate the front/rear skin at (side, height) in the original silhouette by ray/triangle tests.
    xyz=np.frombuffer(bytes(m.verts),dtype='<f4').reshape(-1,9)[:,:3]
    I=np.vstack([np.array(a).reshape(-1,3) for a in m.faces.values()])
    tri=xyz[I]
    xyz0=tri[:,0,:]
    A=tri[:,1,:]-xyz0;B=tri[:,2,:]-xyz0
    area=A[:,1]*B[:,2]-A[:,2]*B[:,1]
    den=np.where(abs(area)<1e-9,1.,area)
    def trace(s,y,z):
        Y=y-xyz0[:,1];Z=z-xyz0[:,2]
        u=(Y*B[:,2]-Z*B[:,1])/den
        v=(A[:,1]*Z-A[:,2]*Y)/den
        mask=(u>=-.001)&(v>=-.001)&(u+v<1.001)&(abs(area)>1e-9)
        xs=xyz0[mask,0]+u[mask]*A[mask,0]+v[mask]*B[mask,0]
        return float(max(xs*s))*s if len(xs) else float(xyz[:,0].max())*s
    return trace
def trim(m,dims,i):
    L,W,H=map(float,dims);hit=carsurface(m)
    if i==4:
        from vsign import wrap
        wrap(m,i)
    # Fictional maker's metal accent over each badging location. The vehicle shape is measured
    # separately at each control point to keep the daytime running lights on the bumper.
    front=[.702,.695,.619,.655,.721,.665,.662,.738,.62,.62][i]
    for s in [-1,1]:
        z=front if s>0 else H*.548
        for b in [-1,1]:
            def lens(f,zoff,side=.0):
                yy=W*b*(.233+f*.151)
                zz=z+zoff+(.023 if s<0 else .067)*f*f
                return (hit(s,yy,zz)+s*(.011+side),yy,zz)
            for h,off,mat,tint in [(.045,-.004,'Metal','4b5055'),(.024,.011,'Strip', 'effcff' if s>0 else 'ff1813'),(.010,.018,'Pearl','d6ecff' if s>0 else 'fa2106')]:
                for f,g in pairs(fseq(0,1,.20)):
                    m.quad(lens(f,-h,off),lens(g,-h,off),lens(g,h,off),lens(f,h,off),mat,tint,front=(s,0,0))
            m.orb(lens(.715,.003,.017),(.032,.063,.041),'Pearl','edf7ff' if s>0 else 'ff240a',9,6)
            yy=.317*W*b;zz=.347
            if s<0:
                m.box((hit(s,yy,zz)-.008,yy,zz),(.033,.159,.029),'Warm','e6280e',bevel=.01)
        az=z+.015 if s>0 else H*.531
        x=hit(s,0.,az)+s*.005
        m.box((x,0.,az),(.042,.157,.124),'Enamel','354451',bevel=.019)
        for j in [-1,1]:
            m.beam((x+s*.023,j*.055,az-.023),(x+s*.023,0,az+.039),.013,'Metal','d4cfbf',.019)
        # Fictional district plate. Text is generated from the same glyph atlas as the shop fronts.
        zz=.413 if s>0 else .485
        q=max(hit(s,y,zz)*s for y in [-.18,0,.18])*s
        x=q+s*.011
        m.box((x,0,zz),(.041,.47,.153),'Metal','1f2124',bevel=.008)
        colour='426ca4' if i not in (0,7,8) else '53ac91'
        m.box((x+s*.022,0.,zz),(.007,.447,.136),'Enamel',colour,bevel=.003)
        text(m,(x+s*.028,0.,zz),'渝·雾'+str(1062+i*483),.097,'e3eeef',2,s*90,width=.395,mat='Print')
def route(w,key):
    pts=np.array(next(s for s in w.reroutes if s['id']==key)['points'])
    D=distlist(pts)
    def sample(s,off=0.):
        i=max(1,min(len(pts)-1,bisect_right(D,s)))
        U=pts[i-1];V=pts[i];T=V-U
        p=U+(s-D[i-1])/(D[i]-D[i-1])*T
        angle=atan2(T[1],T[0])
        p+=np.array((-sin(angle)*off,cos(angle)*off,0))
        return [round(float(k),4) for k in p],round(degrees(angle),3)
    return D[-1],sample
def traffic(w):
    rng=random.Random(1544)
    vehicles={}
    flow=[]
    from wharf import bd
    traffic_lanes=[('r00',64,6.76),('r12',73,6.09),('r10',71,6.81),('u0',16,6.84),('u2',15,6.92)]
    # Existing bridge is scenery over the play area. Deck and traffic use
    # the same projected axis. No link to a second area is generated.
    for j,x in enumerate([-6.08,-2.31,2.38,6.09]):
        key='span'+str(j)
        samples=fseq(-713.,45.5,6.3)
        if x>0.:samples.reverse()
        path_feature(w,key,[bd(y,x,.018) for y in samples],'scenery')
        traffic_lanes.append((key,[14,11,14,12][j],9.9 if j in [1,2] else 8.75))
    for key,count,v in traffic_lanes:
        length,sample=route(w,key)
        for i in range(count):
            K=rng.choices([0,1,2,3,4,5,6,7,8,9],[3,4,8,3,3,6,2,5,5,2])[0]
            if K not in vehicles:
                m,dims=car(w,K)
                trim(m,dims,K)
                vehicles[K]=(m,tuple(map(float,dims)))
                w.freeze(m)
            m,d=vehicles[K]
            idx=len(w.groups[m.name]['instances'])
            s=round((i+rng.uniform(.364,.643))*length/count,3)
            p,yaw=sample(s)
            sz=rng.uniform(.985,1.015)
            w.place(m,p,yaw=yaw,scale=sz)
            flow.append(dict(track=key,car=K,index=idx,s=float(s),speed=round(v*rng.uniform(.917,1.31),3),
                length=round(d[0]*sz,3),width=round(d[1]*sz,3),scale=round(sz,4),offset=0.))
    w.play['flow']=flow
def brolly(w,kind):
    if not kind:w.mat(spec('RainSilk',rough=.33,metal=.057,two=True))
    suffix=str(kind) if kind else ''
    m=w.mesh('BambooParasol'+suffix,'Personal',auto=False,nanite=False,gi=False,tag='Move_Umbrella'+suffix,cull=88)
    rib=[8,10,8,12,8][kind]
    radius=[.593,.628,.538,.594,.616][kind]
    fall=[.154,.147,.186,.17,.163][kind]
    silk=[('384f6e','23425b','344256','253c54','c3c3ae'),('292936','252635','302e38','232531','242738'),('714b43','863d40','7d3f49','653732','bba498'),('bf965d','dbb070','e5bf73','dbb571','713b20'),('325651','3a6066','4b787a','3d6968','315c58')][kind]
    m.tube((0,0,-.147),(0,0,.859),.007,'Metal','717477',10)
    m.tube((0,0,-.131),(0,0,.069),.016,'Enamel','4d372a',14)
    m.tube((0,0,.824),(0,0,.911),.009,'Metal','b09562',10)
    m.orb((0,0,.915),.012,'Bronze','efc98c',10,5)
    for i in range(rib):
        a=2*pi*i/rib;b=a+2*pi/rib
        def v(f,t,h=0):
            u=(1.-f)*cos(a)+f*cos(b)
            k=(1.-f)*sin(a)+f*sin(b)
            bulge=sin(f*pi)
            return (radius*t*u,radius*t*k,.871-.086*t-fall*t*t+.027*t*t*bulge+.003*sin(f*4*pi+t*2)*t*t+h)
        for s,t in pairs([0.,.155,.342,.507,.681,.827,.941,.979,1.]):
            m.tube(v(0,s,-.012),v(0,t,-.012),.0036,'Metal','5e5e59',6,caps=False)
            for j,k in pairs([0.,.18,.32,.5,.68,.82,1.]):
                shade=silk[i%4]
                if s>=.941:shade=silk[4] if s>.95 or kind==3 else tone(silk[0],1.42)
                if s==0:m.tri(v(j,s),v(j,t),v(k,t),'RainSilk',shade,front=UP)
                else:m.quad(v(j,s),v(j,t),v(k,t),v(k,s),'RainSilk',shade,front=UP)
        m.tube((0,0,.565),v(0,.517,-.01),.003,'Metal','8c8987',7)
        m.orb(v(0,1),.009,'Bronze','bfa377',8,5)
    w.freeze(m)
    return m
def pavement_life(w):
    rng=random.Random(83925)
    canopies=[brolly(w,k) for k in range(5)]
    pedestrians=[]
    for key,count in [('street',24),('river',19),('gallery',14),('city',15)]:
        length,sample=route(w,key)
        for i in range(count):
            s=(i+rng.uniform(.09,.93))*(length-6)/count+2
            sign=1 if i%4 in (1,2) else -1
            lane=sign*rng.uniform(.18,.738)
            if key=='gallery':lane*=.61
            if key=='river':lane=lane*.83+.22
            if key=='street' and 128<s<153:s+=(-1.7 if s<138 else 2.44)
            p,yaw=sample(s,lane)
            if min(np.linalg.norm(np.subtract(d['p'],p)) for d in people()+[{'p':w.play['start']}])<1.6:
                s-=2.7;p,yaw=sample(s,lane)
            model=rng.choice([2,3,6,12])
            if (i+len(key))%3!=1:
                model={2:27,3:(26 if i%2 else 28),6:6,12:29}[model]
            chat=rng.choice([0,2,4,6,9] if model in (6,12,29) else [1,3,5,7,8,10,11])
            umbrella=-1
            canopy=[1,1,2,0,3,4,1,0,2,0,4,1][(i*5+len(key))%12]
            umbrellas=canopies[canopy]
            if key!='gallery' and rng.random()>.182:
                umbrella=len(w.groups[umbrellas.name]['instances'])
                w.place(umbrellas,add(p,(0,0,-48.)),scale=.01)
            pedestrians.append(dict(track=key,model=model,p=p,yaw=yaw+(180 if sign<0 else 0),s=round(float(s),3),lane=round(lane,3),
                sign=sign,pace=round(rng.uniform(.883,1.568),3),scale=round(rng.uniform(.953,1.057),3),woman=model in (6,12,29),chat=chat,umbrella=umbrella,canopy=canopy))
    w.play['pedestrians']=pedestrians
def wicker(m,p,r,h,seed,packed=True):
    rng=random.Random(61217+seed)
    def v(z,a,b=0):
        rr=r*(.821+.179*z+.044*sin(z*pi))+b
        return add(p,(rr*cos(a),rr*sin(a),h*z))
    levels=[(0,.035),(0,.825),(.17,.913),(.91,1.),(1.,1.026),(1.,.947),(.06,.77),(.06,.03)]
    roller(m,p,r,h,levels,'Lacquer','af8450',32)
    for k in range(20):
        a=pi*k/10
        m.tube(v(.01,a,.004),v(1.02,a,.007),.0071,'Lacquer','ebc483',7)
    for k in range(17):
        z=k/17
        c=rng.choice(['dfa965','edb776','d09d5e','cc9952'])
        for j in range(20):
            a=pi*j/10
            m.tube(v(z,a,.009 if (k+j)%2 else .002),v(z,a+pi/10,.002 if (k+j)%2 else .009),.0078,'Lacquer',c,5,caps=False)
    for j in range(36):
        a=pi*j/18
        m.tube(v(1,a,.001),v(1,a+pi/18,.001),.013,'Lacquer','e7bb82',7,caps=False)
    if packed:
        m.tube(add(p,(0,0,.58*h)),add(p,(0,0,.66*h)),r*.938,'Lacquer','502b21',18)
        for k in range(46):
            a=rng.random()*2*pi;rr=rng.random()**.49*(r-.028)
            q=add(p,(cos(a)*rr,sin(a)*rr,h*(.732+rng.random()*.237)))
            m.orb(q,rng.uniform(.031,.061),'Enamel',rng.choice(['aa2b12','dc5325','de841c','943819','bc381f']),9,6)
def errands(w):
    from bundles import paper_loop,carryout
    carryout(w)
    m=w.mesh('ShoulderPole','Personal',auto=False,tag='Move_Pole',gi=False,cull=98.)
    X=fseq(-1.012,1.012,.115)
    def pos(x,z=0.):return (x,0.,-.068*x*x+z)
    for a,b in pairs(X):
        m.tube(pos(a),pos(b),.026,'Lacquer','e5b46c',12,.0256)
    for a in [0.,-.92,.92,.28,-.28]:
        for j in range(-4,5):
            x=a+j*.0055
            m.tube(pos(x),pos(x+.0045),.029,'Panel','6b513b' if a==0 else '984824',13)
    for s in [-1,1]:
        x=s*.905
        for y in [-1,1]:
            for u in [-1,1]:
                m.tube(pos(x), (x+u*.147,.164*y,-.72),.0056,'Lacquer','ad8761',7)
        wicker(m,(x,0,-1.018),.223,.313,s)
    w.place(m,add(people()[0]['p'],(0,0,1.292)),yaw=-136)
    w.freeze(m)
    for tag,p in [('pepper',pavement(115.48,-.79)),('ticket',bank(63.78,1.42))]:
        m=w.mesh('Hand_'+tag,'Personal',auto=False,tag='Move_'+tag,cull=71.)
        if tag=='pepper':
            paper_loop(m,True)
            m.box((0,0,.103),(.309,.207,.19),'Panel','d39b58',bevel=.013)
            m.box((.024,0,.105),(.011,.21,.198),'Silk','b92614',bevel=.004)
            m.box((0,0,.105),(.318,.011,.196),'Silk','be2a12',bevel=.004)
            m.box((.013,-.108,.107),(.124,.006,.15),'Panel','ae2913')
            text(m,(.013,-.113,.107),'花椒',.066,'ffeabc',0,0,True,mat='Print')
            w.place(m,add(p,(0,0,.302)),yaw=-7)
            basket=w.mesh('Panier','Personal',origin=p)
            wicker(basket,p,.244,.336,33,False)
            basket.tube(add(p,(0,0,.259)),add(p,(0,0,.302)),.218,'Panel','74442d',24)
            w.freeze(basket)
        else:
            m.box((0,0,.013),(.143,.102,.022),'Enamel','b52919',bevel=.006)
            m.box((.035,0,.025),(.103,.081,.002),'Panel','f3e8d6')
            m.box((-.008,0,.027),(.081,.101,.005),'Silk','bf2717')
            m.box((-.024,0,.032),(.027,.021,.007),'Metal','cca876',bevel=.002)
            w.place(m,add(p,(0,0,.003)),yaw=36)
        w.freeze(m)
def life(w):
    from rims import rolling_stock
    rolling_stock(w)
    traffic(w)
    pavement_life(w)
    errands(w)
    from pageant import stroll
    stroll(w)
    print('Street life',len(w.play['flow']),'cars',len(w.play['pedestrians']),'passersby',flush=True)
if __name__=='__main__':
    w=World('life')
    route_export(w)
    life(w)
    w.save()

