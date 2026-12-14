"""Small leaf structures: separate shoots, midribs, folded leaf edges and fans.
Larger species are 3D Poly Haven scans, their roots aligned at ground contact."""
from limestone import *
def leaf(m,origin,target,width,facing,tint,sag=.044,curl=.22):
    a=unit(origin,target)
    b=norm(cross(a,facing));N=norm(cross(b,a))
    if dot(N,facing)<0:N=mul(N,-1)
    start=None
    for i,t in enumerate([0.,.212,.491,.799,1.]):
        base=add(mix(origin,target,t),(0,0,4*sag*t*(1.-t)))
        k=.015+sin(pi*t)**.812*(1.068-.189*t)
        shade=tone(tint,.69+.322*t)
        axis=add(b,mul(N,curl*(t-.317)))
        center=add(base,mul(N,k*width*.121))
        now=(add(base,mul(axis,k*width)),center,add(base,mul(axis,-k*width)))
        if start:
            for j in [0,1]:
                m.quad(start[j],now[j],now[j+1],start[j+1],'Blade',shade,front=N,colors=[prior,shade,shade,prior])
        prior=shade;start=now
def ivy_leaf(m,p,tip,wid,facing,r):
    """UVs sample unique leaves within island_tree_01's colour,
    normal and ORM set. The mesh follows both lobes at the stem,
    the vein and wavy perimeter; it doesn't use a rectangular card."""
    a=unit(p,tip)
    b=norm(cross(a,facing));n=norm(cross(b,a))
    if dot(n,facing)<0:n=mul(n,-1.)
    skew=r.uniform(-.22,.23);curl=r.uniform(-.59,.85);fold=r.uniform(.114,.315)
    seed=r.uniform(.544,1.048)
    tint=r.choice(['e1eae5','f0f5be','edf9ff','efffff','ebebce','eef2ea'])
    w=wid*r.uniform(.782,1.115)
    # Sample from petiole to point, with separate widths either side of the vein.
    scans=[
      [(120.,89.,3.,3.),(112.,86.9,8.,10.),(101.,84.5,16.,16.),(85.,82.8,24.,21.),(64.,81.5,24.,25.),(44.,83.5,21.,24.),(25.,87.,12.,12.),(10.,91.2,.8,.9)],
      [(126.,29.,2.,2.),(114.,27.,9.,10.),(100.,25.8,12.,15.),(81.,25.,16.,17.),(59.,25.1,15.,17.),(40.,25.8,11.,13.),(22.,27.9,6.,9.),(11.,29.8,1.,1.)],
      [(115.,197.,1.,1.),(104.,196.,6.,8.),(96.,194.,11.,13.),(82.,193.,15.,16.),(66.,193.,16.,16.),(48.,193.,14.,17.),(30.,191.,9.,10.),(22.,190.,1.,1.)],
      [(116.,248.,1.,1.),(107.,247.,4.,6.),(98.,246.,8.,11.),(73.,244.,11.,15.),(54.,242.,11.,17.),(37.,240.,8.,16.),(23.,237.,4.,10.),(13.,235.,.65,1.2)]]
    scan=r.choice(scans)
    first=scan[0][0];length=first-scan[-1][0]
    maxw=max(max(u[2:]) for u in scan)
    old=None
    for k,(sy,sx,wa,wb) in enumerate(scan):
        t=(first-sy)/length
        mid=add(mix(p,tip,t),add(mul(b,skew*w*sin(pi*t)),mul(n,w*(.18+.314*curl)*sin(3.72*t))))
        points=[];normals=[];uv=[]
        for d in (-wa,0.,wb):
            v=d/maxw
            sail=(curl*(t-.413)*v-fold*abs(v)+.071*sin(k*2.)*v)
            points.append(add(mid,add(mul(b,v*w),mul(n,sail*w))))
            normals.append(norm(add(n,add(mul(b,(fold*v-curl*(t-.4))*.88),mul(a,.36*(t-.47))))))
            uv.append(((sx+d)/332.,sy/332.))
        shade=tone(tint,(.72+.28*t)*seed)
        if old:
            for j in (0,1):
                ids=(j,j,j+1,j+1)
                m.quad(old[j],points[j],points[j+1],old[j+1],'Tree_plane_M1',shade,
                       [prior[j],uv[j],uv[j+1],prior[j+1]],front=n,
                       normals=[oldn[j],normals[j],normals[j+1],oldn[j+1]],colors=[col0,shade,shade,col0])
        old=points;oldn=normals;prior=uv;col0=shade

