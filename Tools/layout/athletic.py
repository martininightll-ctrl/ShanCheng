"""Sleeveless principal for the Hongyadong game. Work in reference metres.
Both skin parts share the 92-vertex shoulder seam of the Epic torsos.
The vest is patterned over this new body and skinned on the same surface.
"""
from scancloth import *
from wrists import donor,basex,normalize
from heads import read_head,faces,cKDTree
from scipy.sparse import coo_matrix
from functools import lru_cache
from scipy.spatial.transform import Rotation
base='Omari'
def gauss(x):return np.exp(-x*x)
def skinmap(j,name,p):
    side=name[-2:]
    if side not in ['_l','_r']:return trunk(p)
    if name.startswith('clavicle'):return trunk(p)
    if name.startswith(('upperarm','lowerarm','hand_')):
        if name.startswith('upperarm'):
            a,b='upperarm'+side,'lowerarm'+side
        elif name.startswith('lowerarm'):
            a,b='lowerarm'+side,'hand'+side
        else:
            M=basex(J,side)@basex(j,side).T
            return (p-j[name])@M.T+J[name]
    else:
        a=name;b=name.replace('_02_','_03_').replace('_01_','_02_').replace('metacarpal','01')
        if b==a:a=names[parents[name]]
    if a not in j or b not in j or a not in J or b not in J:return trunk(p)
    M,c=linearmap(j[a],j[b],J[a],J[b])
    return p@M.T+c
def trunk(v):
    x,y,z=v.astype(float).T
    y-=np.interp(z,[.88,1.,1.15,1.27,1.435,1.53,1.55],[.0,.004,.016,.013,.014,.006,.004])
    z+=np.interp(z,[.93,1.,1.07,1.2,1.4,1.54],[.018,.008,-.002,-.019,-.025,-.026])
    x*=np.interp(z,[.92,.969,1.012,1.084,1.194,1.329,1.434,1.501,1.56],[.932,.938,.961,.923,1.028,1.108,1.077,1.033,.993])
    y=.025+(y-.025)*np.interp(z,[.9,.97,1.045,1.091,1.231,1.351,1.453,1.536],[.931,.936,.929,.929,1.012,1.063,1.089,1.026])
    # Subtle pectoral relief, trapezius and separation of the two latissimus groups.
    a=abs(x)
    pad=gauss((a-.096)/.077)*gauss((z-1.345)/.056)*smoothmask(.032,.107,y)
    y+=.0207*pad
    y-=.0054*gauss(a/.023)*gauss((z-1.328)/.074)*smoothmask(.039,.088,y)
    y-=.0062*gauss((a-.095)/.079)*gauss((z-1.357)/.138)*smoothmask(-.009,-.079,y)
    z+=.0063*gauss((a-.103)/.052)*smoothmask(1.408,1.524,z)
    return np.c_[x,y,z]
def body():
    j,v,n,u,t,k,w=donor(base)
    keep=(v[:,2]>.874)|((abs(v[:,0])>.342)&(v[:,2]>.74))
    t=t[keep[t].all(1)]
    ids,t=np.unique(t.ravel(),return_inverse=True)
    t=t.reshape(-1,3);v=v[ids].astype(float);k=k[ids];w=w[ids]
    p=np.zeros_like(v);wm=weights(v)
    for i in np.unique(k):
        influence=(w*(k==i)).sum(1)
        active=influence>0.
        if not active.any():continue
        name=names[i]
        p[active]+=skinmap(j,name,v[active])*influence[active,None]
        if 'twist' in name:name=name.split('_twist')[0]+name[-2:]
        wm[:,idx[name]]+=influence
    # Respect the actual bend plane. Bulk is strongest over deltoid, long head of
    # biceps and brachioradialis. No scaling of knuckles or joint spacing.
    for side in ['_l','_r']:
        shoulder,elbow,wrist=(J[a+side] for a in ('upperarm','lowerarm','hand'))
        D=normalize(elbow-shoulder);U=normalize(wrist-elbow)
        d=(p-shoulder)@D
        e=(p-elbow)@U
        r=p-shoulder-D[None,:]*d[:,None]
        r2=p-elbow-U[None,:]*e[:,None]
        R=np.linalg.norm(r,axis=1);R2=np.linalg.norm(r2,axis=1)
        arm=np.clip(wm[:,idx['upperarm'+side]]+wm[:,idx['lowerarm'+side]],0,1)
        flex=gauss((d-.158)/.076)
        cap=gauss((d-.024)/.078)
        tri=gauss((d-.124)/.086)
        raise1=(.234*flex*smoothmask(-.03,.043,r[:,1])+.173*tri*smoothmask(.036,-.024,r[:,1])+.243*cap)
        raise1*=smoothmask(.116,.078,R)*smoothmask(.306,.238,d)*smoothmask(-.04,.006,d)
        deltoid=arm**.54*raise1
        ext=arm*gauss((e-.095)/.078)*.168*smoothmask(.118,.066,R2)
        outward=np.sign(shoulder[0])*normalize(np.cross(D,[0.,1.,0.]))
        # The source elbow sits medially. Fill the outer head and keep
        # the triceps clear of the body at rest, without scaling the elbow.
        bunch=arm*gauss((d-.158)/.087)*smoothmask(.311,.214,d)
        lift=.0214*bunch+.0032*cap*arm
        lift+=bunch*.0053*gauss((r[:,1]-.033)/.029)
        hollow=arm*gauss((d-.104)/.031)*gauss((r[:,1]-.038)/.024)*.0033
        p+=r*deltoid[:,None]+r2*ext[:,None]+(lift-hollow)[:,None]*outward
        p+=r2*(-.037*arm*gauss((e-.109)/.061)*smoothmask(.122,.068,R2))[:,None]
    return p,u[ids],t,wm,v


