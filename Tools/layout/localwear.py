"""Garment retargeting for cast members. Calibrations use the individual
MakeHuman pack template rest meshes. No stock faces on the dressed mesh."""
from scancloth import *
from scipy.ndimage import gaussian_filter

# Left shoulder, elbow and hand, in decimetres in the *garment* coordinates.
kits={
 'hood':('ladieshoodiedown1','hoodietex1.png','normalshoodie.png',
       (1.61,4.503,.175),(3.11,2.845,.21),(4.195,1.774,1.607)),
 'knit':('knitted_sweater_01','Knitted_Sweater_01.png','Knitted_Sweater_01_NRM.png',
       (1.59,5.091,.157),(3.148,3.498,.162),(4.224,2.515,1.681)),
 'blue':('f_lusekofta','F_Lusekofta.png','F_Lusekofta_NRM.png',
       (1.61,4.495,.167),(3.109,2.822,.189),(4.189,1.752,1.584)),
 'shirt':('mens_shirt_untuck_elvbhp1f','shirttietex1.png',None,
       (1.84,5.993,.184),(3.641,4.047,.211),(5.018,2.728,2.094)),
 'fisher':('sweater_fisherman','shirt-knit.png','shirt-knit-NORM.png',
       (1.84,5.993,.184),(3.641,4.047,.211),(5.018,2.728,2.094)),
 'suit':('knitted_sweater_02','Knitted_Sweater_02.png','Knitted_Sweater_02_NRM.png',
       (1.59,5.091,.157),(3.148,3.498,.162),(4.224,2.515,1.681))
 }
mixes={13:('knit','caa470'),14:('blue','fff1db'),16:('shirt','dee5ff'),
       17:('knit','fff5d1'),23:('knit','32bdab'),2:('shirt','ecefff'),3:('fisher','ffecca'),
       6:('hood','f1efdc'),12:('knit','f5f7ff'),24:('knit','fff7aa'),25:('hood','e2eeff'),
       26:('blue','f4e9d6'),27:('shirt','fee3ca'),28:('fisher','ffede5'),29:('blue','ffcfb9'),30:('shirt','f7e8ce'),31:('knit','cd6551')}
def deltas(x,y,z,sign=0.):
    return .5*np.sin(82.*y+np.cos(31.*x-13.*z)+12.*x+34.*z+sign)+.48*np.sin(64.*z+np.sin(41.*z+sign))+\
            .345*np.cos(139.*z+19.*x+sign+np.sin(47.*y))
def ramp(p,ab):
    a,b=np.asarray(ab).T
    return np.interp(p,a,b)
def forearm(p,a,b,end=.0):
    d=unitvec(b-a)
    return ((p-a)@d)/np.linalg.norm(b-a)+end
