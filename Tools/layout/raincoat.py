"""Small-scale tailoring details for the dark zip-up and its worn outer panels.
Works on the original scanned UV islands and shares four influences with the cloth."""
from scancloth import np,coo_matrix,J,S,smoothmask,norm_body,refine,unitvec,sparse4,spec,put
from scgeom import Mesh
from scipy.spatial import cKDTree

def pucker(x):
    # positive ridge followed by a wider shadowed return, with zero net displacement
    return np.exp(-x*x)-.63*np.exp(-.45*(x-1.38)**2)

def gather(p,t,u,w,c,arc,arm,shaded):
    n=len(p)
    blend=np.c_[p,w,c,arc,arm,shaded]
    res,t,u=refine(blend,t,u,.244)
    p=res[:,:3].copy()
    weight=res[:,3:3+w.shape[1]].copy()
    c=res[:,3+w.shape[1]:-3].copy()
    arc,arm,shaded=res[:,-3:].T
    x,y,z=p.T
    # Reduce bulk in the T seam below each acromion. Pull the loose part
    # of the sleeve slightly toward the arm bone except at the elbow.
    r=np.abs(x)
    outside=smoothmask(.132,.253,r)*smoothmask(.38,.225,r)*smoothmask(1.25,1.43,z)
    z-=.029*outside
    y-=.038*smoothmask(.167,.242,r)*smoothmask(.372,.26,r)*smoothmask(1.216,1.339,z)*(y-.013)
    # Bring down the traps and compress excess air in the rear flap, then
    # break the smooth hood with a bias seam and soft channels at the nape.
    nape=smoothmask(.042,.104,-y)*smoothmask(.169,.121,r)*smoothmask(1.266,1.398,z)
    y+=.011*nape
    z-=.0147*nape
    z-=.0077*smoothmask(.054,.143,r)*smoothmask(.204,.155,r)*smoothmask(1.354,1.472,z)
    # Preserve the dropped hood and bias the front hem slightly to one side.
    front=smoothmask(-.018,.085,y)
    drop=smoothmask(1.137,.945,z)
    z+=drop*(.0091*np.sin(21*x+4.*y)+.0043*np.sin(47*x+11*y-3.1*z))*(1.-arm)
    side=np.sign(x)
    f=front*(1.-arm)*smoothmask(1.49,1.374,z)
    seams=f*smoothmask(.012,.037,r)
    y-=.0129*seams*smoothmask(1.278,1.046,z)
    y+=.0086*smoothmask(.123,.047,r)*smoothmask(1.367,1.416,z)*smoothmask(1.466,1.439,z)*front
    nrm=norm_body(p,t)
    d=np.zeros(len(p))
    hood=1.292+.315*r+.017*np.sin(22.*x-1.7+7.1*y)
    body=1.-smoothmask(1.521,1.569,z)
    seam=nape*body
    d+=seam*(.0047*pucker((x+.0044*np.sin(22.*z)+.008)/.009)+.0078*pucker((z-hood-.044)/.014))
    d+=seam*(.0043*pucker((z-1.387-.14*x-.315*r-.009*np.sin(36.*r))/.011)+.0038*pucker((z-1.449-.235*x+.127*r)/.008))
    d+=seam*.0026*np.cos(109.*x+17.*z+1.3*np.sin(85.*z+19.*x))
    # Folds fan out from the two raglan armholes, ribs, elbow and cuff.
    for xc,width,zc,slope,curve,h,b in [
        (.133,.073,1.27,.317,-3.1,.0051,.0081),
        (-.107,.075,1.281,-.499,-1.4,.0067,.0093),
        (-.162,.054,1.247,-.318,2.3,.0047,.0079),
        (.151,.042,1.249,-.183,2.5,.0033,.0084),
        (-.091,.078,1.038,.533,-2.1,.0061,.008),
        (-.068,.054,1.012,.327,-1.6,.0052,.0068),
        (.07,.126,1.02,-.362,-.9,.0076,.0081),
        (.097,.097,1.055,-.27,1.5,.0048,.0096),
        (.079,.052,1.182,-.159,.25,.0034,.0061),
        (.118,.051,1.158,.224,.63,.0029,.0054),
        (-.081,.039,1.119,-.127,.18,.0038,.0061),
    ]:
        l=x-xc
        pinch=(z-zc-slope*l-curve*l*l+.0023*np.sin(84.*l+3.1*z))
        d+=h*seams*pucker(pinch/b)*np.exp(-(l/width)**2)
    back=(1.-front)*(1-arm)*smoothmask(1.377,1.192,z)
    for yc,slx,slr,amp,s in [(1.038,-.11,.35,.008,134.),(1.081,.14,.223,.005,116.),
             (1.115,.23,.06,.0041,94.),(1.193,.16,-.08,.0038,102.)]:
        line=(z-yc+slx*x-slr*r+.0084*np.sin(17.*x+26.*y+yc*48.))
        d+=amp*pucker(line*s)*back
    # Rolled cloth at each elbow changes direction as the arm swings.
    for s,sideid in ((1.,'_l'),(-1.,'_r')):
        b=J['lowerarm'+sideid]
        fore=unitvec(J['hand'+sideid]-b)
        upper=unitvec(b-J['upperarm'+sideid])
        coord=p-b
        l=np.where((coord@fore)<0,coord@upper,coord@fore)
        basis=np.cross(fore,[0.,1.,0.])
        out=coord@unitvec(basis)
        a=(arm*(s*x>0.))
        outward=smoothmask(-.05,.019,s*out)*a
        elbow=a*(1.-smoothmask(.06,.152,np.abs(l)))
        inset=a*(1.-smoothmask(.131,.197,np.abs(l)))
        d-=.0073*outward*smoothmask(-.05,-.186,l)
        d+=.0032*inset*np.cos(85.*l+np.sin(41.*out)+s*8.*y)-.0026*elbow
        for v,aa,bb,spread,power in [
            (-.204,-.24,.23,.03,.004),(-.171,-.56,-.21,.015,.0037),
            (-.117,.28,.23,.019,.0042),(-.096,.41,.24,.017,.0041),
            (-.052,-.48,.21,.015,.0064),(-.025,-.243,-.32,.012,.0061),
            (.018,.273,-.12,.013,.0048),(.051,.144,-.24,.014,.0046),
            (.103,.307,.17,.021,.0042),(.159,.28,.38,.009,.0041),
            (.177,.11,.19,.008,.005),(.198,.21,.155,.008,.0042)]:
            band=l-v-aa*out-bb*(y-b[1])+.0058*np.cos(42.*out-38*y+v*24.+2.38*s)
            d+=a*power*pucker(band/spread)*(.64+.286*np.sin(21.*out+29*y-15*s*v))
        # soften the break where an ivory inset was sewn over the sleeve
        m=a*smoothmask(.215,.331,arc)
        c[:,:3]=c[:,:3]*(1.-m[:,None])+(m[:,None]*255.)
    d+=.0014*(np.sin(71.*x+27*y+35*z)*np.sin(24*x-52*z)+.38*np.sin(53*x+74*y-117*z))
    p+=nrm*d[:,None]
    # The source's dropped shoulder seam was cut for a horizontal T stance.
    # Relax the edge across the sloping deltoids to avoid a shelf on the sleeve.
    i,j=t.ravel(),t[:,[1,2,0]].ravel()
    G=coo_matrix((np.ones(len(i)*2),(np.r_[i,j],np.r_[j,i])),shape=(len(p),len(p))).tocsr()
    count=np.maximum(1.,G.sum(axis=1).A1)[:,None]
    soften=smoothmask(.145,.228,r)*smoothmask(.419,.289,r)*smoothmask(1.183,1.291,z)
    for k in range(9):
        alpha=(.516*soften)[:,None]
        p+=alpha*((G@p)/count-p)
        if k<6:weight+=alpha*.815*((G@weight)/count-weight)
    # Smooth only across radial outliers, retaining the fold on the elbow itself.
    for s,part in [(1.,'_l'),(-1.,'_r')]:
        begin=J['upperarm'+part]
        axis=unitvec(J['lowerarm'+part]-begin)
        h=(p-begin)@axis
        q=p-begin-h[:,None]*axis
        L=np.linalg.norm(q,axis=1)
        fuse=smoothmask(.014,.078,h)*smoothmask(.236,.167,h)*smoothmask(.153,.21,r)*(x*s>0.)
        radius=.0815-.047*h
        p-=unitvec(q)*(np.maximum(0.,L-radius)*fuse*.745)[:,None]
        # Shallow creases in the sleeve cap curve around the bicep.
        under=seam*0.+smoothmask(.033,.122,h)*smoothmask(.239,.177,h)*smoothmask(.256,.35,r)*(x*s>0.)
        p+=unitvec(q)*(.00192*pucker((h-.153+.25*y+.16*q[:,2])/.0097)*under)[:,None]
    # The template's T shape pulls a hard step into the raglan sleeve in motion.
    # Offset the upper sleeve around the anatomical humerus, narrowing at the cuff.
    for sign,part in [(1.,'_l'),(-1.,'_r')]:
        s0=J['upperarm'+part];s1=J['lowerarm'+part];s2=J['hand'+part]
        D=unitvec(s1-s0);E=unitvec(s2-s1)
        v=p-s0;local_fore=p-s1
        l=v@D;g=local_fore@E
        active=smoothmask(.196,.31,arc)*smoothmask(.07,.209,sign*p[:,0])
        q=v-l[:,None]*D
        qr=np.linalg.norm(q,axis=1)
        target=np.interp(l,[.028,.078,.123,.164,.222,.292],[.071,.066,.061,.055,.053,.051])
        cap=active*smoothmask(.006,.11,l)*smoothmask(.264,.159,l)*smoothmask(.107,.084,qr)
        p+=unitvec(q)*((target-qr)*.545*cap)[:,None]
        # Ease behind the elbow and reduce the diameter over the mid forearm.
        forward=unitvec(local_fore-g[:,None]*E)
        gather=active*smoothmask(-.022,.072,g)*smoothmask(.229,.165,g)
        p-=forward*((.0033+.00166*np.sin(97*g+25*p[:,1]))*gather)[:,None]
    # Avoid putting texture variation into large cloudy dents. Work at cuff scale.
    underarm=smoothmask(.157,.22,np.abs(p[:,0]))*smoothmask(.373,.256,np.abs(p[:,0]))*smoothmask(1.225,1.301,p[:,2])
    for _ in range(4):p+=((G@p)/count-p)*(.44*underarm)[:,None]
    # Slight fraying, no painted logo. Subtly biased slate cloth.
    patina=.89+.052*np.sin(44*x+2.76*np.cos(17.*z))*np.sin(72*z-17*y)+.035*np.sin(32.*y+14.*z)
    c[:,:3]*=patina[:,None]*np.array([.924,.985,1.04])
    return p,t,u,weight,c