def neck(body_array,head):
    """Surface continuity between the body shoulder border and the head template."""
    from castfit import neck_weights
    p,u,t,wm,v=body_array
    Q=read_head(base)[0][1].astype(float)
    face,n,uv,h=head
    tree=cKDTree(v)
    d,j=tree.query(Q)
    band=d<.00001
    assert np.unique(j[band]).size==92
    # Keep the collar, including the trapezius and tendon insertions of the body preset.
    z=Q[:,2]
    radius=np.hypot(Q[:,0],Q[:,1]-.004)
    alpha=smoothmask(1.555,1.602,z+.037*smoothmask(.046,.126,Q[:,1]))
    cut=trunk(Q)
    cut[:,0]*=1.+.064*smoothmask(1.531,1.564,z)
    cut[:,1]+=(cut[:,1]-.008)*.042*smoothmask(1.527,1.564,z)
    k,q=neck_weights(face,idx)
    orient=weights(face)
    for b in range(4):orient[np.arange(len(z)),k[:,b]]+=q[:,b]
    # Apportion the lower neck between the clavicle and upper spine, then blend
    # back into the head chain. Critical for looking down or lifting both elbows.
    d4,j4=tree.query(Q,k=5)
    q0=1./(.00023+d4)**1.84
    q0/=q0.sum(1)[:,None]
    near=(wm[j4]*q0[:,:,None]).sum(1)
    Wmix=(smoothmask(.0001,.073,d)*smoothmask(1.469,1.567,z))[:,None]
    orient=orient*Wmix+(1-Wmix)*near
    result=alpha[:,None]*face+(1-alpha[:,None])*cut
    result[band]=p[j[band]];orient[band]=wm[j[band]]
    nn=norm_body(result,h)
    w=smoothmask(1.54,1.604,result[:,2])[:,None]
    N=unitvec(n*w+nn*(1.-w))
    out=p.copy();bn=norm_body(p,t)
    # Restore continuous normals at chart boundaries, including the face seam.
    ind=np.flatnonzero(band)
    for vi,ni in zip(ind,j[band]):
        normal=normalize(N[vi]+bn[ni]);N[vi]=normal;bn[ni]=normal
    return (out,bn,u,t,wm),(result,N,uv,h,orient)
def vest_field(v):
    x,y,z=v.T
    a=abs(x)
    front=smoothmask(-.032,.041,y)
    # Scoop neck, strong straps and a narrower back yoke.
    wide=.0907+.0048*front
    centre=1.504-(1.-front)*.008
    neck=(np.sqrt((a/wide)**2+(np.maximum(centre-z,0.)/(.080+.083*front))**2)-1.)*.094
    high=smoothmask(1.19,1.396,z)
    outer=np.interp(z,[1.16,1.24,1.29,1.37,1.44,1.515],[.212,.194,.161,.124,.139,.158])
    outer+=high*(.025*front+.017*(1.-front))*smoothmask(.026,.116,abs(y-.008))
    upper=np.maximum(outer-a,1.228-z)
    # Cut the actual lower edge above the hips and drape over the waistband.
    hem=.963+.012*np.sin(11.*x-6.*y+.642)+.009*np.cos(23.1*x+7.*y-.612)
    return np.minimum.reduce([neck,upper,z-hem,.237-a,1.569-z])


