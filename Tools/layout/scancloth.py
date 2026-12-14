"""Fit licensed garment surfaces to Manny's relaxed reference.
Coordinates are in metres, with the wearer's left along X and forward along Y.
This module keeps real separate sleeves, cuffs, legs, shoes and cloth UVs.
It never uses the face or hair of the person who wore the sample outfit."""
from rig import *
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import factorized
from pathlib import Path
from functools import lru_cache
from scipy.spatial.transform import Rotation
src3=assets/'Performers'/'Three'
work=root/'Cache'/'ScanBodies'
fabric=assets/'Derived'/'Tailor'
make=assets/'Performers'/'Make'
def unitvec(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-12)
def norm_body(p,f):
    n=np.zeros_like(p)
    a,b,c=p[f].transpose(1,0,2)
    crossp=np.cross(b-a,c-a)
    for col0 in f.T:
        np.add.at(n,col0,crossp)
    return unitvec(n)
def smoothmask(a,b,x):return S((x-a)/(b-a))
def sparse4(allw):
    ix=np.argsort(-allw,axis=1,kind='stable')[:,:4]
    W=np.take_along_axis(allw,ix,axis=1)
    d=W.sum(1)
    assert d.min()>.0001, d.min()
    return ix,W/d[:,None]
def weights(p):return np.zeros((len(p),len(idx)),dtype=float)
def put(m,K,W,tag,P,T,UV,allw,c='ffffff',back=False):
    if back:T=T[:,[0,2,1]];UV=UV[:,[0,2,1]]
    n=norm_body(P,T)
    uv=UV.reshape(-1,2)
    q=np.c_[T.reshape(-1),(uv*1e6).round().astype(np.int64)]
    _,keep,i=np.unique(q,axis=0,return_index=True,return_inverse=True)
    v=q[keep,0]
    if isinstance(c,str):color=np.tile(np.array(col(c),dtype='u1'),(len(v),1))
    else:color=np.clip(c[v],0,255).astype('u1')
    m.addraw(tag,P[v],n[v],uv[keep],color,i.reshape(-1,3))
    k,w=sparse4(allw[v])
    K.append(k);W.append(w)
def preserve(rest,posed,tris,anchors,cycles=3):
    # Local/global edge rotations (as-rigid-as-possible) avoid shrinking a
    # rolled seam when bending the sleeve from a T to an A pose.
    e=np.unique(np.vstack([tris[:,[j,(j+1)%3]] for j in range(3)]),axis=0)
    e=np.unique(np.sort(e,axis=1),axis=0)
    i,j=e.T
    n=len(rest);dx=rest[i]-rest[j]
    w=1./np.maximum(np.linalg.norm(dx,axis=1),.009)
    w/=np.mean(w)
    A=coo_matrix((np.r_[w,w],(np.r_[i,j],np.r_[j,i])),shape=(n,n)).tocsr()
    d=np.asarray(A.sum(1)).ravel()
    dw=np.maximum(d,.5)*anchors
    b0=dw[:,None]*posed
    solve=factorized((diags(d+dw)-A).tocsc())
    X=posed.copy()
    for _ in range(cycles):
        dp=X[i]-X[j]
        F=np.zeros((n,3,3))
        g=w[:,None,None]*(dp[:,:,None]*dx[:,None,:])
        np.add.at(F,i,g);np.add.at(F,j,g)
        u,s,v=np.linalg.svd(F)
        u[:,:,2]*=np.linalg.det(u@v)[:,None]
        R=u@v
        D=w[:,None]*.5*((R[i]+R[j])@dx[:,:,None])[:,:,0]
        b=b0.copy()
        np.add.at(b,i,D)
        np.subtract.at(b,j,D)
        X=solve(b)
    return X
def topology(k,frame=391):
    g=np.load(work/'Dancer0.npz')
    P=np.load(work/'Dancer0_v.npy',mmap_mode='r')[frame]
    take=g['mask']==k
    f=g['f'][take];uv=g['uv'][take]
    inds,inv=np.unique(f.reshape(-1),return_inverse=True)
    p=P[inds].astype(float)*[.01,-.01,.01]
    uv[:,:,1]=1.-uv[:,:,1]
    return p,inv.reshape(-1,3)[:,[0,2,1]],uv[:,[0,2,1]],inds
