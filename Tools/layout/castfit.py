"""Personalized faces, hair, gaze and speech. All distances in metres in UE skeletal reference space."""
from heads import *
from scipy.spatial.transform import Rotation
from rig import idx,local,axis,S
from collections import Counter
# Base, secondary, amount, hairstyle, brow variation, eye centre YZ, independent contour scales, hair shade, neckband.
# Blend shape customization here uses the local source meshes' matching topology, not an online rig.
FITS={
 1: ('Bo','Aera',.341,'S_Casual','M_Messy',(.107,1.689),(.948,.986,.978),'241e1b','18222d'),
 2: ('Aoi','Bo',.342,'S_Clean','M_Natural',(.102,1.685),(.991,.96,.958),'252222','6e7371'),
 3: ('Bo','Bruce',.26,'S_SweptUp','L_Shaded',(.103,1.685),(.951,1.,.956),'272322','596f79'),
 6: ('Aera','Tuya',.269,'M_BobMessy','M_Natural',(.126,1.685),(.991,1.,.992),'37281c','9b593a'),
 12:('Tuya','Aera',.348,'S_PulledBack','M_Fine',(.109,1.685),(.985,1.,1.),'31231d','dbd6c8'),
 13:('Aoi','Walter',.474,'S_RecedeMessy','M_Messy',(.113,1.687),(1.,1.,.982),'64615c','796253'),
 14:('Sook-ja','Tuya',.118,'S_Updo','M_Fine',(.126,1.676),(.975,.97,.997),'6b6764','554542'),
 16:('Aera','Vivian',.185,'S_LowPonytail','M_Natural',(.103,1.687),(.967,1.,1.),'231a16','37332f'),
 17:('Aera','Sook-ja',.448,'S_Updo','L_Shaded',(.118,1.685),(.997,1.,1.015),'27201e','42332a'),
 23:('Bo','Aoi',.379,'S_BrushCut','M_Natural',(.111,1.679),(.931,.967,.944),'211d1b','172d31')}
FITS.update({
 24:('Bo','Aoi',.568,'S_SweptUp','M_Messy',(.107,1.678),(.995,.988,1.014),'40281f','731e11'),
 25:('Tuya','Aera',.433,'S_LowPonytail','L_Shaded',(.109,1.681),(.943,.974,.958),'502922','2b334e'),
 26:('Aoi','Walter',.242,'S_Clean','M_Natural',(.114,1.681),(1.057,.977,1.018),'54504c','254065'),
 27:('Aoi','Bo',.683,'S_BrushCut','L_Shaded',(.104,1.686),(1.04,1.027,.974),'201917','3a3b3e'),
 28:('Bo','Kelvin',.357,'S_Casual','M_Natural',(.113,1.682),(.957,.978,.934),'332824','6a2924'),
 29:('Sook-ja','Aera',.384,'S_PulledBack','M_Messy',(.125,1.683),(.989,1.012,.965),'433227','2b3045')})
FITS.update({
 30:('Aoi','Bo',.164,'S_BrushCut','M_Natural',(.103,1.685),(1.01,.986,.977),'271f1a','d4cabc'),
 31:('Tuya','Aera',.236,'S_Updo','M_Fine',(.116,1.687),(.98,1.,1.021),'201717','a15447')})
from screenroles import CAST
FITS[1]=CAST['B'] # selection sheet TryB, user choice 1
FULL={1,13,14,16,17,23,24,25}
def normal(q):
    return q/np.maximum(np.linalg.norm(q,axis=-1,keepdims=True),1e-10)
