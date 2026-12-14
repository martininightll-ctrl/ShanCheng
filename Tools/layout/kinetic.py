"""Retarget licensed movements in skeletal rest space. Uses only the clips and joint data."""
from rig import J,T,idx,names,parents,local,axis,root
from scipy.spatial.transform import Rotation,Slerp
from scipy.ndimage import gaussian_filter1d
from functools import lru_cache
from pathlib import Path
import struct,json
import numpy as np
def src(k):
 fp=next((root/'Assets/Performers/KinemIQ/CC0_GLB').rglob(k+'.glb'))
 buf=fp.read_bytes()
 n=struct.unpack_from('<I',buf,12)[0]
 return json.loads(buf[20:20+n]),memoryview(buf)[28+n:]

def bufdata(d,B,i):
 obj=d['accessors'][i]; v=d['bufferViews'][obj['bufferView']]
 n=obj['count'];width=dict(SCALAR=1,VEC2=2,VEC3=3,VEC4=4,MAT4=16)[obj['type']]
 assert obj['componentType']==5126
 return np.frombuffer(B,offset=v.get('byteOffset',0)+obj.get('byteOffset',0),count=n*width,dtype='<f4').reshape(n,width)

basis=np.eye(3)[[0,2,1]]
def tr(x):return x.swapaxes(-1,-2)
def apply(R,x):return np.einsum('...ij,...j->...i',R,x)
def unit(x):return x/np.maximum(1e-11,np.linalg.norm(x,axis=-1,keepdims=True))
def norm(x):return np.linalg.norm(x,axis=-1)
def align(a,b):
    a=unit(a);b=unit(b)
    ax=np.cross(a,b)
    angle=np.arctan2(norm(ax),np.sum(a*b,axis=-1))
    return Rotation.from_rotvec(unit(ax)*angle[...,None]).as_matrix()
def frame(x,y):
    X=unit(x);Z=unit(np.cross(X,y))
    return np.stack([X,np.cross(Z,X),Z],-1)
def blend(a,b,t):
    v=Rotation.from_matrix(tr(a)@b).as_rotvec()
    return a@Rotation.from_rotvec(np.asarray(t)[...,None]*v).as_matrix()
def reference():
    doc,buf=src('KinemIQ_Mannequin')
    sk=doc['skins'][0]
    inv=bufdata(doc,buf,sk['inverseBindMatrices']).reshape(-1,4,4)
    r={};q={}
    for j,u in zip(sk['joints'],inv):
        bone=doc['nodes'][j]['name'].lower()
        mat=np.linalg.inv(u.T).astype(float)
        r[bone]=basis@mat[:3,:3]@basis.T
        q[bone]=basis@mat[:3,3]
    return q,r
hin,bind_kin=reference()
def decode(k):
    doc,buf=src(k)
    a=doc['animations'][0]
    last=max(doc['accessors'][s['input']]['max'][0] for s in a['samplers'])
    timestamps=np.linspace(0,last,int(np.round(last*30))+1)
    n=len(timestamps);nodes=doc['nodes']
    Q0=[np.broadcast_to(x.get("rotation",[0.,0.,0.,1.]),(n,4)).copy() for x in nodes]
    T0=[np.broadcast_to(x.get("translation",[0.,0.,0.]),(n,3)).copy() for x in nodes]
    for ch in a['channels']:
        target=ch['target']
        sampler=a['samplers'][ch['sampler']]
        key=bufdata(doc,buf,sampler['input']).flatten()
        X=bufdata(doc,buf,sampler['output']).astype(float)
        j=target['node']
        if target['path']=='rotation':
            if len(key)==1:Q0[j][:]=X[0]
            else:Q0[j]=Slerp(key,Rotation.from_quat(X))(timestamps.clip(key[0],key[-1])).as_quat()
        if target['path']=='translation':
            T0[j]=np.stack([np.interp(timestamps,key,x) for x in X.T],1)
    P={};B={}
    def visit(i,r,p):
        name=nodes[i]['name'].lower()
        A=r@Rotation.from_quat(Q0[i]).as_matrix()
        X=p+apply(r,T0[i])
        B[name]=basis@A@basis.T
        P[name]=X@basis.T
        for child in nodes[i].get('children',[]):visit(child,A,X)
    for j in doc['scenes'][0]['nodes']:visit(j,np.eye(3),np.zeros(3))
    return timestamps,P,B
