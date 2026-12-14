"""Fit the preview-finger topology to the UE template's A pose and close the wrist band."""
from rig import *
from heads import faces,read_head

def normalize(v):
    return v/np.maximum(1e-9,np.linalg.norm(v,axis=-1,keepdims=True))
def basex(j,side):
    f=normalize(j['middle_01'+side]-j['hand'+side])
    d=normalize(j['index_01'+side]-j['pinky_01'+side])
    n=normalize(np.cross(f,d))
    return np.array([f,np.cross(n,f),n]).T
@lru_cache(None)
def donor(tag):
    prefix=tag+'_Binding'
    _,v,n,u,t=read_head(prefix)[0]
    table=[q.split() for q in (faces/(prefix+'.bones')).read_text().splitlines()]
    source={a[0]:np.array(a[2:],float)*.01 for a in table}
    def valid(i):
        while table[i][0] not in idx:
            new=int(table[i][1])
            if new<0:return idx['root']
            i=new
        return idx[table[i][0]]
    mapped=np.array([valid(i) for i in range(len(table))])
    inf=np.fromfile(faces/(prefix+'.inf'),dtype='<u2').reshape(-1,4,2)
    assert len(inf)==len(v)
    ids=mapped[inf[:,:,0]]
    w=np.zeros((len(v),len(J)),dtype='f4')
    np.add.at(w,(np.arange(len(v))[:,None],ids),inf[:,:,1].astype('f4'))
    k=np.argsort(-w,axis=1,kind='stable')[:,:4]
    W=np.take_along_axis(w,k,axis=1);W/=W.sum(1,keepdims=True)
    return source,v,n,u,t[:,[0,2,1]],k,W
@lru_cache(None)
def fingers(tag,side):
    source,v,n,u,t,k,w=donor(tag)
    hand='hand'+side
    arm='lowerarm'+side
    d=normalize(source[hand]-source[arm])
    mask=((v-source[hand])@d>-.142)&(v[:,0]*np.sign(source[hand][0])>.284)
    t=t[mask[t].all(1)]
    rid,idx2=np.unique(t.ravel(),return_inverse=True)
    P=v[rid];K=k[rid];W=w[rid];U=u[rid]
    Q=np.zeros_like(P); N=np.zeros_like(P)
    Palm=basex(J,side)@basex(source,side).T
    # Align finger and metacarpal vectors before applying the original vertex weights.
    for i in np.unique(K):
        name=names[i]
        a=np.where(K==i,W,0).sum(1)
        if a.max()<1e-6:continue
        if name==hand:
            R=Palm;C=J[hand]-R@source[hand]
        elif 'arm' in name:
            R,C=linearmap(source[arm],source[hand],J[arm],J[hand])
        else:
            start=name;end=start.replace('_02_','_03_').replace('_01_','_02_').replace('metacarpal','01')
            if start==end:
                # parents[] stores a skeleton index. A numeric key is absent
                # from the donor dictionary and used to leave the whole
                # fingertip in the source palm pose, folding the last joint.
                start=names[parents[name]]
                assert start in source and end in source,(tag,start,end)
            if start not in source or end not in source:
                R=Palm;C=J[hand]-R@source[hand]
            else:
                R,C=linearmap(source[start],source[end],J[start],J[end])
        Q+=a[:,None]*(P@R.T+C)
        N+=a[:,None]*(n[rid]@np.linalg.inv(R))
    return Q,normalize(N),U,idx2.reshape(-1,3),K,W