def new_shape(style):
    base,second,t,hair,brow,(cy,cz),scale,*rest=FITS[style]
    A=read_head(base);B=read_head(second)
    def alignment(H):
        a=H[0][1]
        P=(H[3][1].mean(0)+H[4][1].mean(0))*.5
        skull=a[a[:,2]>P[2]-.051]
        xr=clamp(.187/np.ptp(skull[:,0]),.923,1.123)
        yr=clamp(.201/np.ptp(skull[:,1]),.942,1.13)
        zr=clamp(.107/(a[:,2].max()-P[2]),.91,1.114)
        return P,np.array([xr,yr,zr])*scale
    pa,sa=alignment(A);pb,sb=alignment(B)
    head={}
    for key,(name,P,N,U,F) in A.items():
        label,Q,M,UV,FB=B[key]
        assert P.shape==Q.shape and np.array_equal(F,FB) and np.max(abs(U-UV))<.0001
        v=(P-pa)*sa*(1.-t)+(Q-pb)*sb*t
        norm=normal((1.-t)*(N/sa)+t*(M/sb))
        x,y,z=v.T
        # Soften square jaws and tune the bridge width and chin independent of the two silhouettes.
        jaw=S((-z-.047)/.054)*S((y+.074)/.037)
        nose=np.exp(-np.square(x/.026)-np.square((z+.046)/.025))*S((y-.008)/.024)
        x+=x*(jaw*((style%5-2)*.018-(.068 if style==1 else .037))+nose*((style%3-1)*.038))
        x*=1.-.031*jaw if style==1 else 1.
        y+=nose*(.00137*((style+3)%4-1.49))-.00143*jaw
        # Adjust the lower neck to meet clothing without changing the facial anatomy.
        if key==0:
            keepz=cz+z
            neck=S((1.566-keepz)/.061)
            target=np.c_[x,y+cy]
            target[:,1]-=np.interp(keepz,[1.49,1.544,1.58],[.002,.003,.017])
            r=np.sqrt((target[:,0]/.069)**2+(target[:,1]/.071)**2)
            gain=np.maximum(.514,1.-neck*.47)
            gain=np.minimum(gain,1.-neck*(1.-1./np.maximum(r,1.)))
            x[:]=x*gain
            y[:]=(y+cy)*gain-cy
        if key in (0,6,7,8):
            # Relax the upper lid following the eyeball rather than raising the brow.
            lid=S((.020-np.abs(np.abs(x)-.031))/.012)*S((y+.002)/.01)
            lid*=S((z+.0022)/.0048)*S((.017-z)/.011)
            d=lid*({1:.00122,13:.00067,17:.00069,23:.00084,24:.00074}.get(style,.00042))
            y-=d*.164
            z+=d
        if style==1 and second!='Aera':
            from screenroles import sculpt
            sculpt(x,y,z,key)
        pos=v+[0.,cy,cz]
        head[key]=(pos,norm,U,F[:,[0,2,1]].copy())
    return head
