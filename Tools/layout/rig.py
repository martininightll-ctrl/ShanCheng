"""Fit purchased-free, licensed rest meshes to this checkout's UE Mannequin skeleton.
The .skin stream contains only nonzero skin weights and raw bone indexes in native order.
The pose on disk is the engine's A pose. The in-game pose is driven by UE animation clips.
"""
from scans import *
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix
import math
refpath=root/'Project/ShanCheng/Content/Characters/Mannequins/Meshes/SKM_Manny_Simple.uasset'
def extract_reference():
    # FReferenceSkeleton stores a count, FMeshBoneInfos and transforms in raw index order.
    p=refpath.read_bytes()
    q=p.index(b'\xff\xff\xff\xff\x05\0\0\0root\0')-12
    n=struct.unpack_from('<i',p,q)[0];q+=4;joints=[]
    for i in range(n):
        _,_,par,nc=struct.unpack_from('<4i',p,q);q+=16;name=p[q:q+nc-1].decode('ascii');q+=nc;joints.append((name,par))
        assert par<i
    assert struct.unpack_from('<i',p,q)[0]==n
    pose=np.frombuffer(p,dtype='<f8',count=n*10,offset=q+4).reshape(-1,10)
    J={};T=[];index={}
    for i,((name,par),r) in enumerate(zip(joints,pose)):
        M=np.eye(4);M[:3,:3]=Rotation.from_quat(r[:4]).as_matrix()@np.diag(r[7:]);M[:3,3]=r[4:7]*.01
        if par>=0:M=T[par]@M
        T.append(M);J[name]=M[:3,3];index[name]=i
    assert J['thigh_l'][0]>0.09 and np.linalg.norm(J['foot_r']-[-.141,-.01,.082])<.002
    return J,T,index,dict(joints)
J,T,idx,parents=extract_reference()
names=list(J)
# The source is anatomically normalised to the stature of our protagonist before fitting.
# Interpolated cut through the fused cloth at each armpit, in metres.
CUT_Z=[.64,.74,.83,.902,.98,1.11,1.22,1.3]
CUT={1:[.19,.188,.183,.186,.178,.173,.164,.156],
     2:[.214,.211,.204,.205,.2,.186,.171,.154],
     3:[.182,.183,.189,.19,.18,.173,.165,.154],
     6:[.232,.23,.23,.221,.20,.174,.148,.14],
     12:[.216,.217,.212,.213,.187,.161,.143,.144]}
# root, shoulder, elbow, wrist, ankle lateral, neck and head fore offsets
BODY={
 1:[-.021, (-.049,.176,1.392),(-.053,.210,1.121),(.010,.233,.873),.100,-.016,.0],
 2:[-.018,(-.05,.177,1.38),(-.056,.232,1.119),(.014,.267,.857),.119,-.017,.002],
 3:[-.008,(-.04,.178,1.389),(-.034,.216,1.116),(.032,.237,.860),.102,-.019,.0],
 6:[-.011,(-.047,.160,1.395),(-.041,.236,1.12),(-.004,.295,.858),.097,.00,.014],
 12:[-.011,(-.036,.160,1.397),(-.039,.209,1.134),(.021,.263,.865),.083,-.012,.0]}
CUT.update({13:[.22,.224,.226,.222,.222,.198,.183,.164],17:[.202,.203,.203,.195,.18,.159,.141,.137]})
BODY.update({13:[-.021,(-.046,.18,1.377),(-.051,.243,1.111),(.008,.27,.824),.115,-.008,.0],17:[-.008,(-.014,.165,1.391),(-.031,.22,1.111),(.022,.252,.877),.085,-.01,.001]})
INNER={13:'a37b49',17:'d2c5b3',1:'191d2a',2:'b8c0c7',3:'9fb7d2',6:'d69646',12:'bc9178'}
def axis(v):
    return np.asarray(v)@np.array([[0.,1.,0.],[-1.,0.,0.],[0.,0.,1.]])
def local(v):
    return np.asarray(v)@np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
