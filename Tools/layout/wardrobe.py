"""Individually authored wardrobe and silhouettes, from measured surfaces in the reference pose."""
from scgeom import *
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation
def mats(w):
    for name,r,m,two in [('Strap',.708,.015,True),('Button',.264,.718,False),
                            ('Weave',.628,.014,True),('Fibre',.516,.035,True),('RainShell',.366,.025,True),
                            ('Thread',.547,.081,True),('Shoe',.644,.055,False),('EyeGlint',.117,.072,True)]:
        tex={'Weave':('cotton_jersey',.39,2.22),'Strap':('poly_wool_herringbone',.271,4.26),'RainShell':('leather_white',.64,3.2)}.get(name)
        if tex:w.mat(pbr(name,tex[0],tex[1],strength=tex[2],rough=r,metal=m,kind='person',two=two))
        else:w.mat(spec(name,rough=r,metal=m,kind='person',two=two))
class Fitting:
    def __init__(self,m,K,W,axis,local,idx):
        mats(m.world)
        self.m=m;self.K=K;self.W=W;self.axis=axis;self.local=local;self.ids=idx
        verts=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)
        self.p=local(verts[:,:3]);self.n=local(verts[:,3:6])
        self.k=np.vstack(K);self.w=np.vstack(W)
        self.tree=cKDTree(self.p)
        self.torso=np.where((self.p[:,2]>.80)&(self.p[:,2]<1.579)&(abs(self.p[:,1])<.204))[0]
        self.side={}
        for d in (-1,1):
            sub=self.torso[(self.p[self.torso,0]*d>.035)&(self.n[self.torso,0]*d>.05)]
            self.side[d]=(sub,cKDTree(self.p[sub,1:]))
        self.temp=Mesh(m.world,'Fitting',(0.,0.,0.))
    def finish(self,mode='fit',scale=1.,ctr=None):
        s=self.temp
        if not s.count:return
        a=np.frombuffer(s.verts,dtype='<f4').reshape(-1,9)
        pos=a[:,:3].copy()
        if ctr is not None:pos=(pos-np.asarray(ctr))*scale+np.asarray(ctr)
        if mode=='fit':
            _,j=self.tree.query(pos)
            inds=self.k[j].copy();weights=self.w[j].copy()
        elif mode=='spine':
            # Hold bag and apron against the torso, even when a hand passes by.
            base=np.asarray([.844,.952,1.005,1.07,1.144,1.242,1.412])
            keys=['pelvis','pelvis','spine_01','spine_02','spine_03','spine_04','spine_05']
            b=np.clip(np.searchsorted(base,pos[:,2]),1,len(keys)-1)
            x=np.clip((pos[:,2]-base[b-1])/(base[b]-base[b-1]),0,1)
            inds=np.zeros((s.count,4),dtype='u2');weights=np.zeros((s.count,4),dtype='f4')
            inds[:,0]=[self.ids[keys[h-1]] for h in b];inds[:,1]=[self.ids[keys[h]] for h in b]
            weights[:,0]=1.-x;weights[:,1]=x
            same=inds[:,0]==inds[:,1]
            weights[same,0]=1.;weights[same,1]=0.
        else:
            inds=np.zeros((s.count,4),dtype='u2');weights=np.zeros((s.count,4),dtype='f4')
            inds[:,0]=self.ids[mode];weights[:,0]=1.
        self.K.append(inds);self.W.append(weights)
        m=self.m;old=m.count
        v=a.copy()
        v[:,:3]=self.axis(pos)
        v[:,3:6]=self.axis(a[:,3:6])
        m.verts.extend(v.tobytes());m.count+=s.count
        for key,tris in s.faces.items():m.faces[key].frombytes((np.asarray(tris,dtype='<u4')+old).tobytes())
        self.temp=Mesh(m.world,'Fitting',(0.,0.,0.))
    def at(self,y,z,side=1,delta=.005):
        sel,tree=self.side[side]
        d,j=tree.query([y,z],k=8)
        ids=sel[j]
        a=1./(.006+d)**3
        x=np.sum(a*self.p[ids,0])/a.sum()
        x=side*max(.054,side*x)
        return (x+side*delta,y,z)