def morphs(style,**kwargs):
    P,U,part=kwargs['P'],kwargs['U'],kwargs['part']
    x,y,z=P.T
    cy,cz=FITS[style][5]
    a=np.abs(x);b=y-cy;c=z-cz
    jaw=np.zeros(P.shape,dtype='f4')
    blink=np.zeros(P.shape,dtype='f4')
    smile=np.zeros(P.shape,dtype='f4')
    round_lip=np.zeros_like(smile); wide=np.zeros_like(smile)
    lift=np.zeros_like(smile); press=np.zeros_like(smile)
    # Gaps between the inner lips are encoded in the UV island. A smooth geometric blend back to
    # the masseter lets the lower teeth and chin track the mouth while the cheek stays anchored.
    if part==0:
        u,v=U.T
        inface=S((b+.099)/.077)*S((c+.171)/.054)
        lip=S((v-.583)/.009)
        inner=(v<.129)&(c<-.043)
        upper=S((-.053-c)/.048)
        area=S((.048-a)/.022)*S((b+.002)/.022)*S((-.048-c)/.022)*S((c+.103)/.015)
        upper=np.where(inner,S((-.071-c)/.006),upper)
        lower=(upper*(1.-area)+lip*area)*inface
        lower=np.where(inner,upper*inface,lower)
        jaw[:,1]=-.0039*lower+.00158*area*(1.-lip)
        jaw[:,2]=-.0144*lower+.0026*area*(1.-lip)
        g=np.exp(-np.square((a-.028)/.021)-np.square((c+.068)/.023))*S((b+.008)/.024)
        smile[:,0]=np.sign(x)*.0029*g;smile[:,1]=-.0019*g;smile[:,2]=.0047*g
        # Preserve lip thickness on rounded and spread vowels. Carry the inner
        # vermilion border along, tapering the effect towards the cheek.
        h=np.exp(-((c+.07)/.016)**2)*S((.043-a)/.017)*S((b+.006)/.018)
        round_lip[:,0]=-.219*x*h
        round_lip[:,1]=.0056*h*(1.-.45*S((a-.009)/.021))
        round_lip[:,2]=(.00115-.00207*lip)*h
        wide[:,0]=.118*x*h;wide[:,1]=-.00205*h;wide[:,2]=.00196*h*(1.-lip)
    elif part in (1,2):
        lower=S((-.072-c)/.007)
        jaw[:,1]=-.0033*lower
        jaw[:,2]=-.0121*lower
    if part in (0,6,7,8):
        dx=(a-.0325)/.016
        spread=S((1.224-abs(dx))/.585)
        affected=S((b+.004)/.011)*S((.024-abs(c))/.014)*spread
        if part==0:
            v=U[:,1]
            lower=S((v-.3789)/.0044)
            lower=np.where(v<.128,S((-.002-c)/.0024),lower)
        else:lower=S((-.001-c)/.004)
        blink[:,2]=affected*(lower*.00266-(1.-lower)*.00833)
        blink[:,1]=.00096*affected
    if part in (0,9):
        # The hair cards and brow skin follow the same continuous field.
        brow=np.exp(-((c-.019)/.0138)**2-((a-.030)/.028)**2)*S((b+.027)/.029)
        brow*=S((c-.001)/.009)*(1.+.18*np.sign(x))
        lift[:,2]=.00585*brow
        lift[:,1]=-.00072*brow
        press[:,0]=-.00275*brow*np.sign(x)
        press[:,2]=-.0034*brow
        press[:,1]=.00115*brow
    return jaw,blink,smile,round_lip,wide,lift,press
def eyeshape(p):
    # Eyeballs use their own yaw/pitch in material space, computed from model-space coordinates.
    q=(p.max(0)+p.min(0))*.5
    D=normal(p-q)
    u=(D[:,0]*.693+.50);v=.50-D[:,2]*.693
    U=np.c_[u,v]
    U[D[:,1]<0]=[.049,.089]
    return U
def neckline(style):
    cy={1:.007,2:-.003,3:-.003,13:.008,14:.021,17:.014,16:.003,23:-.004}.get(style,.013)
    a={1:.082,13:.082,2:.077,3:.079,23:.081,16:.067,17:.066,14:.068,6:.069,12:.069}.get(style,.068 if style in (25,29,31) else .078)
    return a,cy