def spine(W,x,z,r,neck=True):
    spine=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01'] if neck else ['pelvis','spine_01']
    last=1.
    for p,q in zip(spine,spine[1:]):
        t=smoothmask(J[p][2]-.044,J[q][2]+.036,z)
        W[:,idx[p]]+=(last-t)*r
        last=t
    W[:,idx[spine[-1]]]+=last*r
def sleeve_weight(W,P,blend,shoulder,elbow,wrist,side,fore):
    # Width of the elbow crossfade is relative to the sleeve thickness.
    q=np.sign(J['upperarm'+side][0])
    sign=(P[:,0]*q>=0.)
    W[:,idx['upperarm'+side]]+=blend*(1.-fore)*sign
    W[:,idx['lowerarm'+side]]+=blend*fore*sign
def jacket(m,K,W,style):
    P,T,U,ids=topology(3)
    # The 391st sample has both upper arms in full view. Follow the actual
    # centre of the folds along the lumbar region and the two shoulders.
    x,y,z=P.T
    a=x-.165
    pitch=np.interp(z,[.816,.934,1.064,1.164,1.334,1.441,1.525,1.766],[.683,.683,.714,.753,.746,.746,.768,.819])
    X=a-.013*smoothmask(1.245,1.425,z)
    Y=y-pitch-X*(.171*smoothmask(.939,1.346,z))
    Z=z-.058*X*smoothmask(1.115,1.38,z)
    Q=np.column_stack([X*.982,Y*1.008+np.interp(z,[.812,1.,1.195,1.42,1.51],[.021,.021,.037,.007,.005]),
                  np.interp(Z,[.816,.896,1.03,1.303,1.41,1.524,1.802],[.882,.95,1.043,1.309,1.436,1.533,1.79])])
    # Derive the shoulder boundary from section curves, leaving the ventral
    # cloth attached to the ribs. Avoid joining either sleeve to the torso.
    arc=np.abs(X)
    slab=smoothmask(1.253,1.391,Z)
    fore=smoothmask(.371,.52,arc)
    shoulder_dist=arc+.049*slab+.022*smoothmask(1.428,1.49,Z)
    arm=smoothmask(.187,.291,shoulder_dist)*smoothmask(1.179,1.319,Z)
    W0=weights(P)
    for sign,side,A,B,C in [
         (-1.,'_r',[-.02,.725,1.414],[-.285,.661,1.371],[-.573,.702,1.339]),
         ( 1.,'_l',[.364,.746,1.428],[.618,.764,1.436],[.902,.845,1.448])]:
        j0,j1,j2=[J[k+side] for k in ('upperarm','lowerarm','hand')]
        R,E=linearmap(A,B,j0,j1)
        R2,E2=linearmap(B,C,j1,j2)
        k=(sign*X>=0).astype(float)
        alpha=(arm*k)[:,None]
        world=(P@R.T+E)*(1.-fore[:,None])+(P@R2.T+E2)*fore[:,None]
        Q+=(world-Q)*alpha
        sleeve_weight(W0,Q,arm,j0,j1,j2,side,fore)
    near=1.-smoothmask(.057,.143,arc)
    clav=(1.-arm)*smoothmask(1.216,1.453,Z)*(1.-near)
    for s,sign in [('_l',1.),('_r',-1.)]:
        W0[:,idx['clavicle'+s]]+=clav*(sign*X>=0.)
    spine(W0,X,Q[:,2],1.-arm-clav)
    Q=preserve(P,Q,T,.128+.343*smoothmask(.201,.402,arc)+.076*(1.-arm),4)
    # Preserve actual sleeve creasing and add shallow pinches at the base
    # of the zipper and the elbows, varying the two sides independently.
    x,y,z=Q.T
    rib=smoothmask(1.186,.996,z)*smoothmask(.914,.962,z)*(1.-arm)
    wa=.0036*rib*np.sin(89.*z+np.sin(17.*x)+8.*x+.6*np.cos(53.*y))
    Q+=unitvec(np.c_[x,y-.019,0.*z])*wa[:,None]
    # Keep the garment outside the denim even during a forward lean.
    lo=(1.-smoothmask(.927,1.047,z))*(1.-arm)
    x*=1.+.053*lo
    y+=(y-.021)*lo*.063
    # Bring both shoulder pads down and keep a natural drop to the sleeves.
    # Separate the seams from the upper trapezius without changing wrist position.
    outer=np.abs(x)
    cap=smoothmask(.095,.202,outer)*smoothmask(.318,.209,outer)*smoothmask(1.314,1.478,z)
    x*=1.-.106*cap
    z-=.041*cap
    y-=(y+.014)*.21*cap
    hem=smoothmask(1.056,.906,z)*smoothmask(.137,.191,outer)*(1.-arm)
    x*=1.-.105*hem
    z+=hem*.009
    # Add some ease to the sleeve at the bicep and elbow. Smooth only the weights
    # across sewn edges so fabric highlights remain present in a bent pose.
    for sign,side in [(-1.,'_r'),(1.,'_l')]:
        j0,j1,j2=[J[k+side] for k in ('upperarm','lowerarm','hand')]
        mask=arm*(sign*x>0)*smoothmask(.21,.297,outer)*smoothmask(.504,.434,outer)
        D=unitvec(j1-j0);D1=unitvec(j2-j1)
        u=Q-j0
        l=Q-j1
        a=(u-np.outer(u@D,D))*(1.-fore[:,None])+(l-np.outer(l@D1,D1))*fore[:,None]
        delta=mask*(.008+.0023*np.sin(119*z+11*y+6.*outer))
        Q+=unitvec(a)*delta[:,None]
    crease=smoothmask(.283,.21,outer)*smoothmask(1.233,1.368,z)*smoothmask(1.44,1.342,z)
    y+=.004*crease*np.cos(z*91+6*x+np.sin(x*31))*np.sign(y)
    low=(smoothmask(.27,.145,outer)*smoothmask(1.33,1.042,z))*(1.-arm)
    y+=.0028*low*np.cos(z*106+1.1*np.sin(x*52)+np.sign(y)*.647)*np.sign(y)
    # The source hood was raised over a cap. Lay it behind the nape and
    # shoulder blades, folding the upper part back while preserving the UV cut.
    hood=Q.copy()
    X,Y,Z=hood.T
    ishood=(Z>1.438)&(np.abs(X)<.141)
    t=np.clip((Z-1.497)/.268,0.,1.)
    into=smoothmask(1.489,1.618,Z)*ishood
    u=smoothmask(.018,.944,t)
    angle=t*1.446
    sx=X*(1.08+.484*np.sin(angle*1.664))+.027*np.sin(33*Y+11.4*t)*t+.008*t
    sy=-.073-.043*np.cos(2.21*t)+.251*Y-.074*t-.0089*np.sin(54*X+7.*t)-.009*np.cos(23.*t+21.*X)
    sz=1.517-.246*t+.196*Y+.0094*np.cos(28*X+t*7.5)
    bend=into*ishood
    rack=np.c_[sx,sy,sz]
    Q+=(rack-Q)*bend[:,None]
    curl=smoothmask(1.492,1.545,Z)*smoothmask(1.681,1.55,Z)*ishood
    Q[:,0]+=np.sign(X)*.042*curl*smoothmask(.008,.083,abs(X))
    Q[:,2]+=.013*curl*smoothmask(.032,.12,-Y)
    Q[:,1]-=.032*smoothmask(1.201,1.38,Z)*smoothmask(.19,.126,abs(X))*smoothmask(.025,.105,Y)*smoothmask(1.594,1.445,Z)
    Q=preserve(hood,Q,T,.621+.66*(1.-ishood.astype(float)),2)
    fit=np.interp(Q[:,2],[.94,1.12,1.214,1.257,1.343,1.402,1.468],[.186,.147,.144,.137,.117,.102,.088])
    Q[:,1]-=np.maximum(0.,Q[:,1]-fit)*.798*smoothmask(.135,.051,abs(Q[:,0]))*smoothmask(1.518,1.442,Q[:,2])
    wi=np.r_[T[:,0],T[:,1],T[:,2]]
    wj=np.r_[T[:,1],T[:,2],T[:,0]]
    A=coo_matrix((np.ones(len(wi)),(wi,wj)),shape=(len(P),len(P))).tocsr()
    D=A.sum(axis=1).A1
    seam=smoothmask(.148,.238,arc)*smoothmask(.397,.259,arc)*smoothmask(1.25,1.402,Z)
    for _ in range(8):
        Q+=((A@Q)/np.maximum(1.,D[:,None])-Q)*(.471*seam+.13*cap)[:,None]
    part=.437*smoothmask(.09,.182,arc)*smoothmask(.568,.275,arc)
    for _ in range(5):
        W0+=((A@W0)/np.maximum(1.,D[:,None])-W0)*part[:,None]
    C=np.ones((len(P),4))*255
    # The original ivory sports panel is re-dyed to a darker slate colour.
    sel=smoothmask(.236,.322,arc)*smoothmask(.586,.443,arc)
    C[:,:3]-=np.outer(sel,[214,208,201])
    C[:,:3]+=np.outer(.27*sel*np.sin(z*116.-23*y),[20.,12.,8.])
    from raincoat import gather,trim
    Q,T,U,W0,C=gather(Q,T,U,W0,C,arc,arm,sel)
    matname='PersonCoat'
    m.world.mat(spec(matname,fabric/'Garment2_4k.jpg',rough=.652,kind='woven',clothProfile='shell',strength=1.967,two=True))
    put(m,K,W,matname,Q,T,U,W0,C)
    trim(m,K,W,Q,T,U,W0)