def bez(points,n):
    a=np.asarray(points);s=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
    return CubicSpline(s,a,axis=0)(np.linspace(0.,s[-1],n))
def chain(g,points,r,mat,c,n=7):
    for a,b in zip(points[:-1],points[1:]):g.tube(a,b,r,mat,c,n,caps=False)
def sling(F):
    m=F.temp
    back=[]
    for d in (-1,1):
        path=[]
        for i in range(35):
            t=i/34.
            y=-.105+.27*t+.013*sin(t*pi*1.87)
            z=1.497-.431*t
            p=F.at(y,z,d,.011)
            if d<0:
                amount=(1.-smooth(t/.332))
                p=(p[0]-.009-.017*amount,p[1],p[2])
            path.append(p)
        fixed=np.asarray(path)
        for _ in range(2):fixed[1:-1,0]=.5*fixed[1:-1,0]+.25*(fixed[:-2,0]+fixed[2:,0])
        sides=[]
        for s in (-1,1):
            P=[(x,y+s*.0175,z+s*.0105) for x,y,z in fixed]
            sides.append(P)
            chain(m,P,.0022,'Thread','3c3d36',6)
            for j in range(0,len(P)-1):
                p1,p2=(mix(P[j],P[j+1],u) for u in (.05,.52))
                m.tube(add(p1,(.0023*d,-.002*s,0)),add(p2,(.0023*d,-.002*s,0)),.00056,'Thread','a49673',4,caps=False)
        for j in range(34):
            m.quad(sides[0][j],sides[1][j],sides[1][j+1],sides[0][j+1],'Strap',tone('676450',.96+.034*sin(j*.58)),front=(d,0,0))
            if j%4==0 or j==33:
                m.beam(sides[0][j],sides[1][j],.00176,'Strap','514c40',.0022)
        if d==1:
            for j in (13,16):
                m.tube(add(sides[0][j],(.004,-.003,0)),add(sides[1][j],(.004,.003,0)),.0029,'Button','908574',10)
            for side in (-1,1):
                P=sides[0 if side<0 else 1]
                m.tube(add(P[13],(.004,.003*side,0)),add(P[16],(.004,.003*side,0)),.0037,'Button','877e70',10)
        back.append(fixed)
    apex=bez([back[0][1],back[0][0],(-.094,-.111,1.502),(-.036,-.115,1.511),(.035,-.113,1.514),back[1][0],back[1][1]],23)
    for a,b in zip(apex[:-1],apex[1:]):
        m.quad(add(a,(0,-.0186,0)),add(a,(0,.0186,0)),add(b,(0,.0186,0)),add(b,(0,-.0186,0)),'Strap','686550')
    side=bez([back[0][-1],(-.067,.184,1.064),(.038,.189,1.054),(.119,.174,1.053),back[1][-1]],14)
    for a,b in zip(side[:-1],side[1:]):
        m.quad(add(a,(0,0,.017)),add(a,(0,0,-.017)),add(b,(0,0,-.017)),add(b,(0,0,.017)),'Strap','514f41')
    F.finish('spine')
    # Small diagonal canvas crossbody bag. A hand-sewn patch, two zips, folded tabs and a red cord.
    m=F.temp
    origin=np.array([-.165,.027,1.182])
    R=Rotation.from_euler('xyz',[-26.,-4.,-5.],degrees=True).as_matrix()
    def p(x,y,z):return tuple(origin+R@np.array([x,y,z]))
    ax=tuple(map(tuple,R.T))
    def box(q,dim,r,mat,c):m.box(p(*q),dim,mat,c,axes=ax,bevel=r)
    box((0,0,0),(.086,.298,.183),.029,'Weave','464237')
    box((-.032,0,.008),(.059,.296,.172),.024,'Weave','605945')
    box((-.058,.006,-.009),(.034,.26,.119),.013,'Weave','73684e')
    box((-.072,.004,.033),(.014,.251,.024),.005,'Weave','8a7956')
    box((-.073,.008,.0365),(.008,.241,.007),.002,'Strap','322d29')
    for d in (-1,1):
        chain(m,[p(-.047,.131*d,-.063),p(-.048,.141*d,-.029),p(-.048,.141*d,.056),p(-.036,.123*d,.081)],.0025,'Thread','282928')
        for j in range(8):
            m.tube(p(-.075,.12*d,-.053+.009*j),p(-.075,.12*d,-.049+.009*j),.00064,'Thread','b49b69',4,caps=False)
    for j in range(19):
        m.tube(p(-.077,-.121+.013*j,-.061),p(-.077,-.114+.013*j,-.061),.00059,'Thread','b5a379',4,caps=False)
    for j in range(42):
        box((-.079,-.11+.00525*j,.037),(.002,.0031,.0029),.0007,'Button','c6b693')
    box((-.08,-.083,.031),(.009,.014,.022),.002,'Button','a9a092')
    chain(m,[p(-.086,-.081,.022),p(-.092,-.069,-.007),p(-.089,-.059,-.009),p(-.085,-.077,.022)],.0019,'Thread','ce472b')
    box((-.080,.078,-.026),(.008,.052,.036),.003,'Strap','3a3830')
    for j in range(3):
        m.beam(p(-.085,.057+.012*j,-.033),p(-.085,.064+.012*j,-.020-(j%2)*.006),.00215,'Thread','e1c997')
        m.beam(p(-.085,.064+.012*j,-.020-(j%2)*.006),p(-.085,.071+.012*j,-.033),.00215,'Thread','e1c997')
    box((-.072,.132,-.034),(.006,.026,.019),.0016,'Weave','ad311c')
    for j in range(3):
        line=[p(-.08,-.079+j*.043,-.055),p(-.080,-.064+j*.043,-.039),p(-.079,-.06+j*.043,-.012)]
        chain(m,line,.00093,'Thread','625939',4)
    F.finish('spine_03')