def refine_seam(style,m,K,W):
    data=np.frombuffer(bytes(m.verts),dtype='<f4').reshape(-1,9).copy()
    p=data[:,:3]
    X,Y,Z=p.T
    old_k=np.vstack(K);old_w=np.vstack(W)
    saved={};boundary=[]
    radius,centre=neckline(style)
    # An elliptical neckline, disjoint from the shoulder and zipped below the base of the skull.
    a=np.arctan2(Y-centre,X)
    d=np.hypot(X,(Y-centre)/.942)
    height=1.497-.018*np.sin(a)+.002*np.cos(2.*a)
    D=Z-height-.45*(d-radius)
    D=np.maximum(D,Z-1.521)
    if style==1:
        D=np.minimum(D,Y-centre+.056)
        D=np.minimum(D,.084-abs(X))
    keep=D<0
    cloth_col={6:'dda739',12:'e1dfd9',14:'1b325a',16:'212b3e',17:'e7e1de',13:'957142',23:'15838b',1:'142032',2:'d7d6d2',3:'99a9ba',30:'cfc8b8',31:'734139'}
    def neck_colour(x,y,z):
        tonebase=cloth_col.get(style,FITS[style][-1])
        if style in (1,13,14,16) and y>centre and abs(x)<(.076 if style==1 else .044):tonebase='dddadd'
        return np.array(col(tonebase))
    # Split every triangle at the cut, interpolating its attributes. Boundary vertices are shared
    # across adjacent triangles, so a narrow rolled seam can follow the exact edge.
    extra=[];bones=[];weights=[];pairs0={};deform=[]
    def split(i,j):
        key=tuple(sorted((i,j)))
        if key not in pairs0:
            t=float(np.clip(D[i]/(D[i]-D[j]),0,1))
            a,b=data[i],data[j]
            v=a.copy();v[:8]=(1.-t)*a[:8]+t*b[:8]
            v[3:6]=normal(v[3:6])
            v[8:].view('u1')[:]=np.rint((1.-t)*a[8:].view('u1').astype(float)+t*b[8:].view('u1'))
            pairs0[key]=len(data)+len(extra)
            extra.append(v)
            w=Counter()
            for bi,weight in zip(old_k[i],old_w[i]):w[int(bi)]+=(1.-t)*weight
            for bi,weight in zip(old_k[j],old_w[j]):w[int(bi)]+=t*weight
            b0=np.zeros(4,dtype=int);w0=np.zeros(4)
            for index,(bi,bw) in enumerate(w.most_common(4)):
                b0[index]=bi;w0[index]=bw
            bones.append(b0);weights.append(w0/max(w0.sum(),1e-6))
        return pairs0[key]
    for name,arr in m.faces.items():
        I=np.asarray(arr,dtype='<i4').reshape(-1,3)
        if name.startswith('Person') or name=='Tailoring':
            cut=keep[I].sum(1)
            new=[]
            for t in I[(cut>0)&(cut<3)]:
                poly=[];bound=[]
                for j in range(3):
                    u,v=t[j],t[(j+1)%3]
                    if keep[u]:poly.append(u)
                    if keep[u]!=keep[v]:
                        c=split(u,v);poly.append(c);bound.append(c)
                for j in range(1,len(poly)-1):new.append([poly[0],poly[j],poly[j+1]])
                if len(bound)==2:boundary.append(bound)
            I=I[cut==3]
            if new:I=np.vstack([I,np.array(new,dtype=int)])
        elif name=='Fibre' and style==1:I=I[p[I,2].max(1)<1.559]
        if len(I):saved[name]=I
    if extra:
        data=np.vstack([data,extra])
        old_k=np.vstack([old_k,bones]);old_w=np.vstack([old_w,weights])
    # A smooth vertex-painted collar lining replaces any old hair and neck paint under the join.
    # The same alpha-driven material interpolation is used in UE and in the internal bind inspection.
    for k in list(saved):
        if not k.startswith('Person') or k.startswith('PersonTunic'):continue
        ids=np.unique(saved[k])
        x,y,z=data[ids,:3].T
        yc=y-centre
        t=S((z-1.462)/.044)*S((.18-abs(x))/.069)
        if style in (6,12,17):
            recovery=S((z-1.273)/.118)*np.maximum(S((.155-abs(x-.096))/.086)*S((yc-.004)/.038),S((-yc-.019)/.058))
            if style in (12,17,16):recovery=np.maximum(recovery,S((z-1.308)/.065)*S((.196-abs(x))/.071))
            t=np.maximum(t,recovery)
        if style in (1,2,3,13,14,16,23):
            t=S((z-1.476)/.035)*S((.151-abs(x))/.061)
        chosen=np.where(t>.002)[0];id2=ids[chosen]
        c0=data[:,8:].view('u1').reshape(-1,4)
        a=t[chosen,None]
        new0=np.broadcast_to(col(cloth_col[style]),(len(chosen),4)).copy()
        if style in (16,):
            inner=S((.051-abs(x[chosen]))/.015)*S((yc[chosen]-.028)/.034)
            new0[:,:3]=np.floor((1-inner[:,None])*new0[:,:3]+inner[:,None]*np.array([218,216,207]))
        c0[id2,:3]=np.rint((1.-a)*255.+a*new0[:,:3])
        c0[id2,3]=np.rint(255.-a[:,0]*255.)
        m.world.mats[k]['kind']='woven'
    selected=np.unique(np.vstack(list(saved.values())))
    rows=data[selected].copy()
    inv=np.full(len(data),-1,dtype=int);inv[selected]=np.arange(len(selected))
    m.verts=bytearray(rows.tobytes());m.count=len(rows)
    m.faces=defaultdict(lambda:array.array('I'))
    for name,t in saved.items():m.faces[name].frombytes(np.asarray(inv[t],dtype='<u4').tobytes())
    K[:]=[old_k[selected]];W[:]=[old_w[selected]]
    return data[np.asarray(boundary,dtype=int).reshape(-1,2),:3],centre