def raglan(m,K,W,style):
    kit,palette=mixes[style]
    name,tex,nor,shoulder,elbow,wrist=kits[kit]
    d,p,f,U=get_obj(name)
    seed=style*.887
    for g in ([.203,.176] if len(p)<2621 else [.18]):
        p,f,U=refine(p,f,U,g)
    female=style in (6,12,14,16,17,25,29,31)
    x,h,y=p.T
    length=shoulder[1]
    crook=shoulder[0]
    radius=np.abs(x)
    HX=h/length
    X=radius/crook
    waist=.162 if female else .183
    widen=.978 if style==13 else .962
    z0=.861 if style==13 else .849
    Z=ramp(HX,[(0.,z0),(.134,.91),(.24,.987),(.535,1.155),(.768,1.299),(1.,1.444),(1.144,1.526),(1.231,1.582)])
    if kit=='hood': Z+=.048*smoothmask(.488,.03,HX)
    if kit=='fisher': Z-=.067*smoothmask(.607,.214,HX)
    y0=ramp(HX,[(0.,.28),(.136,.196),(.274,.264),(.524,.357),(.757,.381),(.906,.225),(1.,.168),(1.16,.129)])
    wx=ramp(HX,[(0.,.114),(.22,.112),(.54,.105),(.827,.113),(1.,.105),(1.164,.101)])
    wy=ramp(HX,[(0.,.120),(.21,.116),(.68,.105),(.844,.106),(1.,.112),(1.193,.108)])
    by=ramp(HX,[(0.,.024),(.246,.02),(.571,.021),(.78,.014),(1.,.006),(1.174,.011)])
    if kit in ('shirt','fisher'):wx*=.935;wy*=.935
    if female:
        wx*=1.-.117*smoothmask(.263,.496,HX)
        wy*=1.-.037*smoothmask(.281,.621,HX)
    # Distance from the medial sleeve opening. The armhole is an S-shaped seam.
    mask=X+.279*smoothmask(.784,1.079,HX)
    arm=smoothmask(.874,1.296,mask)*smoothmask(.529,.733,HX)
    arm=np.maximum(arm,smoothmask(1.124,1.556,X))
    Q=np.c_[x*wx,(y-y0)*wy+by,Z]
    if style in (13,17,26,27):
        Q[:,1]+=.018*smoothmask(.16,.884,y)*np.exp(-((HX-.498)/.236)**2)
    if female and kit=='shirt':
        Q[:,1]+=.019*smoothmask(.33,1.27,y)*np.exp(-((HX-.782)/.127)**2)
    # Fit sleeves by projecting each elbow centre on both adjacent segments
    # and interpolating their rigid maps over an elbow-width arc.
    P=p[:,[0,2,1]]*.1
    T=np.zeros_like(Q)
    raw=weights(P)
    curve=np.zeros(len(P))
    cuff=np.zeros_like(curve)
    for sign,s in [(-1.,'_r'),(1.,'_l')]:
        A,B,C=np.array([shoulder,elbow,wrist])[:,[0,2,1]]*[.1*sign,.1,.1]
        q,r,t=[J[k+s] for k in ['upperarm','lowerarm','hand']]
        up=forearm(P,A,B)
        lo=forearm(P,B,C)
        D=unitvec(unitvec(B-A)+unitvec(C-B))
        l=(P-B)@D
        fore=smoothmask(-.069,.075,l)
        sel=(x*sign>0).astype(float)
        a0,b0=linearmap(A,B,q,r)
        a1,b1=linearmap(B,C,r,t)
        pp=P@a0.T+b0
        pr=P@a1.T+b1
        center0=q+np.outer(up,r-q);center1=r+np.outer(lo,t-r)
        puff=.023 if female else .164
        ease=(1.+puff*(1.-smoothmask(.53,.917,lo)))*widen
        center=(1.-fore[:,None])*center0+fore[:,None]*center1
        whole=(1.-fore[:,None])*pp+fore[:,None]*pr
        delta=whole-center
        R=unitvec(delta)
        bend=6.*np.sin(13.*P[:,0])+np.cos(27.*P[:,1]+seed)
        wrinkle=(.0038 if style!=16 else .0031)*np.exp(-((l-.003)/.128)**2)
        fx=wrinkle*(np.sin(101.*l+bend)+.316*np.cos(167.*l+22.*P[:,1]+sign))
        Q+=(sel*arm)[:,None]*(center+ease[:,None]*delta+R*fx[:,None]-Q)
        sleeve_weight(raw,Q,sel*arm,q,r,t,s,fore)
        T+=sel[:,None]*center
        curve+=sel*l
        cuff+=sel*lo
    near=smoothmask(.26,1.022,X)
    clav=(1.-arm)*smoothmask(.729,1.037,HX)*near
    for s,sgn in [('_l',1.),('_r',-1.)]:raw[:,idx['clavicle'+s]]+=clav*(sgn*x>=0.)
    spine(raw,x,Q[:,2],1.-arm-clav)
    Q=preserve(P,Q,f,.216+.27*arm+.26*smoothmask(.827,1.03,cuff),3)
    a,b,c=Q.T
    # Seat the waistband separately from the moving arms and maintain a
    # clearance envelope over the current trousers underneath the sweater.
    front=smoothmask(.217,1.297,y)
    neck=smoothmask(.812,1.136,HX)*smoothmask(.98,.38,X)
    Q[:,2]+=.017*smoothmask(.813,1.154,HX)*smoothmask(1.14,.558,X)
    cap=smoothmask(.058,.175,np.abs(a))*smoothmask(.326,.192,np.abs(a))*smoothmask(1.243,1.509,c)
    c-=cap*(.046 if female else .042)
    a-=np.sign(a)*cap*(.017 if female else .008)
    b+=cap*.17*(-.012-b)
    if kit=='hood':
        back=smoothmask(.032,.111,-b)*smoothmask(1.319,1.456,c)
        side=smoothmask(.056,.161,abs(a))*back
        a*=1.-side*.255
        b-=side*.018
        c-=.041*side
        hip=smoothmask(.953,.814,c)
        a*=1.-.161*hip
        b+=(.018-b)*.103*hip
    high=smoothmask(1.247,1.427,c)*smoothmask(.098,.212,np.abs(a))*smoothmask(.367,.236,np.abs(a))
    Q[:,2]-=.005*high
    chest=np.arctan2(b-.02,a)
    dr=unitvec(np.c_[a,b-.023,c*0.])
    torso=1.-arm
    rib=smoothmask(.135,.187,HX)*smoothmask(.55,.196,HX)
    line=98.*c+1.58*np.sin(3.*chest+14.*c+seed)+.59*np.sin(7*chest-seed)+np.sign(a)*a*14.
    pin=.00325*torso*(np.sin(line)+.42*np.cos(157.*c+14.*chest+np.cos(2.21*line)))
    amount=(.432+.997*rib)*pin*smoothmask(.915,.845,HX)
    Q+=dr*amount[:,None]
    E=coo_matrix((np.ones(3*len(f)),(f.reshape(-1),f[:,[1,2,0]].reshape(-1))),shape=(len(P),len(P))).tocsr()
    E=E+E.T
    deg=np.maximum(1.,E.sum(1).A1)
    seam=smoothmask(.731,1.104,mask)*smoothmask(1.69,1.234,mask)*smoothmask(.594,.764,HX)
    for _ in range(6):
        Q+=((E@Q)/deg[:,None]-Q)*(.521*seam+.104*cap)[:,None]
        raw+=((E@raw)/deg[:,None]-raw)*(.417*seam)[:,None]
    # Protect the hem over the top of the jeans, especially near the side seam.
    hem=torso*smoothmask(1.1,.977,c)
    a*=1.+hem*(.086 if kit=='fisher' else .04);b+=(b-.02)*(.176 if kit=='fisher' else .043)*hem
    colr=np.array(col(palette),float)
    dust=(.94+.055*np.sin(47*a+13*b+np.cos(24*c))+.043*np.cos(51*c+np.cos(63*b)+17*a))
    fade=.9+.11*np.cos(x*12.+np.sin(51.*h)+seed)
    if style==13:
        patina=np.exp(-((a-.151)/.09)**2-((c-1.459)/.044)**2)*.39+\
                 .2*np.exp(-((c-.956)/.11)**2)*front+.064*np.sin(13.*x+14.*h+41.*y+np.sin(102.*h))
        dust-=patina
        dust+=.117*arm*np.exp(-(curve/.054)**2)
        dust-=.147*smoothmask(.577,.829,cuff)*arm
        dust-=.213*neck
    else:dust=.968+.04*fade-.143*neck
    C=np.tile(colr,(len(P),1));C[:,:3]*=np.maximum(.237,dust)[:,None]
    if style in (23,24):
        # Sewn two-tone panels on the courier uniform and the performer's tunic.
        band=np.exp(-((curve+.077)/.019)**8)*arm
        chestband=np.exp(-((c-1.328)/.018)**8)*torso
        bands=np.maximum(band,chestband)
        C[:,:3]+=bands[:,None]*(np.array([244,237,191] if style==23 else [173,37,23])-C[:,:3])
        if style==23:
            low=smoothmask(1.016,.954,c)*torso+smoothmask(.676,.811,cuff)*arm
            C[:,:3]+=low[:,None]*(np.array([27,47,60])-C[:,:3])
    label='PersonTunic'+str(style)
    m.world.mat(spec(label,d/tex,d/nor if nor else None,rough=.49 if style==23 else .793 if kit!='shirt' else .637,kind='woven',strength=2.387 if kit!='shirt' else 2.124,two=True,gl=True,clothProfile=kit))
    put(m,K,W,label,Q,f,U,raw,c=C,back=True)