def S(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def cutshape(z,i):return np.interp(z,CUT_Z,CUT[i])
def separate(points,tris,i):
    # Topological split at the manufactured seam, preserving the original UV seams and normals.
    x,y,z=points[tris].mean(1).T
    label=(np.sign(y)*((np.abs(y)>cutshape(z,i))&(z>.630)&(z<1.304))).astype('i4')
    u,vid=np.unique((points*1.e6).round().astype('i4'),axis=0,return_inverse=True)
    e=vid[tris]
    R=np.stack([e[:,[0,1]],e[:,[1,2]],e[:,[2,0]]],axis=1).reshape(-1,2)
    C=np.repeat(np.arange(len(tris)),3)
    U,eidx,cnt=np.unique(np.sort(R,axis=1),axis=0,return_inverse=True,return_counts=True)
    rr=eidx.argsort()[np.repeat(cnt==2,cnt)].reshape(-1,2)
    adj=C[rr]
    for _ in range(2):
        valid=label[adj[:,0]]==label[adj[:,1]]
        A=coo_matrix((np.ones(valid.sum()),adj[valid].T),(len(tris),len(tris)))
        nc,groups=connected_components(A,directed=False)
        small=np.bincount(groups)<25
        for s in np.where(small)[0]:
            m=(groups==s)
            cross=adj[m[adj[:,0]]!=m[adj[:,1]]].ravel();cross=cross[~m[cross]]
            if len(cross):label[m]=np.argmax(np.bincount(1+label[cross]))-1
    # Recover both boundaries by their welded vertex ids. A panel is fitted to each contour.
    boundary=rr[label[adj[:,0]]!=label[adj[:,1]]]
    loops=[]
    for side in (-1,1):
        rows=boundary[(label[C[boundary]]==side).any(1)]
        edges=R[rows[label[C[rows]]==side]]
        while len(edges):
            chain=[edges[0,0],edges[0,1]];edges=edges[1:]
            while len(edges) and chain[-1]!=chain[0]:
                n=np.flatnonzero(edges[:,0]==chain[-1])
                if len(n)==0:break
                j=n[0];chain.append(edges[j,1]);edges=np.delete(edges,j,0)
            if len(chain)>=4:
                rim=u[chain[:-1]]*1.e-6
                loops.append((side,rim))
    sel,rev=np.unique(tris.ravel()+np.repeat(label+1,3)*len(points),return_inverse=True)
    return sel%len(points),sel//len(points)-1,rev.reshape(-1,3),loops
def linearmap(a,b,c,d):
    a,b,c,d=map(np.asarray,(a,b,c,d))
    u=(b-a)/np.linalg.norm(b-a);v=(d-c)/np.linalg.norm(d-c)
    k=np.cross(u,v);ang=np.arctan2(np.linalg.norm(k),np.dot(u,v))
    R=Rotation.from_rotvec(k*ang/max(1e-8,np.linalg.norm(k))).as_matrix()
    ratio=np.linalg.norm(d-c)/np.linalg.norm(b-a)
    M=R@(np.eye(3)+(ratio-1)*np.outer(u,u))
    return M,c-M@a
def profiles(i):
    mid,sh,el,wr,ank,nk,hd=BODY[i]
    pp={'pelvis':(mid,0,.909),'spine_01':(mid,0,.948),'spine_02':(mid+.004,0,1.017),'spine_03':(mid+.002,0,1.089),'spine_04':(mid-.006,0,1.179),'spine_05':(mid-.025,0,1.372),'neck_01':(nk-.011,0,1.483),'neck_02':(nk,0,1.533),'head':(hd,0,1.581)}
    M={}
    for s,sig in (('_l',-1),('_r',1)):
        for n,src in [('thigh',(mid,.095,.892)),('calf',(mid-.008,ank,.471)),('foot',(mid-.030,ank,.082)),('ball',(mid+.114,ank+.025,.008)),('clavicle',(mid,.01,1.426)),('upperarm',sh),('lowerarm',el),('hand',wr)]:
            pp[n+s]=(src[0],src[1]*sig,src[2])
    for n in pp:
        M[n]=(np.eye(3),local(J[n])-pp[n])
    for s in ('_l','_r'):
        for a,b in (('upperarm','lowerarm'),('lowerarm','hand'),('thigh','calf'),('calf','foot')):
            a+=s;b+=s;M[a]=linearmap(pp[a],pp[b],local(J[a]),local(J[b]))
        M['hand'+s]=(M['lowerarm'+s][0],local(J['hand'+s])-M['lowerarm'+s][0]@pp['hand'+s])
        M['ball'+s]=M['foot'+s]
    # A continuous torso gives even chest depth despite spine curvature in the mannequin.
    for n in pp:
        if n.startswith('spine') or n.startswith('clavicle') or n.startswith('neck') or n in ('head','pelvis'):
            M[n]=(np.eye(3),np.array([.036-.80*(mid+.021),0,.045]))
    return pp,M
def bind(points,normals,arm,i,force=None):
    x,y,z=points.T
    pp,mat=profiles(i)
    Y=np.abs(y)
    W=np.zeros((len(x),len(idx)))
    def weight(n,a):W[:,idx[n]]+=a
    def dist(z,a,b):return S((z-a)/(b-a))
    leg=(1.-dist(z,.705,.988))*(1.-dist(z,.755,.942)*.13*(1.-dist(Y,.05,.115)))
    a_blend=dist(z,1.145,1.282)
    slot=dist(Y,cutshape(z,i)-.059,cutshape(z,i)+.058)
    sleeve=((arm!=0)*(1-a_blend)+slot*a_blend)*(1.-dist(z,1.385,1.477))
    clav=dist(Y,.062,.15)*dist(z,1.24,1.4)*(1.-dist(z,1.427,1.504))*(1.-sleeve)
    torso=(1.-sleeve)*(1.-leg)-clav
    spine=['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head']
    last=1.
    for nn,nn2 in zip(spine,spine[1:]):
        to=dist(z,pp[nn][2]-.016,pp[nn2][2]+.019)
        weight(nn,torso*(last-to));last=to
    weight(spine[-1],torso*last)
    for s,sig in (('_l',-1),('_r',1)):
        d=(y*sig>=0)
        thigh=dist(z,.389,.570)
        calf=dist(z,.084,.166)
        toe=dist(x,.064,.132)*(1.-dist(z,.058,.116))
        # Use the background pelvis near the inseam. Cross-thigh weighting never reaches the knees.
        span=.137
        sep=Y+.63*np.maximum(0.,.752-z)
        lateral=np.clip(sep/span,0.,1.)
        lateral=(lateral+.095*np.sin(lateral*np.pi))*np.sign(y)
        leg_part=leg*(1.-sleeve)*(.5+.5*lateral*sig)
        weight('thigh'+s,leg_part*thigh)
        weight('calf'+s,leg_part*(calf-thigh))
        weight('foot'+s,leg_part*(1-calf)*(1.-toe))
        weight('ball'+s,leg_part*(1-calf)*toe)
        el=pp['lowerarm'+s][2];wr=pp['hand'+s][2]
        elbow=dist(z,el-.072,el+.073);wrist=dist(z,wr-.032,wr+.042)
        weight('hand'+s,d*sleeve*(1.-wrist))
        weight('lowerarm'+s,d*sleeve*(wrist-elbow))
        weight('upperarm'+s,d*sleeve*elbow)
        weight('clavicle'+s,d*clav)
    if force:
        W[:]=0;W[:,idx[force]]=1.
    assert W.min()>-1.e-5 and np.max(abs(W.sum(1)-1))<1.e-4
    indexes=np.argsort(-W,axis=1,kind='stable')[:,:4]
    weights=np.take_along_axis(W,indexes,axis=1)
    weights/=weights.sum(1,keepdims=True)
    pos=np.zeros_like(points,dtype='f8');N=np.zeros_like(pos)
    for n,(A,B) in mat.items():
        ww=W[:,idx[n]]
        active=ww>0
        if not active.any():continue
        pos[active]+=(points[active]@A.T+B)*ww[active,None]
        N[active]+=(normals[active]@np.linalg.inv(A))*ww[active,None]
    N/=np.maximum(1.e-8,np.linalg.norm(N,axis=1))[:,None]
    return axis(pos),axis(N),indexes,weights


def smoothen(p,n,uv,t,arm):
    # PN-inspired edge midpoint projection with the same displacement for welded UV pairs.
    u,uid=np.unique(np.rint(p*1.e6).astype('i4'),axis=0,return_inverse=True)
    N=np.zeros((len(u),3));np.add.at(N,uid,n)
    N=N[uid]/np.maximum(1e-6,np.linalg.norm(N[uid],axis=1,keepdims=True))
    E,re=np.unique(np.sort(np.stack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]],axis=1).reshape(-1,2),axis=1),axis=0,return_inverse=True)
    a,b=E.T
    m=(p[a]+p[b])*.5
    V0,V1=N[a],N[b]
    dp=(p[b]-p[a])
    c=(V1*(dp*V1).sum(1,keepdims=True)-V0*(dp*V0).sum(1,keepdims=True))*.085
    c*=np.maximum(0.,np.minimum(1.,(V0*V1).sum(1,keepdims=True)))
    newp=np.vstack([p,m+c]);newn=np.vstack([n,n[a]+n[b]])
    newn/=np.maximum(1.e-7,np.linalg.norm(newn,axis=1,keepdims=True))
    newuv=np.vstack([uv,(uv[a]+uv[b])*.5])
    A,B,C=t.T;D,E,F=(re.reshape(-1,3)+len(p)).T
    tnew=np.vstack([np.c_[A,D,F],np.c_[D,B,E],np.c_[F,E,C],np.c_[E,F,D]])
    return newp,newn,newuv,tnew,np.r_[arm,arm[a]]