def neck_weights(p,idx):
    I=np.zeros((len(p),4),dtype='u2');weights=np.zeros((len(p),4),dtype='f4')
    a=np.array([1.408,1.518,1.557,1.591])
    codes=np.asarray([idx['spine_05'],idx['neck_01'],idx['neck_02'],idx['head']])
    j=np.clip(np.searchsorted(a,p[:,2]),1,3)
    alpha=S((p[:,2]-a[j-1])/(a[j]-a[j-1]))
    I[:,0]=codes[j-1];I[:,1]=codes[j];weights[:,0]=1-alpha;weights[:,1]=alpha
    return I,weights
def collar(m,K,W,style,boundary,centre):
    shade={2:'d3d1c5',3:'afb8c5',6:'403749',12:'c4beb5',13:'866543',14:'253955',16:'292c37',17:'b89070'}.get(style,FITS[style][-1])
    base={1:'152338',13:'f5f3e7',17:'f5efdb',23:'198689'}.get(style,shade)
    g=Mesh(m.world,'C',(0,0,0))
    female=style in (6,12,14,16,17,31)
    nsize=neckline(style)[0]
    def point(a,n,k=0.):
        back=-.018*sin(a)+.006*cos(a*2)+.0018*sin(a*5+style)
        z=1.515+back
        r,h=[(.51,-.027),(.945,.0003),(1.006,.006),(1.065,.005),(1.123,.0002),(1.145,-.013)][n]
        return ((nsize*r+k)*cos(a),centre+.005+(.938*nsize*r+k)*sin(a),z+h)
    lining={1:'152133',13:'8b673e',17:'ece5db',14:'152a43',16:'2b3542',23:'168289',6:'202332',12:'b3aba9'}.get(style,shade)
    # Connect to the last intact row of garment triangles. The join is underneath the rolled band.
    for a,b in boundary:
        s=atan2(a[1]-centre-.005,a[0]);t=atan2(b[1]-centre-.005,b[0])
        u,v=point(s,4),point(t,4)
        color=base if style in (1,16) and (a[1]+b[1])*.5>centre+.041 and abs((a[0]+b[0])*.5)<.046 else lining
        angle=atan2(float(a[1]+b[1])*.5-centre,float(a[0]+b[0])*.5)
        N=norm((cos(angle),sin(angle),1.044))
        g.quad(a,b,v,u,'NeckCloth',color,front=N,normals=(N,N,N,N))
    for i in range(72):
        a=i*pi/36;b=(i+1)*pi/36
        for n in range(5):
            A,B,C,D=point(a,n),point(a,n+1),point(b,n+1),point(b,n)
            g.quad(A,B,C,D,'NeckCloth',tone(shade,.954+.043*sin(a*13)),uv=[(a*.218,n*.051),(a*.218,(n+1)*.051),(b*.218,(n+1)*.051),(b*.218,n*.051)])
        g.tube(point(a,2),point(b,2),.00197,'NeckCloth',tone(shade,1.28),5,caps=False)
        if style in (1,2,13,17,16):
            g.beam(point(a,3,.001),point(a+.063,3,.001),.00097,'NeckCloth',tone(shade,1.9),.00096)
    v=np.frombuffer(g.verts,dtype='<f4').reshape(-1,9)
    indices,weights=neck_weights(v[:,:3],idx)
    K.append(indices);W.append(weights)
    for mat,arr in g.faces.items():m.faces[mat].extend(q+m.count for q in arr)
    m.verts.extend(g.verts);m.count+=g.count