def kitout(w,style):
    m=w.mesh('Rig%02d'%style,'Wardrobe',auto=False,nanite=False)
    K=[];W=[]
    raglan(m,K,W,style)
    if style in (6,12,24,25,28,31):denim(m,K,W,style)
    else:citypants(m,K,W,style)
    if style in (2,3,6,12,23,24,25,26,28,30,31):trainers(m,K,W)
    else:shoes(m,K,W,style)
    if style in (17,23,30,31):
        from wardrobe import alter
        alter(m,K,W,style,axis,local,idx)
    return m,K,W


def citypants(m,K,W,style):
    garment={13:'m_trousers_01',14:'pants_wool',16:'pants_wool',27:'pants_wool',29:'pants_wool',3:'m_trousers_01',17:'pants_wool'}
    ref=garment.get(style,'m_trousers_01')
    d,p,f,U=get_obj(ref)
    for t in (.171,.142):p,f,U=refine(p,f,U,t)
    male=style in (2,3,13,23,24,26,27,28,30)
    x,h,y=p.T
    wide=1. if male else .924 if style==14 else .889
    wool=ref=='pants_wool'
    z=np.interp(h,[-7.66,-7.48,-6.15,-3.21,.16,.81,2.53],[.076,.094,.225,.492,.807,.87,1.042])
    # Follow the stance line, keeping the two ankles separated even at the inside crease.
    src_mid=ramp(h,[(-7.73,1.906 if wool else 1.981),(-6.,1.826),(-3.2,1.486),(-.7,1.08),(1.091,.943)])
    ctr=ramp(z,[(.073,.141),(.313,.141),(.5,.123),(.828,.111),(1.055,.091)])
    s=np.sign(x)
    tx=(x-s*src_mid)*.104*wide+s*ctr
    xfer=1.-smoothmask(.532,.88,z)
    px=tx*xfer+x*.103*wide*(1.-xfer)
    py=y*.101*(1. if male else .953)+ramp(z,[(.053,-.024),(.174,-.021),(.311,-.014),(.495,.013),(.762,.005),(.914,.001),(1.12,.009)])
    # The small graded folds keep the cloth distinct from a stretch bodysuit.
    knee=np.exp(-((z-.492)/.128)**2)
    cuff=np.exp(-((z-.159)/.077)**2)
    dx=px-s*ctr
    dy=py-np.interp(z,[.077,.485,.821],[-.006,.026,.024])
    theta=np.arctan2(dy,dx)+s*.421
    dw=(.0036*knee+.0027*cuff+.0008)*(np.sin(92.*z+1.491*np.sin(2*theta+z*16.5)+.81*np.cos(3.*theta)+s)+.29*np.sin(174.*z+np.sin(2.7*theta+z*91.3)))
    dw*=1.-smoothmask(.764,.81,z)
    px+=np.cos(theta-s*.421)*dw
    py+=np.sin(theta-s*.421)*dw
    z-=.012*smoothmask(.204,.076,z)
    hem=smoothmask(.856,.973,z)
    px*=1.-hem*.136;py+=hem*.218*(.029-py)
    P=np.c_[px,py,z]
    mat='TailWool' if wool else 'TailWork'
    d0=d/'Pants_wool.png' if wool else d/'M_Trousers_01.png'
    d1=None if wool else d/'M_Trousers_01_NRM.png'
    m.world.mat(spec(mat,d0,d1,rough=.736,kind='woven',clothProfile='lower',strength=2.473,gl=True,two=True))
    C=np.ones((len(P),4))*255.
    stain=.963-.119*np.exp(-((z-.097)/.05)**2)+.038*np.sin(61*z+32*dx+np.cos(15*dy))+.08*knee
    C[:,:3]*=stain[:,None]
    if style==13:C[:,:3]*=[.896,.893,.78]
    if style==16:C[:,:3]*=[.71,.762,.934]
    put(m,K,W,mat,P,f,U,lowerweights(P),c=C,back=True)

