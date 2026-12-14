"""Working clothes. A padded webbing path follows each actual garment triangle.
Sizes in metres, local axes face/right/up. No brand marks or printed logos."""
from wardrobe import *

def shell_faces(F):
    corners=np.concatenate([np.asarray(f).reshape(-1,3) for n,f in F.m.faces.items() if n.startswith("PersonTunic")])
    tri=F.p[corners]
    return tri[(tri[:,:,2].max(1)>1.012)&(np.abs(tri[:,:,1]).min(1)<.194)]
def sections(tri,y):
    p=tri[(tri[:,:,1].min(1)<y)&(tri[:,:,1].max(1)>=y)]
    q=p[:,[1,2,0]]
    t=(p[:,:,1]<y)!=(q[:,:,1]<y)
    a=p[t];b=q[t]
    w=(y-a[:,1])/(b[:,1]-a[:,1])
    s=a+(b-a)*w[:,None]
    return s.reshape(-1,2,3)[:,:,[0,2]]
def straps(F,color):
    from scipy.ndimage import gaussian_filter1d
    tri=shell_faces(F);m=F.temp
    for d in (-1,1):
        panels=[]
        for u in [-.021,-.014,-.007,0.,.007,.014,.021]:
            y=d*.1145+u
            s=sections(tri,y)
            def find(h,dx,dz):
                px,pz=.017,h
                a=(s[:,:,0]-px)*dz-(s[:,:,1]-pz)*dx
                i=(a[:,0]<0)!=(a[:,1]<0)
                if not np.any(i):raise ValueError((h,dx,dz))
                b=a[i];k=s[i];t=b[:,0]/(b[:,0]-b[:,1])
                v=k[:,0]+(k[:,1]-k[:,0])*t[:,None]
                z=((v-[px,pz])*[dx,dz]).sum(axis=1)
                dist=np.max(z[(z>.008)&(z<.226)],initial=.072)
                return np.array([px+dist*dx,y,min(1.518,h+dist*dz)])
            line=[find(h,-1.,0.) for h in np.linspace(1.071,1.365,28)[:-1]]
            line+=[find(1.365,cos(a),sin(a)) for a in np.linspace(pi,0.,45)]
            line+=[find(h,1.,0.) for h in np.linspace(1.365,1.071,28)[1:]]
            panels.append(line)
        base=np.array(panels)
        # Shoulder drive is inherited from the same skin as the sweater.
        # No spine-only socket or single pivot is used across the clavicle.
        flat=gaussian_filter1d(gaussian_filter1d(base,.768,axis=1),.542,axis=0)
        norm0=np.cross(np.gradient(flat,axis=1),np.gradient(flat,axis=0))
        norm0/=np.maximum(1.e-7,np.linalg.norm(norm0,axis=2,keepdims=True))
        path=flat+(.0052+np.maximum(0.,np.sum((base-flat)*norm0,axis=2)))[:,:,None]*norm0
        for u in range(len(path)-1):
            for t in range(len(path[0])-1):
                corners=((u,t),(u,t+1),(u+1,t+1),(u+1,t))
                m.quad(*[path[k] for k in corners],"Strap",color,uv=[(i*.023,j*.042) for i,j in corners],normals=[norm0[k] for k in corners])
        for u in [0,6]:
            seam=path[u]-.0017*norm0[u]
            chain(m,seam,.0035,"Strap","1b2a31",7)
        for u in [1,5]:
            edge=path[u]+norm0[u]*.0008
            for i in range(0,len(edge)-1,2):
                m.tube(edge[i],edge[i+1],.000713,"Thread","beb187",5,caps=False)
        # Tie back under the arm. The lower buckle is a real slot with a webbing return.
        a=path[3,-1]
        tend=bez([a,(.071,d*.154,1.046),(-.006,d*.166,1.036),(-.098,d*.145,1.079),path[3,0]],21)
        chain(m,tend,.0092,"Strap",color,8)
        c=path[3,-18]+norm0[3,-18]*.0047
        for v in (-1,1):
            m.box(c+[0.,v*.024,.0],(.008,.005,.048),'Button','5c6968',bevel=.002)
            m.box(c+[.001,0.,v*.021],(.009,.052,.005),'Button','8b9293',bevel=.0018)
        m.box(c+[.0028,0.,.001],(.008,.046,.007),'Button','777f74',bevel=.002)
        m.box(c+[.005,0.,-.013],(.004,.038,.015),'Strap','353e43',bevel=.0019)
        for j in range(3):
            t=-5-j*3
            m.beam(path[1,t]+norm0[1,t]*.0016,path[5,t-1]+norm0[5,t-1]*.0016,.0033,'Weave','b4c2b3',.0011,up=(1,0,0))
    F.finish("fit")