def add_materials(w,style):
    n={13:'Aoi',17:'Aera',3:'Bo',12:'Tuya',25:'Aera',26:'Aoi',27:'Aoi',28:'Bo',29:'Sook-ja'}.get(style,FITS[style][0])
    tone0={1:1.02,13:.956,17:.902,14:.968,2:.989,3:.911,6:.946,12:1.004,16:.936,23:.879,24:.91,25:.96,26:.89,27:.981,28:.87,29:.97,30:.946,31:.992}[style]
    w.mat(spec('Complexion%02d'%style,faces/(n+'_0.png'),faces/(n+'_4.png'),rough=.497,strength=tone0,kind='skin'))
    w.mat(spec('Iris',faces/'T_EyeSclera_D.png',faces/'T_EyeSclera_N.png',rough=.136,strength=.932,kind='eye'))
    w.mat(spec('InnerEye',rough=.217,strength=1.02,kind='person',two=True))
    w.mat(spec('Smile',faces/'T_Teeth_BaseColor.png',faces/'T_Teeth_Normal.png',rough=.288,kind='person'))
    w.mat(spec( 'Keratin',rough=.429,metal=.049,kind='fibre',two=True))
    w.mat(pbr('NeckCloth','cotton_jersey',.315,rough=.788,strength=1.696,kind='person',two=True))
def expression_pack(style,face_id,P,U,start,ranges):
    parts=morphs(style,P=P,U=U,part=face_id)
    for key,delta in zip(ranges,parts):
        changed=np.flatnonzero(np.linalg.norm(delta,axis=1)>.000025)
        if not len(changed):continue
        val=np.empty((len(changed),4),dtype='<f4')
        val[:,0].view('<u4')[:]=changed+start
        val[:,1:]=delta[changed]
        ranges[key].extend(val.tobytes())