def relief(p,arm,i):
    x,y,z=p.T
    Y=abs(y)
    dx=np.zeros_like(z);dy=dx.copy()
    inner=arm==0
    mid,sh,el,wr,ank,_,_=BODY[i]
    for sleeve in (False,True):
        if sleeve:
            a=(arm!=0)*S((z-.879)/.046)*(1.-S((z-1.18)/.085))
            cx=np.interp(z,[wr[2],el[2],sh[2]],[wr[0],el[0],sh[0]])
            cy=np.interp(z,[wr[2],el[2],sh[2]],[wr[1],el[1],sh[1]])
            shape=.45+.65*np.exp(-((z-1.12)/.055)**2)+.4*np.exp(-((z-.925)/.044)**2)
        else:
            a=inner*S((z-.101)/.049)*(1.-S((z-.642)/.105))
            cx=np.interp(z,[.1,.45,.71],[mid-.03,mid-.012,mid])
            cy=ank
            shape=.28+.74*np.exp(-((z-.47)/.083)**2)+1.24*np.exp(-((z-.158)/.062)**2)
        theta=np.arctan2(Y-cy,x-cx)
        rip1=np.sin(z*113+1.7*np.sin(theta+z*17.)+1.32*np.cos(2*theta)+y*17)
        rip2=np.sin(z*165+2.1*np.sin(theta*2+z*11.37)+y*7)
        d=a*shape*(.0029*rip1+.0016*rip2)
        dx+=np.cos(theta)*d;dy+=np.sin(theta)*d
    # Finer back folds radiate outward from the scapula. No displacement on face or fingers.
    a=inner*S((z-.874)/.054)*(1-S((z-1.341)/.074))*S((-.087-x)/.051)*(1-S((Y-.103)/.064))
    dx+=a*(.0032*np.sin(63*z+5*np.cos(y*13.12))+.0029*np.sin(99.*z-4.*np.cos(y*17.42)))
    return p+np.c_[dx,dy*np.sign(y),np.zeros_like(dx)]