def get_obj(name):
    path=next(make.rglob(name+'.obj'))
    p=[];tex=[];tri=[];textri=[]
    for l in path.read_text(errors='replace').splitlines():
        if l.startswith('v '):p.append(list(map(float,l.split()[1:4])))
        if l.startswith('vt '):tex.append(list(map(float,l.split()[1:3])))
        if l.startswith('f '):
            pairs=[[int(v)-1 for v in word.split('/')[:2]] for word in l.split()[1:]]
            for j in range(1,len(pairs)-1):
                a,b,c=pairs[0],pairs[j],pairs[j+1]
                tri.append((a[0],b[0],c[0]));textri.append((a[1],b[1],c[1]))
    F=np.array(tri,dtype='i4')
    U=np.array(tex)[np.array(textri)]
    U[:,:,1]=1.-U[:,:,1]
    return path.parent,np.array(p),F,U
def refine(p,f,uv,amt=.27):
    # Shared edge subdivision with separate UV seams and an open cuff.
    n=len(p)
    e=np.stack([f[:,i] for i in (0,1,1,2,2,0)],-1).reshape(-1,2)
    E,remap,count=np.unique(np.sort(e,axis=1),axis=0,return_inverse=True,return_counts=True)
    a,b,c=f.T;u,v,w=(n+remap.reshape(-1,3)).T
    H=np.vstack([np.c_[a,u,w],np.c_[u,b,v],np.c_[w,v,c],np.c_[u,v,w]])
    U=np.concatenate([uv,(uv+uv[:,[1,2,0]])*.5],axis=1)
    U=np.concatenate([U[:,j] for j in [[0,3,5],[3,1,4],[5,4,2],[3,4,5]]])
    q=np.vstack([p,p[E].mean(1)])
    s=E[:,0];t=E[:,1]
    A=coo_matrix((np.ones(len(s)*2),(np.r_[s,t],np.r_[t,s])),shape=(n,n)).tocsr()
    alpha=np.full(n,amt,dtype=float);alpha[np.unique(E[count==1])]=.018
    q[:n]+=(A@p/np.maximum(1.,np.asarray(A.sum(axis=1)))-p)*alpha[:,None]
    return q,H,U