def weld(p,t):
    # Merge the two independent UV atlases for the garment only.
    used,rev=np.unique(t.ravel(),return_inverse=True)
    _,keep,remap=np.unique(np.rint(p[used]*1.e5).astype(np.int32),axis=0,return_index=True,return_inverse=True)
    return used[keep],remap[rev].reshape(-1,3)
def links(t):
    return np.unique(np.sort(t[:,[0,1,1,2,2,0]].reshape(-1,2),axis=1),axis=0,return_inverse=True,return_counts=True)
def blur_op(p,edges):
    L,R=edges.T
    A=coo_matrix((np.ones(len(L)*2),(np.r_[L,R],np.r_[R,L])),shape=(len(p),len(p))).tocsr()
    return diags(1./np.maximum(A.sum(axis=1).A.ravel(),1.))@A
def subdivide(p,t,w):
    ed,remap,c=links(t)
    a,b,c=t.T;i,j,k=remap.reshape(-1,3).T+len(p)
    T=np.vstack([np.c_[a,i,k],np.c_[i,b,j],np.c_[k,j,c],np.c_[i,j,k]])
    P=np.vstack([p,p[ed].mean(1)])
    W=np.vstack([w,w[ed].mean(1)])
    return P,T,W
def slit(p,t,w,d):
    # Exact triangle cutting and stitching with shared boundary vertices.
    e,remap,count=links(t)
    cut=(d[e[:,0]]<0)!=(d[e[:,1]]<0)
    linkidx=np.full(len(e),-1,dtype=int)
    linkidx[cut]=np.arange(np.count_nonzero(cut))+len(p)
    l,r=e[cut].T
    a=np.clip(d[l]/(d[l]-d[r]),.001,.999)[:,None]
    mids=linkidx[remap].reshape(-1,3)
    sign=d[t]>=0
    n=sign.sum(1)
    tris=[t[n==3]]
    for j in range(3):
        # First inside, other two out.
        i=(j+1)%3;k=(j+2)%3
        keep=(n==1)&sign[:,j]
        tris.append(np.c_[t[keep,j],mids[keep,j],mids[keep,k]])
        # First outside, other two in.
        keep=(n==2)&~sign[:,j]
        tris.append(np.c_[mids[keep,j],t[keep,i],t[keep,k]])
        tris.append(np.c_[mids[keep,j],t[keep,k],mids[keep,k]])
    tris=np.vstack(tris)
    ids,rev=np.unique(tris.ravel(),return_inverse=True)
    outp=np.vstack([p,p[l]*(1.-a)+p[r]*a])
    outw=np.vstack([w,w[l]*(1.-a)+w[r]*a])
    return outp[ids],rev.reshape(-1,3),outw[ids]
def cut_loops(t):
    e,_,count=links(t)
    edges=e[count==1]
    grid=defaultdict(list)
    for a,b in edges:
        grid[a].append(b);grid[b].append(a)
    bad=[(k,len(v))for k,v in grid.items() if len(v)!=2]
    assert not bad,bad[:6]
    left=set(grid);seq=[]
    while left:
        start=min(left);loop=[start];left.remove(start)
        while True:
            nxt=[k for k in grid[loop[-1]] if k in left]
            if not nxt:break
            left.remove(nxt[0]);loop.append(nxt[0])
        seq.append(np.asarray(loop))
    return seq
