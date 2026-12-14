"""asset_5000035 / 回声电台. Read the user's Blender data without altering
the library. Transfer the 65 original deform bones to the game's motion rig;
preserve the authored faces, masks, stacked accessories and all clothing.
"""
from scancloth import *
from wrists import basex
import re
from scipy.spatial import cKDTree
directory=stage/'YCCast'/'35'
character=json.loads((directory/'model.json').read_bytes())
assert character['name']=='asset_5000035'
bones=character['bones']
def key(label):
    a=label.split(':')[-1]
    part={'Hips':'pelvis','Spine':'spine_01','Spine1':'spine_03','Spine2':'spine_05','Neck':'neck_01','Head':'head','HeadTop_End':'head'}
    if a in part:return part[a]
    side='_l' if a.startswith('Left') else '_r'
    a=a.removeprefix('Left').removeprefix('Right')
    if a.startswith('Hand') and len(a)>4:return a[4:-1].lower()+'_0'+str(min(int(a[-1]),3))+side
    return dict(Shoulder='clavicle',Arm='upperarm',ForeArm='lowerarm',Hand='hand',UpLeg='thigh',Leg='calf',Foot='foot',ToeBase='ball',Toe_End='ball')[a]+side
remap={i:key(b['name']) for i,b in enumerate(bones) if b['deform']}
assert len(remap)==65 and not set(remap.values()).difference(names)
def basis(q):return np.asarray(q)*[1.,-1.,1.]
original={}
for i,val in remap.items():original.setdefault(val,basis(bones[i]['p']))
def source_weights(k,w):
    out=np.zeros((len(k),len(names)),float)
    for b in range(4):
        lookup=np.array([idx[remap.get(i,'pelvis')]for i in range(len(bones))])
        out[np.arange(len(k)),lookup[k[:,b]]]+=w[:,b]
    assert out.sum(1).min()>.02
    return out/out.sum(1)[:,None]
def ease(a,b,v):return S((v-a)/(b-a))
def axial(p):
    x,y,z=p.T
    zz=np.interp(z,[0.,.515,.928,1.022,1.102,1.276,1.345,1.398,1.478,1.63],[0.,.48,.943,1.042,1.147,1.409,1.514,1.58,1.674,1.8526])
    yc=np.interp(z,[0.,.928,1.084,1.245,1.39,1.569],[.026,.042,.025,.038,.068,.068])
    return np.column_stack((x*1.174,y*1.174+yc,zz))
def partition(q,wm):
    z=q[:,2]
    for keys,axes in [
        (['pelvis','spine_01','spine_02','spine_03','spine_04','spine_05'],[.96,1.034,1.088,1.155,1.242,1.391]),
        (['neck_01','neck_02','head'],[1.514,1.557,1.587])]:
        ii=[idx[k]for k in keys]
        total=wm[:,ii].sum(1)
        wm[:,ii]=0.
        new=total.copy()
        if 'head' in keys and np.any(total):
            # No local reshaping of facial features during head pitch.
            wm[:,idx['head']]=total*ease(1.518,1.57,z)
            wm[:,idx['neck_01']]=total*(1.-ease(1.496,1.549,z))
            wm[:,idx['neck_02']]=total-wm[:,idx['head']]-wm[:,idx['neck_01']]
            continue
        for i,k in enumerate(ii[:-1]):
            delta=total*ease(axes[i],axes[i+1],z)
            wm[:,k]=new-delta
            new=delta
        wm[:,ii[-1]]=new
    return wm
def target(p,wm,mat,part):
    # Mixamo tips collapse into the distal phalanx or into the head.
    # The two hanging ribbons in the source were rigid to one shoulder, which
    # would pull the entire train with the left arm. Reweight from the yoke.
    x,y,z=p.T
    hair=part==3
    train=part==4 and mat in (1,2)
    if hair or train or (part==0 and mat in (0,1,2)):
        wm[:]=0.
        if hair:
            w=ease(1.157,1.417,z)
            wm[:,idx['head']]=w
            wm[:,idx['spine_05']]=1.-w
        elif train:
            wm[:,idx['spine_05']]=ease(.973,1.302,z)
            wm[:,idx['spine_03']]=1.-wm[:,idx['spine_05']]
        else:wm[:,idx['head']]=1.
        return axial(p),wm
    if part==2 and mat in (0,1):
        wm[:]=0.
        wm[:,idx['spine_05']]=1.-ease(1.337,1.412,z)
        wm[:,idx['neck_01']]=ease(1.337,1.412,z)
    q=np.zeros_like(p,dtype=float)
    for j,name in enumerate(names):
        pick=wm[:,j]>0.
        if not pick.any():continue
        part0=p[pick];u=wm[pick,j,None]
        a=name[:-2];side=name[-2:]
        if side not in ('_l','_r'):
            v=axial(part0)
        elif a in ('upperarm','lowerarm','thigh','calf'):
            b={'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot'}[a]+side
            A=original[name];B=original[b]
            M,c=linearmap(A,B,J[name],J[b])
            D=(B-A)/np.linalg.norm(B-A)
            shaped=part0+(.137 if 'arm' in name else .105)*(part0-A-np.outer((part0-A)@D,D))
            v=shaped@M.T+c
        elif a=='clavicle':
            v=axial(part0)
            k='upperarm'+side
            v+=(J[k]-axial(original[k][None])[0])*.49*ease(.034,.126,abs(part0[:,0]))[:,None]
        elif a in ('ball','foot'):
            k='foot'+side
            v=(part0-original[k])*[1.111,1.082,.996]+J[k]
            v[:,2]+=.035
        elif a=='hand':
            k='hand'+side
            R=basex(J,side)@basex(original,side).T
            v=(part0-original[k])@R.T*1.231+J[k]
        else:
            a1=name
            a2=name.replace('_02_','_03_').replace('_01_','_02_')
            if a2==a1:a1=name.replace('_03_','_02_')
            M,c=linearmap(original[a1],original[a2],J[a1],J[a2])
            v=part0@M.T+c
        q[pick]+=u*v
    return q,partition(q,wm)