def tinting(i,p,arm):
    x,y,z=p.T
    rgb=np.ones_like(p)
    if i==1:
        jeans=(1.-S((z-.949)/.085))*S((z-.111)/.02)*(arm==0)
        rgb-=jeans[:,None]*[.32,.22,.014]
        worn=np.sin(z*84+3*np.sin(26*y))*np.exp(-((z-.41)/.17)**2)
        rgb+=.04*worn[:,None]
        dirt=(1.-S((z-.007)/.023))
        rgb-=dirt[:,None]*[.31,.33,.34]
        sleeve=(arm!=0)*S((z-.867)/.026)
        rgb-=sleeve[:,None]*[.045,.03,.012]
    return np.clip(np.c_[rgb, np.ones(len(x))]*255,0,255).astype('u1')

def tailor(w,style):
    if style==32:
        from v01 import outfit
        return outfit(w,style)
    if style>=41:
        from ensemble import outfit
        return outfit(w,style)
    if style==1:
        from airwave import outfit
        return outfit(w,style)
    from localwear import kitout
    return kitout(w,style)
def make_torso(w,i,style=None):
    style=i if style==None else style
    src=Source(assets/'Mint/Crowd'/(human_ids[i]+'.glb'))
    parts=list(src.pieces());assert len(parts)==1
    k,p,n,uv,t=parts[0];l,h=bounds(parts);l[:2]=(l[:2]+h[:2])*.5
    p=(p-l)*(1.764/(h[2]-l[2]))
    # Raise the low crotch on the stock trouser meshes to allow a real stride.
    x,y,z=p.T
    height={1:.093,2:.104,3:.120,6:.058,12:.051,13:.097,17:.136}[i]
    p[:,2]+=height*(1-S((abs(y)-.002)/.084))*S((z-.475)/.221)*(1.-S((z-.717)/.217))*(1.-S((abs(x+.015)-.032)/.095))
    patches=[]
    if i==17:
        from trousers import unpin
        p,n,uv,t,patches=unpin(p,n,uv,t)
    sel,arm,t,loops=separate(p,t.astype('i4'),i)
    p,n,uv=p[sel],n[sel],uv[sel]
    mat,c=src.shading(w,'Person%02d'%i,k,'person')
    if i==1:p,n,uv,t,arm=smoothen(p,n,uv,t,arm)
    from panel import seams,patches as patches_for_sleeves
    p,layout=seams(p,n,uv,arm,loops,i==1)
    w.mat(spec('Tailoring',rough=.758,two=True,kind='lining'))
    m=w.mesh('Rig%02d'%style,'Wardrobe',auto=False,nanite=False)
    K=[];W=[]
    def piece(mat,p,n,uv,t,arm,c):
        if i==1:p=relief(p,arm,i)
        q,ns,indices,weights=bind(p,n,arm,i)
        m.addraw(mat,q,ns,uv,c,t);K.append(indices);W.append(weights)
    rgba=tinting(i,p,arm)
    if style==23:
        sleeve=(arm!=0)&(p[:,2]>.895)
        jacket=(arm==0)&(p[:,2]>.819)&(p[:,2]<1.49)
        rgba[sleeve|jacket,:3]=[45,169,160]
        reflect=(p[:,2]>1.066)&(p[:,2]<1.108)
        rgba[reflect,:3]=[250,255,236]
    piece(mat,p,n,uv,t,arm,rgba)
    from PIL import Image
    cloth=np.asarray(Image.open(root/w.mats[mat]['base']))
    for panel in patches_for_sleeves(layout,n,uv,cloth,rgba):
        piece('Tailoring',*panel)
    for p,n,uv,t in patches:
        piece('Tailoring',p,n,uv,t,np.zeros(len(p)),np.broadcast_to(col('537490'),(len(p),4)))
    return m,K,W