def jacket(F):
    m=F.temp
    for d in (-1,1):
        line=[]
        for i in range(42):
            t=i/41.
            z=.936+t*.522
            y=d*(.064+.007*sin(t*4.61)+.038*t**5)
            p=F.at(y,z,1,.0053)
            line.append(p)
        a=np.array(line)
        for _ in range(3):a[1:-1,0]=.5*a[1:-1,0]+.25*(a[:-2,0]+a[2:,0])
        chain(m,a,.0029,'Thread','323941')
        for j in range(38):
            mid=add(a[j],(.002,0.,.001))
            for step in (0,.0055):
                p=add(mid,(0,0,step))
                m.tube(p,add(p,(.0004,.0038*d,.0007)),.0012,'Button','938f82',6,caps=False)
        chain(m,[add(tuple(p),(-.001,d*.009,0)) for p in a],.0009,'Thread','3a4651',5)
        for i in range(3):
            y=d*(.11+.013*i)
            P=[F.at(y-.009*d*t,1.10-.135*t,1,.0048) for t in np.linspace(0.,1.,9)]
            if i==0:chain(m,P,.0032,'Weave','242f39')
        if d==-1:
            m.box(add(a[2],(.006,0,0)),(.006,.011,.018),'Button','847664',bevel=.0022)
            m.beam(add(a[2],(.009,0,0)),add(a[2],(.012,.007,-.029)),.006,'Button','989080',.0021)
    # Back yoke, double stitched.
    for offset in (-.004,0.):
        seam=[F.at(y,1.383+.034*(y/.153)**2+offset,-1,.0035) for y in np.linspace(-.153,.153,26)]
        chain(m,seam,.00119,'Thread','2a3645',4)
    neck=[]
    for t in np.linspace(0.,pi,34):
        x=.036-.119*sin(t);y=.104*cos(t);z=1.497+.032*sin(t)
        neck.append((x,y,z))
    for a,b in zip(neck[:-1],neck[1:]):
        m.quad(add(a,(-.012,0,-.014)),a,b,add(b,(-.012,0,-.014)),'Strap','242c39')
    chain(m,neck,.0023,'Thread','323c47')
    F.finish('spine')