def growth(w):
    w.mat(spec('Blade',rough=.637,kind='leaves',two=True))
    for i in range(3):
        name='Creeper_%d'%i
        m=w.mesh(name,'Foliage',auto=False,cull=103. if i==1 else 181.,gi=False,nanite=True)
        rng=random.Random(14141+i); leaves=random.Random(7391+i)
        for k in range(9):
            a=(k-4.)*.061
            l=rng.uniform(.418,1.447)
            last=(a,.0,0.)
            n=round(l*12.4)
            for j in range(n):
                u=(j+1)/n
                p=(a+rng.uniform(-.052,.052)+.188*sin(i*pi+k+u*2.632)*u,-.176*u-.181*sin(u*2.72)-rng.uniform(.0,.066),-l*u)
                m.tube(last,p,.0043*(1.-.593*u),'Beam','a89349',5,caps=False)
                for s in [-1,1]:
                    if u>.913 and rng.random()<.406:continue
                    amp=rng.uniform(.082,.149)*(1.-.364*u)
                    tip=add(p,(s*amp,rng.uniform(-.121,-.024),rng.uniform(-.157,.016)))
                    c=rng.choice(['335323','365823','465e22','2e4622','3d692a','5f7624','637129','435c1b'])
                    ivy_leaf(m,p,tip,.449*amp,(leaves.uniform(-.31,.31),-.81,leaves.uniform(.01,.591)),leaves)
                last=p
        w.freeze(m)
    # Ground fans, clustered grasses and ferns in front of the lower terrace.
    for i in [0,1,2]:
        m=w.mesh('Fern_%d'%i,'Foliage',auto=False,cull=92.,gi=False)
        rng=random.Random(262+i)
        for k in range(61):
            a=k*2.399963
            r=rng.uniform(.018,.331)
            p=(r*cos(a),r*sin(a),.0)
            b=a+rng.uniform(-.855,.855)
            d=rng.uniform(.104,.343)
            q=add(p,(d*cos(b),d*sin(b),rng.uniform(.068,.223)+.174*(1-r/.334)))
            c=tone(rng.choice(['364715','596a22','617f21','819536','7b8a34','98a844','718941','42552a']),rng.uniform(.79,1.15))
            leaf(m,p,q,rng.uniform(.016,.044),(cos(b),sin(b),.511),c,.122,rng.uniform(-.48,.481))
        w.freeze(m)
    m=w.mesh('Windmill_Palm','Foliage',auto=False,cull=193.,gi=False)
    rng=random.Random(8335)
    for k in range(24):
        u=k/24.
        m.tube((.11*u*u,0,u*2.317),(.11*(u+.042)**2,0,(u+.055)*2.317),.121-.032*u,'Beam','968058',12,.093-.027*u,caps=False)
    for k in range(29):
        a=k*2.399963;tilt=.32+1.09*(k/28.)+rng.uniform(-.117,.16)
        origin=(.114,0.,2.226)
        F=Frame(origin,degrees(a))
        reach=rng.uniform(.642,1.011)
        palm=F.pt(reach*cos(tilt),0.,reach*sin(tilt))
        c=rng.choice(['759549','4a713a','547037','416825','325621','879d31','708645'])
        m.tube(origin,palm,.021,'Blade','627039',6,.01,caps=False)
        for j in range(-13,14):
            phi=j*.099
            l=rng.uniform(.733,1.)*(1.-.143*abs(j)/13.)
            angle=tilt-.38+rng.uniform(-.144,.126)
            v=F.pt(reach*cos(tilt)+l*cos(phi)*cos(angle),l*sin(phi),reach*sin(tilt)+l*cos(phi)*sin(angle)-.327)
            leaf(m,palm,v,.058,(-sin(tilt)*cos(a),-sin(tilt)*sin(a),cos(tilt)),tone(c,rng.uniform(.824,1.16)),sag=.114)
    w.freeze(m)