def replace_face(w,m,K,W,style):
    if getattr(m,'openhero',False):return m,K,W
    from fibres import coiffure
    add_materials(w,style)
    import wrists
    athlete=style==1 and getattr(m,'athlete',False)
    if not athlete:
        wrists.fit(m,K,W,style)
        rim,centre=refine_seam(style,m,K,W)
        collar(m,K,W,style,rim,centre)
    if style in (24,25):
        import pageant
        pageant.fit(m,K,W,style)
    parts=new_shape(style)
    if athlete:
        import athletic
        athletic.dress(m,K,W,parts)
    color,locks=coiffure(style,parts)
    ranges={k:bytearray() for k in ['Jaw','Blink','Smile','Round','Spread','BrowLift','Knit']}
    def add_piece(name,p,n,uv,t,c,face_id=None,attach=True):
        if not len(t):return
        if face_id is not None:expression_pack(style,face_id,p,uv,m.count,ranges)
        if attach:
            ik=np.zeros((len(p),4),dtype=int);ww=np.zeros((len(p),4),dtype='f4')
            ik[:,0]=idx['head'];ww[:,0]=1.
        elif athlete:ik,ww=m.shoulders
        else:ik,ww=neck_weights(p,idx)
        K.append(ik);W.append(ww)
        m.addraw(name,p,n,uv,c,t)
    for i in [0,1,3,4,7,8]:
        p,n,u,t=parts[i]
        if i==0:
            m0='Complexion%02d'%style
            if not athlete:t=t[p[t,2].min(axis=1)>1.464]
            c=color
        else:
            shade0='ffffff'
            if i==1:m0='Smile'
            if i in (3,4):
                m0='Iris'
                # Store angular iris coordinates in spare vertex channels for the preview.
                q=eyeshape(p);dist=np.linalg.norm(q-.5,axis=1)
                # Aim from individual geometric axes. The original sclera UV origins diverge.
                d=p-(p.max(0)+p.min(0))*.5
                polar=np.c_[.5+27.15*d[:,0]+.0064*np.sign(p[:,0]),.499-27.15*d[:,2]]
                w0=S((d[:,1]+.003)/.009)[:,None]
                u=polar*w0+(1.-w0)*u
                D=S((dist-.218)/.073)
                rgba=np.c_[88+167*D,57+198*D,38+217*D,255.+D*0.]
                pupil=S((dist-.065)/.053)
                rgba[:,:3]*=(.169+.831*pupil[:,None])
            if i in (7,8):m0='InnerEye';shade0='874139' if i==7 else 'a4675b'
            c=rgba.clip(0,255).astype('u1') if i in (3,4) else np.broadcast_to(col(shade0),(len(p),4)).copy()
        add_piece(m0,p,n,u,t,c,i if i not in (3,4) else None,i!=0)
    for kind,p,n,u,t,c in locks:
        add_piece('Keratin',p,n,u,t,c,6 if kind=='lash' else 9 if kind=='brow' else None)
    m.movement=[]
    for key,buffer in ranges.items():
        path=w.src/(m.name+'_'+key+'.pose')
        path.write_bytes(buffer)
        assert len(buffer)>0 and len(buffer)%16==0
        m.movement.append(dict(key=key,file=rel(path),count=len(buffer)//16,sha=hashlib.sha256(buffer).hexdigest()))
    return m,K,W
def fit_crew(w,selection=None):
    from rig import tailor,rig_file
    for style in (selection or list(FITS)):
        m,K,W=tailor(w,style)
        replace_face(w,m,K,W,style)
        from castparty import badge
        badge(w,m,K,W,style)
        from levels import lods
        levels=lods(w,style,m,K,W)
        rig_file(w,style,m,K,W)
        w.play['people'][-1].update(expressions=m.movement,lods=levels)
        print('Personalized',style,m.count,[p['count'] for p in m.movement],flush=True)
def review(w,styles):
    from rig import tailor,rig_file
    for i,style in enumerate(styles):
        m,K,W=tailor(w,style)
        replace_face(w,m,K,W,style)
        # Orthogonal and moving-jaw checks. This diagnostic uses the actual skinned source geometry.
        check=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)
        pos=check[:,:3];norms=check[:,3:6]
        q=pos.copy()
        for movement in m.movement:
            m0=np.fromfile(root/movement['file'],dtype='<f4').reshape(-1,4)
            ids=m0[:,0].view('<u4');df=m0[:,1:]
            q[ids]+=df*({'Jaw':.703,'Blink':1.,'Smile':.682,'BrowLift':.6}.get(movement['key'],0.))
        for j,coord in enumerate([pos,q]):
            obj=w.mesh('Fit_%02d_%d'%(style,j),'Tailor',auto=False)
            v=check.copy()
            v[:,:3]=local(coord);v[:,3:6]=local(norms)
            obj.verts=bytearray(v.tobytes());obj.count=len(v);obj.faces=m.faces
            w.place(obj,(-2.832*i,.474*j,0.),yaw=-22 if j==1 else 4)
            w.freeze(obj)
        w.cams.extend([
           dict(id='F'+str(style),loc=[.842-2.832*i,.137,1.695],aim=[-2.832*i,.224,1.64],hfov=65.),
           dict(id='S'+str(style),loc=[.671-2.832*i,-.161,1.709],aim=[.059-2.832*i,0.,1.659],hfov=38.),
           dict(id='P'+str(style),loc=[.321-2.832*i,-.667,1.713],aim=[.03-2.832*i,0.,1.632],hfov=46.),
           dict(id='B'+str(style),loc=[-.685-2.832*i,.083,1.702],aim=[.022-2.832*i,.08,1.617],hfov=53.)])
        from levels import lods
        levels=lods(w,style,m,K,W)
        rig_file(w,style,m,K,W)
        w.play['people'][-1].update(expressions=m.movement,lods=levels)
        print(style,m.count,sum(len(t)//3 for t in m.faces.values()),flush=True)
if __name__=='__main__':
    w=World('wardrobetest')
    review(w,[int(s) for s in sys.argv[1:]] or [1])
    w.save()