def material(w,j,a,label):
    info=character['materials'][label]
    image=directory/character['images'][info['imgs'][0]]['file']
    shade={'rough':.559,'strength':1.212,'kind':'illustration','two':True,'glow':1.}
    if j==0 and a==0:shade.update(rough=.646,strength=1.091)
    if j==0 and a==2:shade.update(rough=.244,strength=1.345)
    if j==2:shade.update(rough=.36,metal=.143)
    if j==3:shade.update(rough=.611,strength=1.285)
    if j==4:shade.update(rough=.608,strength=1.324)
    return w.mat(spec('AIR_%d_%d'%(j,a),image,**shade))
def outfit(w,style=1):
    m=w.mesh('Rig%02d'%style,'Wardrobe',auto=False,nanite=False)
    K=[];W=[];ranges={}
    for j,s in enumerate(character['meshes']):
        d=np.load(directory/s['file'])
        p=basis(d['p'])
        uv=d['uv'].copy()
        uv[:,1]=1.-uv[:,1]
        wm=source_weights(d['k'],d['w'])
        faces,ms,vid=d['f'],d['m'],d['sv']
        for a,label in enumerate(s['materials']):
            use=faces[ms==a][:,[0,2,1]]
            if not len(use):continue
            tag=material(w,j,a,label)
            tri=vid[use]
            old,rev=np.unique(tri,return_inverse=True)
            q,allw=target(p[old],wm[old].copy(),a,j)
            tri=rev.reshape(-1,3)
            if j==1:q[:,2]+=.001-q[:,2].min()
            k=tri.ravel();tu=uv[use].reshape(-1,2)
            nn=basis(d['n'][use.ravel()])
            _,sel,ix=np.unique(np.c_[k,np.rint(tu*1e6),np.rint(nn*2048)].astype(np.int64),axis=0,return_inverse=True,return_index=True)
            ix=ix.reshape(-1,3)
            ids=k[sel]
            Q=q[ids]
            # Smooth authored cheeks and fringe; retain the hard edges on hardware.
            N=norm_body(Q,ix)
            if j==0 and a in (0,1,2):N=unitvec(nn[sel])
            tiny=np.linalg.norm(N,axis=1)<.001
            N[tiny]=unitvec(nn[sel][tiny])
            C=np.tile(np.array(col('ffffff'),'u1'),(len(Q),1))
            if j==0 and a in (0,1,2):C[:,3]=250 if a==2 else 196
            elif j==3:C[:,3]=60
            elif j==2:C[:,3]=123
            else:C[:,3]=7
            kk,ww=sparse4(allw[ids])
            extend(ranges,j,a,m.count,Q,p[old[ids]])
            m.addraw(tag,Q,N,tu[sel],C,ix)
            K.append(kk);W.append(ww)
    m.movement=[];m.openhero=True
    for key,buf in ranges.items():
        path=w.src/(m.name+'_'+key+'.pose')
        path.write_bytes(buf)
        if buf:m.movement.append(dict(key=key,file=rel(path),count=len(buf)//16,sha=hashlib.sha256(buf).hexdigest()))
    return m,K,W
def extend(ranges,j,a,start,q,p):
    x,y,z=p.T
    def pose(name,motion):
        active=np.flatnonzero(np.linalg.norm(motion,axis=1)>.000025)
        if not len(active):return
        d=np.empty((len(active),4),dtype='<f4')
        d[:,0].view('<u4')[:]=active+start
        d[:,1:]=motion[active]
        ranges.setdefault(name,bytearray()).extend(d.tobytes())
    if j==3 or (j==4 and a in (1,2)):
        f=ease(1.421,1.189,z) if j==3 else ease(1.247,.567,z)
        flutter=.62+.38*np.sin(.8+18.1*x+5.3*z)
        pose('Drift',np.c_[.036*f*flutter,-.071*f*flutter,.024*f])
        pose('Crosswind',np.c_[.048*f,.021*x*f,.0118*f*np.sin(16.*x)])
        pose('RideFold',np.c_[x*f*.11,f*np.maximum(0.,-y-.076)*.932,.059*f])
    if j==0 and a in (0,2):
        near=ease(.001,.016,y)
        eyes=np.exp(-np.square((abs(x)-.027)/.018))*near*ease(.025,.012,abs(z-1.438))
        lower=ease(1.441,1.434,z)
        pose('Blink',np.c_[eyes*0.,-.0019*eyes,eyes*(.009*lower-.016*(1.-lower))])
        if a==0:
            jaw=ease(1.417,1.397,z)*ease(1.359,1.382,z)*near
            pose('Jaw',np.c_[0.*x,-.00103*jaw,-.00382*jaw])
            smile=np.exp(-((abs(x)-.013)/.011)**2-((z-1.40)/.009)**2)*near
            pose('Smile',np.c_[.0014*smile*np.sign(x),-.0004*smile,.00198*smile])