def shoes(m,K,W,style):
    # Leather derby shoes or work shoes with a cloth vamp. Tight sock inserts
    # close the gap to the trouser cuff when the run lifts an ankle.
    low=style==13
    d,p,f,U=get_obj('martialartshoes' if low else 'shoes_oxford_female')
    p,f,U=refine(p,f,U,.151)
    x,h,y=p.T
    sign=np.sign(x)
    z=(h-h.min())*(.095 if low else .081)+.0013
    lateral=sign*(abs(x)-1.742)*(.116 if low else .105)
    extent=.274 if low else .268
    yy=(y-y.min())*extent/np.ptp(y)-.081
    X=np.zeros_like(p);raw=weights(p)
    for s,k in [('_l',1.),('_r',-1.)]:
        a=J['foot'+s]
        D=unitvec((J['ball'+s]-a)*[1.,1.,0.]);R=np.cross(D,[0.,0.,1.])
        sel=(sign==k)
        X[sel]=np.outer(lateral[sel],R)+np.outer(yy[sel],D)+a*[1.,1.,0.]
        X[sel,2]=z[sel]
        toe=smoothmask(.084,.146,X[:,1])
        raw[:,idx['foot'+s]]+=sel*(1.-toe)
        raw[:,idx['ball'+s]]+=sel*toe
    mat='SoftShoe' if low else 'ShoeOxford'
    image=d/'martialartshoes.png' if low else d/'Shoes_Oxford.png'
    normal=d/'martialartshoes_normals.png' if low else d/'Shoes_Oxford_NRM.png'
    m.world.mat(spec(mat,image,normal,rough=.756 if low else .442,kind='person',strength=1.653,two=True,gl=True))
    put(m,K,W,mat,X,f,U,raw,c='342d27' if low else 'ecdac2',back=True)
    sole=Mesh(m.world,'BackSock',(0,0,0))
    for s,k in [('_l',1.),('_r',-1.)]:
        a=J['foot'+s]
        def pt(i,t):
            dx,dy=circle(24)[i]
            zz,w,v,of=[(.031,.041,.055,.014),(.074,.041,.061,.009),(.109,.036,.045,.001),(.225,.034,.041,.011)][t]
            return (a[0]+dx*w,a[1]+dy*v+of,zz)
        for i in range(24):
            for j in range(3):
                sole.quad(pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1),'Cuffs','2e2728',uv=[(i/13,j*.153),((i+1)/13,j*.153),((i+1)/13,(j+1)*.153),(i/13,(j+1)*.153)])
    a=np.frombuffer(sole.verts,dtype='<f4').reshape(-1,9)
    kk,ww=sparse4(lowerweights(a[:,:3]))
    m.addraw('Cuffs',a[:,:3],a[:,3:6],a[:,6:8],a[:,8:].view('u1').reshape(-1,4),np.asarray(sole.faces['Cuffs']).reshape(-1,3))
    K.append(kk);W.append(ww)