def flyaways(F,salt=12):
    m=F.temp
    r=random.Random(salt)
    c=np.array([.028,.0,1.704])
    q=F.p[F.p[:,2]>1.631]
    dirs=q-c
    tree=cKDTree(dirs/np.maximum(.001,np.linalg.norm(dirs,axis=1,keepdims=True)))
    rad=np.linalg.norm(dirs,axis=1)
    def anchor(a,b,e):
        d=np.array([cos(a)*cos(b),sin(a)*cos(b),sin(b)])
        ds,inds=tree.query(d,k=7)
        w=1./(ds+.035)**3
        return c+d*((w*rad[inds]).sum()/w.sum()+e),d
    for k in range(460):
        a=r.uniform(-pi,pi)
        start=.34+.23*cos(a)-.286*max(0.,-cos(a))
        b=r.uniform(start,1.566)
        da=(1 if a>-.223 else -1)*r.uniform(.186,.62)
        db=r.uniform(-.29,-.064)
        peak=r.uniform(.0019,.0057)
        if k%11==0:peak*=1.71
        colr=r.choice(('151413','161719','18191c','181a1e','202024','161819','1a1c20','2b2928','232124'))
        width=r.uniform(.00034,.00146)
        pts=[];normal=[]
        for j in range(5):
            t=j/4
            pt,D=anchor(a+da*t,b+db*t,-.0023+.0044*t+peak*sin(pi*t))
            pts.append(pt);normal.append(D)
        edges=[]
        for j,pt in enumerate(pts):
            v=np.cross(pts[min(4,j+1)]-pts[max(0,j-1)],normal[j])
            v=v/max(1.e-7,np.linalg.norm(v))*width*(1.-.964*j/4)
            edges.append([pt-v,pt+v])
        for j in range(4):
            m.quad(edges[j][0],edges[j][1],edges[j+1][1],edges[j+1][0],'Fibre',colr,front=normal[j],normals=(normal[j],normal[j],normal[j+1],normal[j+1]))
    F.finish('head')

def shoes(F):
    # Thin laces and a textured edge, fitted from the actual shoe surface.
    for sig in (-1,1):
        m=F.temp
        q=F.p[(F.p[:,1]*sig>.016)&(F.p[:,2]<.118)&(F.n[:,2]>.22)]
        tree=cKDTree(q[:,:2])
        def near(x,y):
            ds,j=tree.query([x,y],k=5)
            w=1/(.005+ds)**2.4;z=(q[j,2]*w).sum()/w.sum()
            return (x,y,z+.002)
        for k in range(6):
            x=.028+.01634*k
            y=sig*(.142+.162*x)
            for d in (-1,1):
                p=near(x,y+d*.023)
                m.tube(p,add(p,(0,0,.0024)),.00376,'Button','aea694',8)
                q0=near(x+.017,y-d*.022)
                path=bez([add(p,(0,0,.0025)),add(near(x+.007,y),(.0,.0,.005 if d==1 else .002)),add(q0,(0,0,.0028))],6)
                chain(m,path,.00161,'Shoe','e5e0cf',6)
        F.finish('foot_r' if sig>0 else 'foot_l')