CAL={}
def calibrate():
    # KinemIQ's upper arm is horizontal. Manny starts with a flexed
    # elbow and an oblique wrist. Calibrate the actual palms too.
    for s in ('_l','_r'):
        for a,b in [('upperarm','lowerarm'),('lowerarm','hand'),('thigh','calf'),('calf','foot'),('foot','ball')]:
            u,v=a+s,b+s
            CAL[u]=align(J[v]-J[u],hin[v]-hin[u])
        a='hand'+s
        def palm(X):return frame(X['middle_01'+s]-X[a],X['index_01'+s]-X['pinky_01'+s])
        CAL[a]=palm(hin)@palm(J).T
        CAL['ball'+s]=CAL['foot'+s]
        for finger in ('thumb','index','ring','middle','pinky'):
            for i in range(1,4):
                name=finger+'_0'+str(i)+s
                next0=finger+'_0'+str(min(i+1,3))+s
                if i==3:
                    CAL[name]=CAL[finger+'_02'+s]
                    continue
                CAL[name]=align(CAL[a]@(J[next0]-J[name]),hin[next0]-hin[name])@CAL[a]
calibrate()
def solve(t,p,K,clip):
    """Rotation deltas are evaluated globally, then re-localised for UE."""
    n=len(t)
    R={k:K[k]@bind_kin[k].T for k in bind_kin}
    I=np.tile(np.eye(3),(n,1,1))
    A={'root':I,'pelvis':R['pelvis']}
    for j,(a,b,u) in enumerate([('pelvis','spine_01',.71),('spine_01','spine_02',.24),('spine_01','spine_02',.83),
                               ('spine_02','spine_03',.48),('spine_02','spine_03',1.)]):
        A['spine_0'+str(j+1)]=blend(R[a],R[b],u)
    A['neck_01']=R['neck_01'];A['neck_02']=blend(R['neck_01'],R['head'],.512);A['head']=R['head']
    for s in ('_l','_r'):
        A['clavicle'+s]=blend(A['spine_05'],R['clavicle'+s],.876)
        for seg in ('upperarm','lowerarm','hand','thigh','calf','foot','ball'):
            u=seg+s;A[u]=R[u]@CAL[u]
        hand=A['hand'+s]
        for finger in ('thumb','index','ring','middle','pinky'):
            for i in range(1,4):
                f=finger+'_0'+str(i)+s
                carry=hand if i==1 else A[finger+'_0'+str(i-1)+s]
                A[f]=blend(carry,R[f]@CAL[f],.627 if i<3 else .402)
    base=p['pelvis']-hin['pelvis']+J['pelvis']
    if clip.startswith(('Walk','Run')):
        start=base[0,1];dist=base[-1,1]-start
        base[:,1]-=np.linspace(start,start+dist,n)
    else:dist=0.
    base[:,1]-=.038
    def offsets():
        X={'root':np.zeros((n,3)),'pelvis':base}
        for j,u in enumerate(names[2:],2):
            k=names[parents[u]]
            if u not in A:A[u]=A[k]
            X[u]=X[k]+apply(A[k],J[u]-J[k])
        return X
    X=offsets()
    def sole(X,pose):
        return np.minimum.reduce([X[j+s][:,2]-pose[j+s][2] for s in ('_l','_r') for j in ('foot','ball')])
    ground=sole(X,J)
    airborne=sole(p,hin)
    correction=-ground
    if clip.startswith(('Action_dance','Run','Jump')):
        correction+=np.maximum(airborne-.007,0.)
    base[:,2]+=gaussian_filter1d(correction,.51,mode='nearest')
    X=offsets()
    return A,X,dist
def as_tracks(A,X):
    n=len(A['pelvis'])
    Q=np.zeros((n,len(names),4))
    poses={}
    for j,u in enumerate(names):
        q=A[u]@np.asarray(T[j])[:3,:3]
        poses[u]=q
        if parents[u]!=-1:q=tr(poses[names[parents[u]]])@q
        qs=Rotation.from_matrix(q).as_quat()
        flip=np.cumprod(np.sign((qs[1:]*qs[:-1]).sum(-1)))
        qs[1:]*=np.where(flip[:,None]<0.,-1.,1.)
        Q[:,j]=qs
    assert np.isfinite(Q).all()
    assert np.abs(norm(Q)-1).max()<.00003
    return np.concatenate([X['pelvis']*100,Q.reshape(n,-1)],1).astype('<f4')
@lru_cache(maxsize=32)
def retarget(clip):
    t,p,K=decode(clip)
    a,x,dist=solve(t,p,K,clip)
    return as_tracks(a,x),a,x,dist