def rig_file(w,i,m,K,W):
    K=np.vstack(K);W=np.vstack(W)
    assert len(K)==len(W)==m.count
    skin=np.empty((len(K),24),dtype='u1')
    skin[:,:8]=K.astype('<u2').view('u1')
    skin[:,8:]=W.astype('<f4').view('u1')
    path=w.src/(m.name+'.skin')
    path.write_bytes(skin.tobytes())
    w.freeze(m)
    meta=w.frozen[m.name].copy()
    height={1:1.652,23:1.748,24:1.721,25:1.624,26:1.779,27:1.69,28:1.814,29:1.59,30:1.783,31:1.653}.get(i,human_heights[i] if i<len(human_heights) else 1.75)
    meta.update(skin=rel(path),skinHash=hashlib.sha256(skin.tobytes()).hexdigest(),id=i,scale=round(height/1.809,6),name=m.name,source="Provided_YC3_asset_5000035" if i==1 else "MakeHuman+MH_Face",bones=names,stationary=False)
    if i>=41:
        from ensemble import heights
        meta.update(source='Provided_YC3_asset_%07d'%(5000000+i-40),scale=round(heights[i-40]/1.809,6))
    if i==33:meta.update(source='ShanCheng_Yusu001',scale=round(1.714/1.809,6))
    if i==32:meta.update(source='ShanCheng_Vanso_V01',scale=round(1.652/1.809,6))
    for slot in meta['slots']:w.keep.add(slot['name'])
    w.play.setdefault('people',[]).append(meta)