def apron(F):
    m=F.temp
    for d in (-1,1):
        edge=[F.at(d*(.069+.039*t),1.496-.17*t,1,.012) for t in np.linspace(0.,1.,11)]
        for a,b in zip(edge[:-1],edge[1:]):
            m.quad(add(a,(0,-.014,0)),add(a,(0,.014,0)),add(b,(0,.014,0)),add(b,(0,-.014,0)),'Weave','772b22')
        p=add(edge[-1],(.011,-.004*d,0))
        m.tube(p,add(p,(.004,0,0)),.005,'Button','cc9d53',8)
    def front(u,t):
        z=1.34-.546*t
        width=.116+.058*smooth(t*3.2)
        y=u*width
        x=F.at(y,max(.898,z),1,.025)[0]
        x=max(x,.225-.071*(u*u))
        if z<1.04:x=lerp_local(x,.213-.041*u*u,.85*smooth((1.04-z)/.13))
        return (x+(.002+.008*t*t)*sin(u*11.51+2.31*t)+.0041*sin(z*38+u*2),y,z)
    U=np.linspace(-1.,1.,36);T=np.linspace(0.,1.,36)
    grid=np.array([[front(u,t) for u in U] for t in T])
    for _ in range(3):grid[:,1:-1,0]=.25*grid[:,2:,0]+.50*grid[:,1:-1,0]+.25*grid[:,:-2,0]
    for j in range(len(T)-1):
        for k in range(len(U)-1):
            c=tone('762a1a',.94+.034*cos(k*.47+j*.325)+.052*sin(k*1.04+j*.13))
            m.quad(grid[j,k],grid[j,k+1],grid[j+1,k+1],grid[j+1,k],'Weave',c,front=(1.,.0,.0))
    for pts in (grid[0],grid[-1],grid[:,0],grid[:,-1]):chain(m,pts,.0037,'Thread','a97944',6)
    for j in (17,18):chain(m,grid[j]+[.003,0.,0.],.009,'Weave','53261c',7)
    for k in range(13,26):
        m.quad(*(grid[j,l]+[.012,0.,0.] for j,l in ((21,k),(21,k+1),(28,k+1),(28,k))),'Weave','60281d',front=(1,0,0))
    chain(m,grid[21,13:27]+[.013,0.,0.],.0037,'Thread','ae8349')
    for u in (-1,1):
        pts=[F.at(u*(.173*(1.-t)),1.036,-1,.0082) for t in np.linspace(0.,1.,15)]
        chain(m,pts,.015,'Weave','64221a')
        pt=add(pts[-1],(-.011,0,0))
        chain(m,bez([pt,add(pt,(-.016,.018*u,.021)),add(pt,(-.02,.066*u,.009)),add(pt,(0.,0.,-.003)),add(pt,(-.018,.037*u,-.118))],21),.007,'Weave','912f23')
    F.finish('spine')
def lerp_local(a,b,t):return a+(b-a)*t
def courier(F):
    from courierkit import courier as messenger
    messenger(F)
def alter(m,K,W,style,axis,local,idx):
    F=Fitting(m,K,W,axis,local,idx)
    if style==1:
        jacket(F);sling(F);flyaways(F);shoes(F)
    elif style==17:apron(F)
    elif style==23:courier(F)
    elif style in (30,31):service(F,style==30)


