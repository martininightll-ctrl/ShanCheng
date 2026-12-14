"""Sample strands on the corresponding UE groom rest head, then bind to the personalized scalp.
Use crossed, tapered ribbons near partings. Roots are projected with UV correspondence, not attached in world space."""
from castfit import *
@lru_cache(maxsize=3)
def origin(h):
    _,p,n,u,t=read_head(h)[0]
    _,q,d,v,f=read_head('Bo')[0]
    # The three rest heads have different vertex order but the same face UV layout.
    err,order=cKDTree(v).query(u)
    assert err.max()<.000075
    return p,n,cKDTree(p),order
def transform(name,roots,face):
    p,n,U,F=face
    a='SKM_Groom_Head_Legacy02' if np.median(roots[:,2])>1.608 else 'GroomOrigin' if name.endswith('BrushCut') else 'SKM_Groom_Head_Legacy01'
    P,N,tree,order=origin(a)
    # Some sideburn trims have almost all their roots very low. Compare plausible rest heads.
    if np.percentile(roots[:,2],94)>1.624 or name.endswith('RecedeMessy'):
        a='SKM_Groom_Head_Legacy02'
        P,N,tree,order=origin(a)
    err,ids=tree.query(roots,k=6)
    blend=1./(err+.00076)**2;blend/=blend.sum(1)[:,None]
    v=P[ids];w=p[order[ids]];O=N[ids];T=n[order[ids]]
    def mean(k):return np.einsum('ij,ijk->ik',blend,k)
    bind=mean(w-v)
    # Normalize to the interpolated target tangent plane. Remove floating or buried roots.
    dst=normal(mean(T));src=normal(mean(O))
    q=roots+bind
    correction=np.einsum('ij,ij->i',mean(w)-q,dst)
    q+=dst*np.clip(correction,-.004,.004)[:,None]
    return q,dst,src