def lid(F):
    m=F.temp
    ctr=np.array([.026,0.,1.747])
    def shell(a,t,s=1.):
        x,y=cos(a),sin(a);neck=max(0.,-.157-x)
        return ctr+s*np.array([.137*cos(t)*x,.121*cos(t)*y,.131*sin(t)-.069*neck*max(0.,.583-t)])
    def nor(a,t):
        h=.001
        return norm(np.cross(shell(a+h,t)-shell(a-h,t),shell(a,t+h)-shell(a,t-h)))
    N=76
    steps=np.linspace(0.,2.*pi,N+1)
    elev=np.r_[-.257,-.218,-.168,-.13,-.101,-.029,.046,np.linspace(.079,pi*.5-.012,20)]
    for i,(a,b) in enumerate(zip(steps[:-1],steps[1:])):
        for j,(r,s) in enumerate(zip(elev[:-1],elev[1:])):
            coords=((a,r),(b,r),(b,s),(a,s))
            c='103f48' if j==0 else '1b3037' if j==1 else 'e8ad4e' if j in (3,5) else 'f3e1a3' if j==4 else '12696b'
            if j>=6 and 17<=min(i,N-1-i)<=19:c='dcdfcb'
            if j>=6 and min(i,N-1-i) in (16,20):c='213837'
            m.quad(*(shell(x,t) for x,t in coords),'RainShell',c,normals=[nor(x,t) for x,t in coords],
                   uv=[(x*.225,t*.245) for x,t in coords])
        m.tri(shell(a,elev[-1]),shell(b,elev[-1]),ctr+[0.,0.,.131],'RainShell','12595a',front=(0,0,1))
        m.quad(shell(a,elev[0]),shell(b,elev[0]),shell(b,elev[0],.812),shell(a,elev[0],.812),'Strap','1e2423',front=(0,0,-1))
    for t,r,c in [(-.257,.0049,'182228'),(-.177,.00127,'677574'),(.054,.00111,'c9a567')]:
        chain(m,[shell(a,t) for a in steps],r,'RainShell',c)
    # Peak with a shaded lining, a rounded drip edge and an overhanging outer lip.
    def peak(a,t,z=0.):
        q=shell(a,-.208)
        q[0]+=.054*t*max(0.,cos(a*1.36))
        q[1]*=1.+.05*t
        q[2]+=.0068-.008*t-.0087*sin(a)**2+z
        return q
    angles=np.linspace(-1.17,1.17,40)
    for a,b in zip(angles[:-1],angles[1:]):
        for x,c,front in [(0.,'127875',(0.,0.,1.)),(-.004,'263533',(0.,0.,-1.))]:
            m.quad(peak(a,-.14,x),peak(a,1,x),peak(b,1,x),peak(b,-.14,x),'RainShell',c,front=front)
    chain(m,[peak(k,1,-.002) for k in angles],.00241,'RainShell','1d272b')
    # Helmet hinge, ratchet, vent slot, padded V webbing, chin release.
    for d in (-1,1):
        hub=np.array([.038,d*.118,1.714])
        m.orb(hub,(.027,.009,.026),'Strap','19262c',26,11)
        for rad,material,c,y in [(.0189,'RainShell','34464b',.009),(.0117,'Button','a19775',.013),(.0088,'Button','343531',.015)]:
            m.tube(hub+[0.,d*(y-.004),0.],hub+[0.,d*y,0.],rad,material,c,22)
        m.box(hub+[0.,d*.0152,0.],(.011,.001,.0024),'Thread','0e1011')
        for i in range(3):
            a=d*(1.153-i*.119);t=.285+.01*i
            cut=[shell(a+q*d,t+q*.5,1.0016) for q in [-.039,-.019,0.,.019,.039]]
            chain(m,cut,.0036,'Strap','132025')
        for t in [.884,1.127]:
            coords=[shell(d*(1.41+r),t-.036*cos(3*r),1.003) for r in np.linspace(-.554,.613,19)]
            chain(m,coords,.00417,'RainShell','104a4c')
        base=(.063,d*.076,1.605)
        for p in [bez([hub,(.047,d*.101,1.657),base,(.086,.042*d,1.579),(.091,0.,1.577)],21),
                  bez([shell(d*2.17,-.221),(-.038,.097*d,1.667),(.009,d*.084,1.622),base],13)]:
            for a,b in zip(p[:-1],p[1:]):
                m.beam(a,b,.01317,'Strap','242c2e',.004,up=(0,1,d*.06))
            chain(m,p+[0.,.0026*d,0.],.00065,'Thread','988061',5)
        m.orb(base,(.0086,.0067,.009),'Button','333f45',14,6)
    m.box((.091,.017,1.578),(.023,.042,.011),'Strap','191e20',bevel=.004)
    m.box((.103,.016,1.577),(.006,.018,.009),'RainShell','b34428',bevel=.002)
    F.finish("head")