class Resample:
    def __init__(self,q,f,uv,w):
        uv=uv.astype(float)*512.
        keep=np.ones(len(uv),dtype=bool)
        self.p=q;self.t=f[keep];self.uv=uv[keep];self.w=w
        self.tree=cKDTree(self.uv.mean(1))
        self.N=norm_body(q,f)
    def map(self,Q,lift=.0021):
        Q=np.atleast_2d(Q)
        sel=self.tree.query(Q,24)[1]
        u,v,w=self.uv[sel].transpose(2,0,1,3)
        e=v-u;d=w-u;y=Q[:,None,:]-u
        cross=lambda a,b:a[:,:,0]*b[:,:,1]-a[:,:,1]*b[:,:,0]
        A=cross(e,d)
        a=cross(y,d)/np.where(abs(A)>.00001,A,1.)
        b=cross(e,y)/np.where(abs(A)>.00001,A,1.)
        B=np.stack((1.-a-b,a,b),-1)
        B[np.abs(A)<.00001]=-1.
        key=(np.arange(len(Q)),np.argmax(B.min(-1),axis=1))
        t=self.t[sel[key]];wgt=B[key].clip(0.,1.)
        wgt/=np.maximum(.001,wgt.sum(1)[:,None])
        interp=lambda X:np.einsum('nt,ntd->nd',wgt,X[t])
        P,N,W=interp(self.p),unitvec(interp(self.N)),interp(self.w)
        P+=N*lift
        return P,N,W