def synthpose(pos,N,K,W,which):
    if which==0:return pos,N
    G=[]
    for bi,(name,par) in enumerate(parents.items()):
        side=-1 if name.endswith('_l') else 1
        pose={}
        if which==1:
            pose={'upperarm':[34*side,0.,0.],'lowerarm':[0,-32.,12.*side]}
        elif which==2:
            pose={'upperarm':[26*side,38*side,0.],'lowerarm':[0.,-66,-17.*side],
                  'thigh':[0.,-36.*side,0.],'calf':[0.,43.-27.*side,0.],'foot':[0.,-14,0.],'spine':[0.,2.,-.5]}
        elif which==3:
            pose={'upperarm':[7*side,-37.,0.],'lowerarm':[0.,-45.,-20.*side],
                  'thigh':[0.,-79.,0.],'calf':[0.,82.,0.],'foot':[0.,-12.,0.]}
        A=np.eye(4)
        move=pose.get(name.split('_')[0])
        if move:
            mat=Rotation.from_euler('xyz',move,degrees=True).as_matrix()
            A[:3,:3]=axis(np.eye(3)).T@mat@axis(np.eye(3))
            A[:3,3]=J[name]-A[:3,:3]@J[name]
        if par>=0:A=G[par]@A
        G.append(A)
    M=(np.asarray(G)[K]*W[:,:,None,None]).sum(axis=1)
    P=np.einsum('ijk,ik->ij',M[:,:3,:3],pos)+M[:,:3,3]
    norm=np.einsum('ijk,ik->ij',M[:,:3,:3],N)
    return P,norm
def qc_report(w,m,i,K,W):
    K,W=np.vstack(K),np.vstack(W)
    v=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)
    colors=v[:,8:].copy().view('u1')
    alltris=np.vstack([np.array(t,dtype='i4').reshape(-1,3) for t in m.faces.values()])
    def lengths(p):
        xyz=p[alltris]
        return np.linalg.norm(xyz-xyz[:,[1,2,0]],axis=2).ravel()
    L=lengths(v[:,:3])
    report={'verts':m.count,'triangles':len(alltris),'active_bones':int(np.unique(K[W>0]).size),'max_error':float(abs(W.sum(1)-1.).max()),'unweighted':int((W.sum(1)<.99).sum()),'poses':{}}
    for a in ((0,) if i in (14,16) else (0,1,2,3)):
        P,N=synthpose(v[:,:3],v[:,3:6],K,W,a)
        assert np.isfinite(P).all()
        rr=lengths(P)/np.maximum(.0001,L)
        report['poses'][['bind','armSweep','run','seat'][a]]=dict(sole_z_m=round(float(P[:,2].min()),6),extension99=round(float(np.percentile(rr,99)),3),maximum=round(float(rr.max()),2),edges_over_2x=int((rr>2.).sum()))
        test=w.mesh('QC%02d_%d'%(i,a),'Study',auto=False)
        p=local(P);n=local(N)
        test.addraw('person',p,n,v[:,6:8],colors,alltris)
        test.faces=m.faces
        x=0.;yoff=15.*list(STYLES).index(i);y=1.345*(1.5-a)+yoff
        w.place(test,(x,y,-P[:,2].min()))
        w.freeze(test)
    w.cams.append(dict(id='P%02d'%i,loc=[x+4.332,yoff+.14,1.15],aim=[x,yoff,.941],hfov=71.,roll=0))
    return report
STYLES=tuple(CUT)+(14,16,23)
def rig_pass(w,qc=False):
    record={}
    for i in STYLES:
        m,K,W=tailor(w,i)
        if qc:record[str(i)]=qc_report(w,m,i,K,W)
        rig_file(w,i,m,K,W)
    if qc:
        w.cams.extend([dict(id='Bag',loc=[-1.464,.437,1.536],aim=[0.,.711,1.253],hfov=41.),dict(id='Rear',loc=[-2.66,.41,1.47],aim=[0,0.,1.085],hfov=68.),dict(id='Side',loc=[1.505,-3.534,1.2],aim=[0,-1.22,.905],hfov=52.),dict(id='Face',loc=[1.06,1.046,1.67],aim=[0.,.667,1.48],hfov=42.)])
        obj=dict(notes='Normalised source mesh fitted to SKM_Manny_Simple. Synthetic joint sweeps, not UE locomotion playback.',reference_positions={k:j.round(6).tolist() for k,j in J.items()},results=record)
        (root/'Logs/character_bind.json').write_text(json.dumps(obj,indent=1),encoding='utf8')
if __name__=='__main__':
    w=World('skin')
    rig_pass(w,True)
    w.save()