def boxbag(F):
    m=F.temp
    # Insulated panel, rigid rim, overhanging lid, rubber gasket.
    m.box((-.244,0.,1.244),(.235,.373,.346),'RainShell','155458',bevel=.028)
    m.box((-.244,0.,1.365),(.249,.392,.026),'Strap','252f35',bevel=.009)
    m.box((-.244,0.,1.41),(.25,.405,.083),'RainShell','177d7c',bevel=.021)
    m.box((-.247,0.,1.095),(.234,.38,.053),'Strap','222e31',bevel=.019)
    for d in [-1,1]:
        for x in [-.346,-.155]:
            a=np.linspace(1.098,1.372,10)
            chain(m,[(x,.181*d+.002*d*sin(i*123),i) for i in a],.0053,'Strap','303b3c',8)
        m.box((-.251,.19*d,1.241),(.178,.016,.181),'Weave','156763',bevel=.008)
        m.box((-.251,.201*d,1.313),(.171,.019,.051),'RainShell','1a7374',bevel=.006)
        for j in range(3):
            x=-.297+j*.044
            m.beam((x,.201*d,1.20),(x+.04,.201*d,1.25),.017,'Weave','d6e2c9',.004,up=(0.,d,0.))
        for z in [1.117,1.445]:
            m.box((-.246,d*.188,z),(.19,.011,.011),'Strap','9fb9aa',bevel=.004)
        m.box((-.37,.121*d,1.246),(.024,.028,.297),'Strap','293232',bevel=.006)
        m.box((-.38,.121*d,1.31),(.015,.043,.054),'Strap','151b20',bevel=.005)
        m.box((-.388,.121*d,1.319),(.01,.033,.02),'Button','6a7473',bevel=.004)
    m.box((-.363,0.,1.212),(.014,.316,.033),'RainShell','ded9b5',bevel=.005)
    m.box((-.365,0.,1.286),(.022,.172,.089),'Weave','175359',bevel=.008)
    for i in range(5):
        v=-.06+.03*i;h=1.256+.011*([1.8,4.7,2.5,6.1,3.2][i])
        m.beam((-.378,v-.01,1.256),(-.378,v,h),.006,'Thread','c6ded5')
        m.beam((-.378,v,h),(-.378,v+.013,1.256),.006,'Thread','c6ded5')
    handle=bez([(-.27,-.078,1.439),(-.27,-.047,1.472),(-.27,.022,1.485),(-.27,.073,1.441)],15)
    for p,q in zip(handle[:-1],handle[1:]):m.beam(p,q,.027,'Strap','2a3637',.008)
    F.finish("spine_04")
def tunic(F):
    m=F.temp
    tri=shell_faces(F)
    def seam(y):
        s=sections(tri,y)
        def top(z):
            a=s[:,:,1]-z;ii=(a[:,0]<=0.)!=(a[:,1]<=0.)
            u=s[ii];t=a[ii,0]/(a[ii,0]-a[ii,1])
            return float(np.max(u[:,0,0]+(u[:,1,0]-u[:,0,0])*t,initial=.063))
        return np.array([(top(z)+.005,y,z) for z in np.linspace(1.046,1.469,51)])
    L=seam(-.009);R=seam(.009)
    for i in range(50):
        m.quad(L[i],R[i],R[i+1],L[i+1],"Strap","1e2c32",front=(1,0,0))
        m.beam((L[i]+R[i])*.5,(L[i]+R[i])*.5+[.00034,0.,.0037],.0051,"Button","778383",.0017,up=(1.,0.,0.))
    for a in [L,R]:chain(m,a,.00123,"Thread","5d9692")
    lock=(L[-3]+R[-3])*.5
    m.box(lock+[.005,0,0],(.011,.013,.015),'Button','abb2a5',bevel=.0034)
    m.beam(lock+[.008,0.,0.],lock+[.019,.007,-.022],.007,'Strap','22393d',.002)
    F.finish("fit")
def courier(F):
    lid(F)
    straps(F,'273433')
    tunic(F)
    boxbag(F)