def trim(m,K,W,p,f,uv,wb):
    m.world.mat(spec('ZipAlloy',rough=.381,kind='person',two=True,metal=.786))
    m.world.mat(spec('HerringboneTape',rough=.71,kind='lining',two=True))
    sample=Resample(p,f,uv,wb)
    # Transfer attachment to fitted surface by UV, then weld each rolling edge to its nearest binding.
    r=Mesh(m.world,'Fastenings',(0,0,0))
    locs=[];inf=[]
    def add(x,y,lift=.0021):
        pt,n,weights=sample.map(np.column_stack(np.broadcast_arrays(x,y)),lift)
        locs.append(pt.copy());inf.append(weights)
        return pt,n
    zcol='ZipAlloy';tape='HerringboneTape'
    z=np.linspace(26.,240.,146)
    path,out=add(375.27,z,.00194)
    # Continuous tapes and interlocking metal teeth
    def span(P,normal,radius,col,kind,sides=7):
        tang=unitvec(np.gradient(P,axis=0))
        u=unitvec(np.cross(tang,normal))
        v=unitvec(np.cross(tang,u))
        angles=np.linspace(0.,np.pi*2,sides,endpoint=False)
        radial=u[:,None,:]*np.cos(angles)[None,:,None]+v[:,None,:]*np.sin(angles)[None,:,None]
        ring=P[:,None,:]+radial*radius
        ii=np.arange((len(P)-1)*sides)
        j=ii+sides
        b=ii+(1-(ii%sides==sides-1)*sides)
        faces=np.vstack([np.c_[ii,b,j],np.c_[b,b+sides,j]])
        from scgeom import col as dye
        ST=np.stack(np.broadcast_arrays(angles[None,:]*.159,np.arange(len(P))[:,None]*.14),-1)
        colors=np.broadcast_to(np.array(dye(col),dtype='u1'),(len(P)*sides,4))
        r.addraw(kind,ring.reshape(-1,3),radial.reshape(-1,3),ST.reshape(-1,2),colors,faces)
    def fell(x,y,base='1d2127',thread='615d56',lift=.00126,thick=.00115,offset=.0029,stitch=True):
        paths,n=add(x,y,lift)
        dif=np.gradient(paths,axis=0)
        side=unitvec(np.cross(n,dif))
        span(paths,n,thick,base,tape,6)
        back=paths-side*offset+n*.00009
        span(back,n,.000611,thread,tape,6)
        if stitch:
            for k in range(0,len(paths)-1,2):
                p0=paths[k]+side[k]*.00276
                p1=paths[k+1]+side[k+1]*.00276
                if np.linalg.norm(p1-p0)>.0003:r.tube(p0,p1,.000514,tape,thread,5,caps=False)
        return paths,n,side
    # Taped back yoke, rain flap and collar return follow the actual scanned cloth.
    v=np.linspace(-1.,1.,108)
    fell(121.1+v*71.,108.1-21.*v*v+2.35*v,'172128','616361',.00246,.00214,.0043)
    fell(121.1+v*71.,111.-21.*v*v+2.35*v,'262e32','504f48',.00179,.00096,.0027,False)
    for xc,s in [(191.,1.),(74.,-1.)]:
        v=np.linspace(0.,1.,64)
        fell(xc+7.84*s+1.58*np.sin(2.33*v),299.+v*118.,'252a2e','564f44',.00168,.00131,.00279)
        v=np.linspace(-1.,1.,29)
        fell(xc+v*21.,311.+np.abs(v)*12.2,'272c30','655d52',.00152,.00127,.00341,False)
    for s in (-1.,1.):
        t=np.linspace(0.,1.,61)
        fell(375.+s*(27.6+47.*np.sqrt(t+.046)),34.+74.*t,'242626','595752',.00157,.00151,.00343)
    # Small diagonal pocket, antique brass pull. No logo or text on the coat.
    t=np.linspace(0,1.,43)
    pa,na,sx=fell(398.+39.*t,104.-8.63*t,'191919','6d675e',.00262,.00305,.0045)
    span(pa+na*.00184,na,.0013,'574937',zcol,6)
    r.orb(pa[3]+na[3]*.00351,(.0058,.0033,.0045),zcol,'897c66',12,7)
    r.tube(pa[3]+na[3]*.005,pa[1]+na[1]*.008-[.001,0.,.014],.00232,zcol,'957e62',8)
    for s in (-1.,1.):
        side=unitvec(np.cross(out,np.gradient(path,axis=0)))
        span(path+s*.0037*side,out,.00186,'2b3034',tape,8)
        span(path+s*.0069*side,out,.00067,'6b6761',tape,6)
    for i in range(2,len(path)-1):
        side=unitvec(np.cross(out[i],path[i+1]-path[i-1]))
        center=path[i]+out[i]*.00136
        s=(-1.)**i
        r.tube(center-s*.00139*side,center+s*.00315*side,.00121,zcol,('766f60','8a8173','5e605e')[i%3],6)
    a=path[2]+out[2]*.0057
    r.box(a,(.013,.0079,.019),zcol,'948971',bevel=.0024)
    r.tube(a+[0.,.002,.004],a+[.001,.007,-.003],.0023,zcol,'cebf9f',9)
    b=a+[.004,.008,-.028]
    for side in (1,-1):
        r.tube(a+[.004*side,.006,-.002],b+[.005*side,0,.002],.0016,zcol,'ad9979',8)
    r.tube(b+[-.005,0,.002],b+[.005,0,.002],.00178,zcol,'cfbaa4',8)
    # Pocket openings and a worn double seam. Drawcord length intentionally differs between sides.
    for s in (1.,-1.):
        v=np.linspace(0.,1.,48)
        x=375.+s*(42.+24.*v**1.74)
        a,b=add(x,154.+68.*v,.00171)
        span(a,b,.0026,'262931',tape)
        a,b=add(x-s*2.61,154.+68.*v,.0011)
        span(a,b,.00087,'514e4b',tape,6)
        t=np.linspace(0,1.,53)
        xx=375.+s*(26.-9.7*t+2.48*np.sin(4.496*t+.68*s))
        yy=29.+t*(74.+6.*s)
        a,n=add(xx,yy,.0057)
        a[:,1]=np.maximum(a[:,1],np.interp(a[:,2],[1.16,1.238,1.38,1.427,1.473],[.154,.156,.133,.111,.089]))
        a[:,1]+=.0074*np.sin(t*5.61+s*1.3)
        a[-9:,0]+=.0031*s*np.linspace(0.,1.,9)
        r.orb(a[0],(.007,.003,.007),zcol,'675d4a',12,7)
        span(a,n,.0033,'363736',tape,11)
        r.tube(a[-6],a[-1],[.0036,.0038][int(s>0)],zcol,'928878',12)
    raw=np.frombuffer(r.verts,dtype='<f4').reshape(-1,9)
    sk=np.vstack(inf)
    d,i=cKDTree(np.vstack(locs)).query(raw[:,:3],k=3)
    a=1./np.maximum(.0001,d)**2
    k,w=sparse4(np.einsum('nt,ntd->nd',a/a.sum(1)[:,None],sk[i]))
    K.append(k);W.append(w)
    for k,tri in r.faces.items():m.faces[k].extend(int(x)+m.count for x in tri)
    m.verts.extend(r.verts);m.count+=r.count