def verge(w,K):
    R=random.Random(657396)
    def angle():return R.uniform(-180,180)
    def plant(k,p,s):K.place(k,p,yaw=angle(),scale=s)
    def fern(x,y,z,s):w.place('Fern_'+str(R.randrange(3)),(x,y,z),yaw=angle(),scale=s)
    def drape(p,s,az=0):w.place('Creeper_'+str(R.randrange(3)),p,yaw=az+R.uniform(-14.,14.),scale=s)
    # Plant the very first row on a visible stone lip rather than hiding roots in the floor.
    for x0,x1,y in [(-47.41,-39.26,11.346),(-22.61,-12.71,10.798),(-38.19,-24.781,12.984)]:
        for x in fseq(x0,x1,.373):
            fern(x,y+.194,.79,R.uniform(.83,1.54))
            if R.random()>.582:drape((x,y-.204,.87),R.uniform(.31,.61))
        for x in fseq(x0,x1,.897):
            plant('bush_'+str(R.choice([0,1,2,3])),(x,y+.771,.372),R.uniform(1.23,1.94))
    for x,y,s in [(-40.014,12.33,1.54),(-42.083,12.271,1.274),(-21.467,11.756,1.497),(-23.493,13.229,1.871),(-15.458,11.759,1.238)]:
        w.place('Windmill_Palm',(x,y,.314),yaw=angle(),scale=s)
    # Larger 3-D crowns around the ears of the suspension bridge. They stay out of the walkable centre.
    for x,y,z,s,key in [
        (-48.83,12.67,.223,2.58,'tree'),(-48.66,15.41,.019,2.11,'plane'),(-47.506,18.098,2.71,2.072,'tree'),
        (-41.229,11.914,.314,1.91,'fiddle'),(-39.755,14.926,.274,2.524,'tree'),
        (-24.421,14.04,.217,2.158,'fiddle'),(-22.41,13.347,.321,1.94,'plane'),
        (-18.355,11.716,.284,2.412,'tree'),(-13.113,11.756,.181,1.917,'plane'),
        (-12.69,19.12,.313,2.881,'tree'),(-10.183,21.767,12.467,1.39,'fiddle'),
        (-46.52,16.097,8.12,1.246,'tree'),(-41.93,21.27,4.35,1.83,'tree')]:
        plant(key,(x,y,z),s)
    # Attach cascade vegetation to the sampled face, not a flat background plane.
    for a,b in [(-83.,-49.6),(-39.,-27.),(-24.5,-9.1)]:
        for x in np.linspace(a,b,max(2,int((b-a)/1.71))):
            if -35.61<x<-29.878:continue
            t=R.uniform(.66,.947);p=shelf(x,t)
            if x<-48 or x>-25:
                plant(R.choice(['plane','tree','fiddle']),add(p,(0.,.432,-.38)),R.uniform(1.127,2.428))
            if x<-49.6:continue
            k='rock_'+str(R.randrange(6))
            K.place(k,add(p,(0,.318,-1.276)),angle(),R.uniform(.81,1.31))
            plant('bush_'+str(R.randrange(4)),add(p,(0.,.114,-.115)),R.uniform(1.24,1.872))
    for x in np.linspace(-39.782,-23.675,27):
        # The thin wet crest and its hanging ivy.
        if -35.276<x<-30.805:continue
        k=R.uniform(.801,1.34)
        p=(x,27.561+.281*j(x*.904),21.919+.143*j(x))
        K.place('rock_'+str(R.randrange(6)),add(p,(0.,.696,-1.388)),angle(),k)
        fern(*p,1.89)
        drape(add(p,(0,-.243,.087)),R.uniform(1.412,2.227))
    for x,y,top,rx,ry in [(-16.93,16.06,12.418,3.101,3.178),(-43.67,17.97,12.37,3.024,3.267),(-31.78,19.644,5.908,6.794,3.852)]:
        for t in np.linspace(-3.13,-.04,33):
            a=x+rx*cos(t);b=y+ry*sin(t)
            if t<-2.647 or t>-.464:continue
            fern(a,b,top-.154,R.uniform(1.09,1.798))
            drape((a,b-.143,top+.104),R.uniform(1.192,2.45),az=degrees(t)+90.)
            if R.random()<.348:
                drape((a,b-.336,top*.518),R.uniform(.877,1.971),az=degrees(t)+90.)
    for x in np.linspace(-278.,-89.,23):
        t=R.uniform(.571,.873)
        p=shelf(x,t);plant(R.choice(['tree','plane']),add(p,(0.,2.141,-1.631)),R.uniform(1.817,3.96))
    # Clumps between the far courtyards and the residential wings.
    for x in [-121.12,-118.539,-109.127,-102.19,-88.9,-77.75,-69.98,-63.05,-55.026,-52.27]:
        y,z=paths(x)
        plant('tree' if x<-78 else 'plane',(x,y+2.361,max(.11,z-1.481)),R.uniform(1.736,2.81))