def tailor_cloth(bodyparts,headparts):
    p,_,_,a,w=bodyparts;v,_,_,b,vw=headparts
    alltri=np.vstack([a,b+len(p)]);orig=np.vstack([p,v]);wm=np.vstack([w,vw])
    f=vest_field(orig)
    i,t=weld(orig,alltri[f[alltri].max(1)>-.043])
    p=orig[i];w=wm[i]
    # Body-fit but no freezing of the skin's small-scale creases into knit.
    ed,_,_=links(t);A=blur_op(p,ed)
    y=p.copy()
    for _ in range(4):y+=.476*(A@y-y)
    n=norm_body(y,t)
    p=y+n*np.maximum(0.,((p-y)*n).sum(1))[:,None]*.77
    p,t,w=subdivide(p,t,w)
    ed,_,_=links(t);A=blur_op(p,ed)
    p+=.363*(A@p-p)
    n=unitvec(A@norm_body(p,t))
    d=vest_field(p)
    x,y,z=p.T
    a=abs(x)
    phi=np.arctan2(x,y-.021)
    lo=smoothmask(1.30,1.007,z)
    mid=smoothmask(.936,1.076,z)*smoothmask(1.38,1.189,z)
    side=smoothmask(.033,.172,a)
    fold=(.793*np.sin((z-.103*a)*94.+1.8*np.sin(3.45*phi-.068*z)+.4*np.cos(14.*z))+
           .58*np.cos(132.*z+1.51*np.cos(4.11*phi-.452)+5.*np.sin(1.89*phi))+
           .25*np.sin(193.*z-1.45*np.sin(7.*phi+.6)+.733))
    band=gauss((z-1.001-.012*np.cos(3*phi))/.057)
    pull=gauss((z-1.309+.259*a)/.051)*smoothmask(.006,.139,a)
    height=.0068+.0081*lo+.0032*mid+.0021*side
    height+=fold*(.0023*band+.0022*mid*(.491+side))
    height+=pull*.0027*np.sin(187.*(z+.24*a)+np.sin(4.2*phi))
    height+=.0039*gauss(x/.031)*gauss((z-1.30)/.064)
    relief=np.clip(height,.0038,.0298)
    smoothdist=smoothmask(.004,.051,d)
    # At the opening, bring the lower rolled edge within 2 mm of the shoulder.
    h=.0038+(relief-.0038)*smoothdist
    h=np.where(z<1.,relief,h)
    p=p+n*h[:,None]
    p,t,w=slit(p,t,w,d)
    loops=cut_loops(t)
    for loop in loops:
        for _ in range(7):
            for V in [p,w]:V[loop]=V[loop]*.62+.19*(V[np.roll(loop,1)]+V[np.roll(loop,-1)])
    n=norm_body(p,t)
    print("BINDINGS",[len(v) for v in loops],len(t),flush=True)
    return p,t,w,n,loops
def rigpart(m,K,W,mat,p,t,uv,skin,c,n=None,flip=False):
    if isinstance(c,str):c=np.tile(np.array(col(c),dtype=np.uint8),(len(p),1))
    if n is None:n=norm_body(p,t)
    if flip:t=t[:,[0,2,1]]
    kk,ww=sparse4(skin)
    m.addraw(mat,p,n,uv,c,t);K.append(kk);W.append(ww)
def plain_fabric(m,K,W,p,t,skin,n):
    # Warp direction follows the shoulder straps, side seams at the narrowest
    # part of the side. UV arm lengths in metres, not stretched into the neck.
    h=np.arctan2(p[:,0],p[:,1]-.018)
    U=h[t]/(2*np.pi)
    U+=np.where((np.ptp(U,axis=1)>.5)[:,None]&(U<0.),1.,0.)
    V=1.57-p[t,2]
    U+=.0055*np.sin(19.*V+12.*U)*smoothmask(.206,.559,V)
    uv=np.stack([U*4,V*4.024],axis=2)
    x,y,z=p.T
    heather=.959+.048*np.sin(33.*x+7*y)*np.cos(13.5*z)*np.cos(33.4*y-12.46*z)
    heather+=.074*gauss((z-.962)/.019)*np.cos(38.*x+5.*y)
    coat=np.c_[heather[:,None]*np.array([42.,53.,63.]),np.full(len(p),255.)].clip(0,255).astype('u1')
    put(m,K,W,'RiverRib',p,t,uv,skin,c=coat)