def service(F,chef):
    """Two fitted aprons. Top stays stitched to collar and apron hem follows pelvis."""
    m=F.temp
    base='293846' if chef else 'c2a071'
    leather='7d4f31' if chef else '723728'
    trim='bd9766' if chef else 'fff1cc'
    layer=[.775,.891,.942,1.02,1.103,1.192,1.269,1.34,1.406,1.479]
    outline=[.218,.216,.211,.201,.189,.172,.164,.153,.138,.108]
    def garment(y,z):
        return F.at(y,min(1.435,max(.878,z)),1,.0125)[0]
    # Fit the surface to the shirt instead of a constant radius cylinder.
    stop=.758 if chef else .812
    def front(u,t):
        z=1.324-(1.324-stop)*t
        b=(.118 if chef else .093)+(.069 if chef else .083)*smooth(t*3.37)
        y=u*b
        x=garment(y,z)
        side=.014+.037*smooth((1.286-z)/.17)
        x=max(x,np.interp(z,layer,outline)-side*u*u+(.01 if z<1.12 else .0))
        if z<1.012:
            x+=.008+.009*cos(2*u)*smooth((1.012-z)*16.)
        folds=(.002+.006*t)*sin(u*10.61+3.68*t+sin(u*5.1))+.0027*sin(z*43+u*5.1)+.0021*cos(z*17.8+u*11.7)
        return (x+folds,y,z+.0021*cos(u*8.6)*t)
    grid=np.array([[front(u,t) for u in np.linspace(-1.,1.,42)] for t in np.linspace(0.,1.,46)])
    for _ in range(5):
        grid[:,1:-1,0]=.23*grid[:,2:,0]+.54*grid[:,1:-1,0]+.23*grid[:,:-2,0]
        grid[1:-1,:,0]=.19*grid[2:,:,0]+.62*grid[1:-1,:,0]+.19*grid[:-2,:,0]
    grid[:,:,0]+=.008
    for j in range(45):
        for k in range(41):
            fade=.953+.044*cos(k*.483+j*.395)+.088*sin(k*.674+j*.148)+.091*np.exp(-((j-29.)**2+(k-29.)**2)*.018)
            if j in [1,43] or k in [1,39]:fade*=1.163
            m.quad(grid[j,k],grid[j,k+1],grid[j+1,k+1],grid[j+1,k],'Weave',tone(base,fade),front=(1,0,0))
    for side in [0,-1]:
        sgn=-1 if side==0 else 1
        c=grid[0,side]
        y0=c[1]
        neck=np.array([F.at(lerp_local(y0,sgn*.076,u),lerp_local(c[2],1.491,u),1,.018) for u in np.linspace(0.,1.,17)])
        neck[0]=c
        neck[:,0]=np.maximum(neck[:,0],np.interp(neck[:,2],layer,outline)-.009)
        neck[-3:,0]=[.106,.088,.076]
        neck=np.vstack([neck,[.043,.081*sgn,1.507],[-.009,.085*sgn,1.504],[-.041,.095*sgn,1.479],[-.112,.137*sgn,1.437]])
        for i in range(4):neck[1:-1,0]=.28*neck[2:,0]+.44*neck[1:-1,0]+.28*neck[:-2,0]
        for a,b in zip(neck[:-1],neck[1:]):
            m.quad(add(a,(0,-.013,0)),add(a,(0,.013,0)),add(b,(0,.013,0)),add(b,(0,-.013,0)),'Strap',leather,front=(1,0,0))
        a=c+[.005,-.012*sgn,-.017]
        m.tube(a,add(a,(.0042,0,0)),.0073,'Button','c9874a',15)
        a=grid[23,side]
        q=bez([a,(.079,.195*sgn,1.037),(-.066,.176*sgn,1.046),(-.139,.087*sgn,1.026),(-.137,0.,1.034)],23)
        for x,y in zip(q[:-1],q[1:]):
            m.quad(add(x,(0,0,-.016)),add(x,(0,0,.016)),add(y,(0,0,.016)),add(y,(0,0,-.016)),'Weave',leather)
        foot=q[-1]
        chain(m,bez([foot,add(foot,(-.022,.036*sgn,.016)),add(foot,(-.023,.056*sgn,.003)),add(foot,(-.027,.002*sgn,-.022)),add(foot,(-.033,.042*sgn,-.127 if chef or sgn!=1 else -.156))],19),.007,'Strap',tone(leather,1.33))
    for curve in [grid[0],grid[-1],grid[:,0],grid[:,-1],grid[22],grid[24]]:
        chain(m,curve+[.002,0,0],.00275,'Thread',trim,7)
    for k in range(6,35):
        for j in range(27,37):
            va=[grid[i,l]+[.008+.003*cos(k+j*.236),0.,0.] for i,l in ((j,k),(j,k+1),(j+1,k+1),(j+1,k))]
            m.quad(*va,'Weave',tone(base,1.137),front=(1,0,0))
    chain(m,grid[27,6:36]+[.013,0,0],.00341,'Thread',trim,7)
    chain(m,grid[27:38,14]+[.012,0,0],.0014,'Thread',trim,6)
    # Brass pen clip and a small contrasting cloth label on the chest.
    p=grid[27,10]
    m.tube(add(p,(.006,0,-.012)),add(p,(.006,.003,.056)),.0056,'Button',leather,11)
    m.box(add(p,(.011,.004,.013)),(.002,.004,.048),'Button','d08a4d',bevel=.0006)
    p=grid[6,31]
    m.box(p+[.006,0.,0.],(.008,.052,.028),'Weave',leather,bevel=.0029)
    for i in [-1,1]:m.orb(add(p,(.011,.019*i,.0)),.00287,'Button','c78444',9,5)
    F.finish('spine')