def lowerweights(Q):
    allw=weights(Q)
    x,y,z=Q.T
    ankle=1.-smoothmask(.082,.21,z)
    upper=smoothmask(.413,.577,z)
    hip=smoothmask(.776,.992,z)
    hip=np.maximum(hip,smoothmask(.713,.879,z)*(1.-smoothmask(.012,.067,np.abs(x))))
    for s,sign in [('_l',1.),('_r',-1.)]:
        side=(x*sign>=0.)*(1.-hip)
        allw[:,idx['foot'+s]]+=ankle*side
        allw[:,idx['calf'+s]]+=(1.-ankle)*(1.-upper)*side
        allw[:,idx['thigh'+s]]+=upper*side
    spine(allw,x,z,hip)
    return allw
def denim(m,K,W,style):
    d,p,f,U=get_obj('male-classic-jeans')
    for g in [.157,.135]:p,f,U=refine(p,f,U,g)
    x,h,y=p.T
    z=np.interp(h,[-7.557,-6.18,-3.09,.006,1.514,2.588],[.087,.217,.501,.809,.957,1.035])
    # Low-volume dressing allowance where the coat sits over the waistband.
    loc=np.interp(h,[-7.57,-6.,-4.,-3.,-1.,.34],[.063,.061,.052,.034,.02,.0])
    center=np.interp(h,[-7.57,-6.,-4.,-3.,-1.,0.,2.6],[.021,.008,.008,.034,.038,.027,.028])
    px=x*.104-np.sign(x)*loc*smoothmask(0.,.45,np.abs(x))
    py=y*.105-center+np.interp(z,[.068,.198,.51,.823,1.05],[-.011,.0,.028,.029,.021])
    dx=px-np.sign(x)*np.interp(z,[.088,.5,.818],[.141,.123,.101])
    dy=py-.026*smoothmask(.116,.499,z)
    r=np.hypot(dx,dy)
    ang=np.arctan2(dy,dx)+np.sign(x)*.47
    knee=np.exp(-((z-.499)/.119)**2)*(.47+.53*smoothmask(.025,-.024,dy))
    hem=np.exp(-((z-.153)/.076)**2)
    seam=np.sin(74.*z+1.43*np.sin(3.*ang+z*17.)+1.04*np.cos(ang-.777)+np.sign(x))
    delta=(knee*.0047+hem*.0053)*(seam+.293*np.sin(134.*z+np.cos(ang*2.67)))
    px+=dx/np.maximum(.018,r)*delta
    py+=dy/np.maximum(.018,r)*delta
    tuck=smoothmask(.878,.961,z)
    px*=1.-tuck*.076;py+=tuck*.137*(.023-py)
    # Orient the source OBJ's right-handed Y-up coordinates for UE.
    Q=np.c_[px,py,z]
    tag='RivetedDenim'
    m.world.mat(spec(tag,d/'male-classic-jeans.png',d/'male-classic-jeans-norm.png',rough=.728,kind='woven',clothProfile='lower',strength=1.882,two=True,gl=True))
    put(m,K,W,tag,Q,f,U,lowerweights(Q),c='d7ebff',back=True)