def stitch(m,K,W,p,n,t,wm,loop):
    # Follow the cut edge all the way round. Make the raised ribbing and the
    # turned-under lip from one surface so the trim has thickness in profile.
    c=p[loop];N=n[loop].copy()
    a,b,c0=t.T
    edges=np.vstack([np.c_[a,b],np.c_[b,c0],np.c_[c0,a]])
    if not ((edges[:,0]==loop[0])&(edges[:,1]==loop[1])).any():
        loop=loop[::-1];c=p[loop];N=n[loop].copy()
    for _ in range(4):
        N=unitvec(.44*N+.28*(np.roll(N,1,axis=0)+np.roll(N,-1,axis=0)))
    T=unitvec(np.roll(c,-1,axis=0)-np.roll(c,1,axis=0))
    Up=unitvec(np.cross(N,T))
    # Lock trim to a smoothed blend of influences in the first 9 mm of the knit.
    hem=c[:,2].mean()<1.05
    scale=1.361 if hem else 1.
    A=np.array([[.001,-.0052],[-.0013,-.0021],[-.00165,.00046],[-.001,.00198],
            [.0006,.00284],[.00172,.00292],[.00226,.00248],[.00324,.0023],
            [.00764,.00216],[.00874,.00142],[.00929,.00195],[.01031,.00165],[.0107,-.00199]])
    q=c[:,None,:]+Up[:,None,:]*A[None,:,0,None]*scale+N[:,None,:]*A[None,:,1,None]
    L=len(c);k=len(A)
    seen=wm[loop]
    weights0=np.repeat(seen,k,axis=0)
    # Folded piping. The dark line below the stitch is ambient occlusion in the yarn.
    shade=np.array([13,21,37,43,49,48,35,42,45,23,51,41,12],float)
    colors=np.tile(np.c_[shade,shade*1.112,shade*1.205,np.full(k,255)],(L,1)).astype('u1')
    length=np.linalg.norm(np.roll(c,-1,0)-c,axis=1)
    cum=np.r_[0,np.cumsum(length)]
    h=(cum[:-1]/cum[-1])*round(cum[-1]*5)
    uv=np.c_[np.repeat(h,k),np.tile(A[:,0]*5.1,L)]
    U,V=np.mgrid[0:L,0:k-1].reshape(2,-1)
    i=U*k+V;j=(U+1)%L*k+V
    tri=np.vstack([np.c_[i,j,i+1],np.c_[i+1,j,j+1]])
    rigpart(m,K,W,'RiverRib',q.reshape(-1,3),tri,uv,weights0,colors)
def complexion(v,u):
    # De-shade only the low frequency color of the neutral MH atlas.  Preserve
    # texel-level freckles, tendons and pores.  Tune to the chosen face.
    from PIL import Image
    base=np.asarray(Image.open(faces/'Victor_Binding_Basecolor.png'))[:,:,:3]
    ix,iy=((u%1.)*np.array(base.shape[:2][::-1])).astype(int).T
    c=base[iy,ix].astype(float)
    x,y,z=v.T
    high=smoothmask(1.38,1.47,z)
    arm=smoothmask(.174,.333,abs(x))
    fore=gauss((abs(x)-.369)/.053)*gauss((z-1.182)/.071)
    tone=np.array([178.,124.,94.])+high[:,None]*np.array([5.,3.,2.])
    tone+=fore[:,None]*np.array([4.,-4.,-2.])
    sun=np.clip(.926+.037*np.sin(36.*x-12.6*y)*np.cos(23.7*z-2.*y),.87,1.)
    tone*=1.+arm[:,None]*(sun-1.)[:,None]*.69
    neutral=np.clip(np.array([118.,113.,110.])*.59+c*.41,78.,170.)
    # strength=2.911 (linear intensity); store only a tint in sRGB vertex bytes
    rgb=255.*tone/neutral/2.911**(1./2.2)
    return np.c_[rgb,np.full(len(v),255)].clip(0,255).astype('u1')
def dress(m,K,W,parts):
    from castfit import neck_weights
    B,H=neck(body(),parts[0])
    p,n,u,t,a=B
    arm=abs(p[:,0])>.25
    D=vest_field(p)
    # Keep the actual skin visible through the neck and armholes. Concealed
    # chest is cut back so it cannot protrude while pitching forward.
    keep=((D<.024)&(p[:,2]>1.09))|arm
    t=t[keep[t].any(1)]
    i,t0=np.unique(t.ravel(),return_inverse=True)
    rigpart(m,K,W,'ArmSkin',p[i],t0.reshape(-1,3),u[i],a[i],complexion(p[i],u[i]),n[i])
    m.world.mat(spec('ArmSkin',faces/'Victor_Binding_Basecolor.png',faces/'Omari_Binding_Normal.png',kind='skin',rough=.582,strength=2.911))
    # The original and new neck correspondence are retained in index order
    # so the facial expression tracks, hair roots and brow map stay valid.
    P,N,U,F,O=H
    m.shoulders=sparse4(O)
    parts[0]=P,N,U,F
    bot,tri,w,normals,loops=tailor_cloth(B,H)
    m.world.mat(pbr('RiverRib','cotton_jersey',.25,rough=.716,strength=1.214,kind='woven',two=True,clothProfile='rib'))
    plain_fabric(m,K,W,bot,tri,w,normals)
    for loop in loops:stitch(m,K,W,bot,normals,tri,w,loop)
def outfit(w,style):
    m=w.mesh('Rig%02d'%style,'Wardrobe',auto=False,nanite=False)
    K=[];W=[]
    denim(m,K,W,style)
    trainers(m,K,W)
    m.athlete=True
    return m,K,W