def locks(name,face,rng,count,steps):
    groups=read_groom(name)
    total=sum(len(x[0]) for x in groups)
    segments=[];rootpoints=[]
    for L,v in groups:
        if len(L)==0:continue
        seeds=np.r_[0,np.cumsum(L)[:-1].astype(int)]
        length=min(len(L),max(19,round(count*len(L)/total)))
        selected=rng.choice(len(L),length,replace=False)
        # Bind the complete source distribution for a gradual hairline under the visible threads.
        q,n,old=transform(name,v[seeds[selected]],face)
        if name.startswith('Hair_'):
            r=np.arange(0,len(L),max(1,len(L)//19000))
            P,_,_=transform(name,v[seeds[r]],face)
            rootpoints.append(P)
        t=(L[selected]-1)[:,None]*np.linspace(0,1,steps)[None,:]
        f=np.minimum(t.astype(int),L[selected,None].astype(int)-2).clip(min=0)
        a=seeds[selected,None]+f
        p=v[a]+(v[a+1]-v[a])*(t-f)[:,:,None]
        p-=p[:,0:1].copy()
        # Small local rotation keeps roots tangent to the scalp as the silhouette changes.
        axis=np.cross(old,n)
        cp=np.einsum('ij,ij->i',n,old).clip(-.82,1)
        rot=np.cross(axis[:,None,:],p)
        p=p+rot+np.cross(axis[:,None,:],rot)/(1.+cp[:,None,None])
        if name.startswith('Eyelashes'):
            p*=.73
        if name.startswith('Hair_'):
            p*=.961
        p+=q[:,None,:]
        segments.append((p,n))
    return np.vstack([r[0] for r in segments]),np.vstack([r[1] for r in segments]),np.vstack(rootpoints) if rootpoints else None
def ribbons(p,n,rng,width,tint,kind='hair',silver=0.):
    size,steps,_=p.shape
    d=normal(np.gradient(p,axis=1))
    vel=np.linspace(0,1,steps)[None,:,None]
    out=normal(n[:,None,:]+normal(p-np.array([0.,.018,1.711]))*.71*vel)
    # Blend a slightly rotated ribbon with a predominantly outward normal, softening tangencies.
    side=normal(np.cross(out,d));rest=normal(np.cross(d,side))
    a=rng.uniform(-.97,.97,(size,1,1))+rng.uniform(-.94,.94,(size,1,1))*vel
    normal0=rest*np.cos(a)-side*np.sin(a)
    across=side*np.cos(a)+rest*np.sin(a)
    spread=width*rng.uniform(.583,1.462,(size,1,1))*(1.-.956*vel**1.87)
    if kind=='hair':
        fine=rng.random((size,1,1))<.19
        spread=np.where(fine,spread*.217,spread)
        p=p+n[:,None,:]*(.00056+.0055*fine)*vel**1.48
        p[:,0,:]-=.000612*n
    else:p=p+n[:,None,:]*.000239
    q=np.stack([p-spread*across,p+spread*across],2)
    ds=normal(normal0*.49+out*.68)
    N=np.stack((normal(ds-across*.29),normal(ds+across*.29)),axis=2)
    U=np.empty((size,steps,2,2),dtype='f4')
    U[:,:,:,0]=[.012,.986];U[:,:,:,1]=np.linspace(.01,.99,steps)[None,:,None]
    rgb=np.asarray(col(tint)[:3],dtype='f4')[None,None,:]*(.713+.34*vel)*rng.uniform(.742,1.341,(size,1,1))
    if silver>0:
        rgb=np.where(rng.random((size,1,1))<silver,rng.uniform(.45,.8,(size,1,1))*np.array([186.,177.,155.]),rgb)
    colors=np.ones((size,steps,2,4),dtype='u1')*255
    colors[:,:,:,:3]=rgb[:,:,None,:].clip(0,255).astype('u1')
    A=np.arange(0,2*size*steps,2).reshape(size,steps)[:,:-1]
    tris=np.stack((A,A+2,A+3,A,A+3,A+1),axis=-1).reshape(-1,3)
    return q.reshape(-1,3),N.reshape(-1,3),U.reshape(-1,2),tris,colors.reshape(-1,4)
def coiffure(style,head):
    rng=np.random.default_rng(311113+style*37)
    _,_,_,hair,eyebrows,_,_,shade,_=FITS[style]
    detailed=style in FULL
    records=[]
    fuzz=[]
    scalp=head[0];P,N,U,T=scalp
    C=np.full((len(P),4),255,dtype='u1')
    stem='Hair_'+hair
    if style!=23:
        trials=6368 if style==1 else 3930 if detailed else 1323
        steps=10 if style==1 else (13 if hair.startswith('M') or 'Ponytail' in hair else 8 if detailed else 6)
        p,n,roots=locks(stem,scalp,rng,trials,steps)
        if style==13:
            exposed=(((np.abs(p[:,:,0])<.0537)&(p[:,:,2]>1.787)) | ((np.abs(p[:,:,0])<.036)&(p[:,:,2]>1.763)&(p[:,:,1]>.019))).any(1)
            p,n=p[~exposed],n[~exposed]
            roots=roots[~((abs(roots[:,0])<.0537)&(roots[:,2]>1.787))]
        # Smooth the root density across neighbouring scalp vertices, leaving forehead and ears bare.
        distance=cKDTree(roots).query(P,k=4)[0][:,-1]
        mask=S((.0075-distance)/.0055)
        if style==13:mask*=.832
        C[:,:3]=(255.-np.array([205.,203.,201.])*mask[:,None]).astype('u1')
        grey=.31 if style==14 else .28 if style==13 else .18 if style==26 else .046 if style in (17,29) else .007 if style in (1,2,3) else 0.
        width=.00081 if detailed else .00169
        records.append(('Locks',*ribbons(p,n,rng,width,shade,'hair',grey)))
    else:
        C[P[:,2]>1.742,:3]=61
    for stem,layers,width,length,kind,shade in [
        ('Eyebrows_'+eyebrows,1025 if detailed else 355,.000139 if detailed else .000224,6,'brow','33231d' if style not in (13,14) else '483b36'),
        ('Eyelashes_S_Fine' if style in (14,16,17,6,12,25,29,31) else 'Eyelashes_S_Sparse',265 if detailed else 91,.000087 if detailed else .000131,5,'lash','251917')]:
        p,n,_=locks(stem,scalp,rng,layers,length)
        records.append((kind,*ribbons(p,n,rng,width,shade,kind,.09 if style in (13,14) else 0)))
    if detailed:
        y,z=FITS[style][5]
        ok=(P[:,1]>y-.092)&(P[:,2]>z-.117)&(P[:,2]<z-.006)&(abs(P[:,0])>.033)&(N[:,1]>.02)
        ids=np.where(ok)[0]
        ids=rng.choice(ids,844,replace=len(ids)<844)
        N0=N[ids];P0=P[ids]
        v=N0*rng.uniform(.0004,.00145,(len(ids),1))+np.array([0,0,-.000631])
        p=np.stack((P0-N0*.0001,P0+v),axis=1)
        records.append(('fuzz',*ribbons(p,N0,rng,.000048,'996446','fuzz')))
    return C,records