def trainers(m,K,W):
    P,T,U,ids=topology(4,347)
    sole=np.load(work/'m4.npz')
    Q=np.zeros_like(P)
    for j,s in [(0,'_r'),(1,'_l')]:
        src=np.isin(ids,sole['arr_'+str(j)])
        allpts=src|np.isin(ids,sole['arr_'+str(j+2)])
        X=P[src];ctr=X.mean(0)
        _,_,R=np.linalg.svd(X-ctr,full_matrices=False)
        forward=R[0]*np.sign(R[0,1]);forward[2]=0;forward=unitvec(forward)
        side=unitvec(np.cross(forward,[0.,0.,1.]))
        local=P[allpts]-ctr
        heel=J['foot'+s]
        dir0=unitvec((J['ball'+s]-heel)*[1.,1.,0.])
        right=np.cross(dir0,[0,0,1.])
        Q[allpts]=np.outer(local@side*1.046,right)+np.outer(local@forward+.061,dir0)+heel*[1.,1.,0.]
        Q[allpts,2]=P[allpts,2]-X[:,2].min()+.001
    t=weights(P)
    for s,d in [('_l',1.),('_r',-1.)]:
        side=(Q[:,0]*d>0)
        front=smoothmask(.086,.147,Q[:,1])
        t[:,idx['ball'+s]]+=side*front
        t[:,idx['foot'+s]]+=side*(1.-front)
    name='KnitTrainers'
    m.world.mat(spec(name,fabric/'Shoes1_4k.jpg',rough=.597,kind='person',strength=1.537,two=True))
    put(m,K,W,name,Q,T,U,t)
def outfit(w,style):
    m=w.mesh('Rig%02d'%style,'Wardrobe',auto=False,nanite=False)
    K=[];W=[]
    jacket(m,K,W,style)
    denim(m,K,W,style)
    trainers(m,K,W)
    return m,K,W