colors={1:'1a202d',2:'525968',3:'752622',6:'2a2c3a',12:'c4c3c1',13:'8b693a',14:'1e3153',16:'2d3336',17:'d1c9be',23:'15252c',24:'8a2114',25:'322941',26:'203962',27:'3a3130',28:'532820',29:'272438',30:'c6b7aa',31:'90392a'}
def fit(m,K,W,style):
    w=m.world
    sleeve=colors[style]
    tag='Walter' if style==13 else 'Aera' if style in (6,12,14,16,17,25,29,31) else 'Bo'
    texname='Hands'+tag
    w.mat(spec(texname,faces/(tag+'_Binding_Basecolor.png'),faces/(tag+'_Binding_Normal.png'),kind='skin',rough=.588,strength={'Bo':2.35,'Aera':2.688,'Walter':1.903}[tag]))
    w.mat(pbr('Cuffs','cotton_jersey',.165,rough=.795,strength=2.42,kind='person',two=True))
    V=np.frombuffer(bytes(m.verts),dtype='<f4').reshape(-1,9).copy()
    c=V[:,8:].view('u1').reshape(-1,4)
    oldk=np.vstack(K);oldw=np.vstack(W)
    mask=np.zeros(len(V),dtype=bool)
    def put(name,p,n,u,colors,t,k,weights):
        m.addraw(name,p,n,u,colors,t)
        K.append(k);W.append(weights)
    for side in ['_l','_r']:
        base=J['hand'+side]
        d=normalize(base-J['lowerarm'+side])
        lateral=normalize(np.cross(d,[0.,0.,1.]))
        up=np.cross(d,lateral)
        P=V[:,:3];coords=P-base
        a=coords@d
        sidevec=coords-a[:,None]*d
        h=np.linalg.norm(sidevec,axis=1)
        active=(h<.145)&(a>-.137)&(P[:,0]*np.sign(base[0])>.308)
        takes=np.flatnonzero(active)
        start=-.059 if style in [6,12,13,31] else -.045
        end=-.027 if style in [6,12,13,31] else -.012
        mask|=active&(a>end)
        # Sleeve axis must approach the real wrist, not the old center of the mitten.
        chosen=active&(abs(a-(start+.002))<.02)
        center=sidevec[chosen].mean(0)
        axis0=normalize(sidevec[takes]-center)
        radius=.0379 if style in (6,12,14,16,25,29,31) else .0399 if style==1 else .0431
        join=base+np.minimum(a[takes],end)[:,None]*d+radius*axis0
        alpha=S((a[takes]-(start-.082))/.082)[:,None]
        V[takes,:3]=P[takes]*(1.-alpha)+join*alpha
        V[takes,3:6]=normalize(V[takes,3:6]*(1.-alpha)+axis0*alpha)
        if style==1:
            effect=S((a[takes]-(start-.071))/.048)[:,None]
            c[takes,:3]=np.rint((1.-effect)*c[takes,:3]+effect*np.array(col(sleeve)[:3]))
            c[takes,3]=np.rint((1.-effect[:,0])*c[takes,3])
        ik=oldk[takes].copy()
        cover=alpha[:,0]>.33
        b=takes[cover]
        oldk[b]=[idx['lowerarm'+side],idx['hand'+side],0,0]
        bend=.18*S((a[b]-start+.009)/max(.03,end-start))
        oldw[b]=np.c_[1.-bend,bend,bend*0,bend*0]
        # Four interlocked cuff loops outside, two seam welts and an inward fold under the hem.
        pt=[];nr=[];uv=[];tris=[];rgba=[];blend=[]
        points=[(start-.019,.971,.78),(start-.013,1.097,.91),(start-.009,1.124,1.19),(start-.005,1.08,.87),
            (end-.011,1.12,.975),(end-.008,1.105,.85),(end-.006,1.119,1.19),(end+.002,1.116,.961),
            (end+.005,1.054,1.),(end+.006,.932,.91),(end+.004,.791,.59),(end-.005,.604,.38)]
        nx=88 if style==1 else 36
        for j,(ds,rr,grade) in enumerate(points):
            for i in range(nx+1):
                ct,st=circle(nx)[i]
                right=lateral*ct+up*st
                rib=(.00054*(-1.)**i if style==1 and j<9 else 0.)
                crease=.00057*np.cos(19.*ct+3.4*st+12.*ds)+.00046*np.sin(13.*st+21.*ds)
                pt.append(base+d*(ds+crease)+right*(rr*radius+rib))
                nr.append(normalize(right if j<8 else right*.49+d if j==8 else d if j==9 else -right))
                uv.append((i/nx*1.57,(ds-start)/.165))
                rgba.append(tone(sleeve,(.949+83.*rib)*grade))
                blend.append(.18*float(S((ds-start+.009)/max(.03,end-start))))
                if j and i:
                    h0=j*(nx+1)+i
                    tris.extend([(h0-nx-2,h0-nx-1,h0),(h0-nx-2,h0,h0-1)])
        kg=np.broadcast_to([idx['lowerarm'+side],idx['hand'+side],0,0],(len(pt),4))
        bw=np.asarray(blend);wg=np.c_[1.-bw,bw,0*bw,0*bw]
        put('Cuffs',pt,nr,uv,rgba,tris,kg,wg)
        p,n,tex,t,k,weights=fingers(tag,side)
        a=(p-base)@d
        t=t[(a[t].max(1)>start-.041)]
        ids,ix=np.unique(t.ravel(),return_inverse=True)
        k=k[ids].copy();weights=weights[ids].copy()
        # Insert the proximal wrist inside the sleeve and hide the excision edge.
        hands=p[ids].copy()
        qa=S((start-a[ids]+.012)/.045)
        hands-=(hands-(base+d*a[ids,None]))*qa[:,None]*.27
        skin='ff9d77' if style==13 else 'ffbfa0' if tag=='Bo' else 'ffc69b'
        put(texname,hands,n[ids],tex[ids],np.broadcast_to(col(skin),(len(ids),4)),ix.reshape(-1,3),k,weights)
    m.verts[:len(V)*36]=V.tobytes()
    nmore=len(m.verts)//36-len(V)
    mask=np.r_[mask,np.zeros(nmore,dtype=bool)]
    for key in list(m.faces):
        if not (key.startswith('Person') or key=='Tailoring'):continue
        t=np.frombuffer(m.faces[key],dtype='<u4').reshape(-1,3)
        t=t[~mask[t].all(1)]
        m.faces[key]=array.array('I',t.ravel().tobytes())
    K[:]=[np.vstack([oldk,np.vstack(K)[len(V):]])]
    W[:]=[np.vstack([oldw,np.vstack(W)[len(V):]])]

