"""Reduce drift at the heel and last joint of a shoe while preserving toe-off.
Solves a small periodic least-squares system at authoring time, never on the game thread.
"""
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import diags,eye,csr_matrix
from scipy.sparse.linalg import spsolve
from functools import lru_cache
from kinetic import J,idx,align,apply,unit,norm,blend
@lru_cache(None)
def cloud():
    from scancloth import World,trainers
    w=World('Dresser')
    m=w.mesh('ShoeProfile')
    K=[];W=[]
    trainers(m,K,W)
    x=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)[:,:3].astype(float)
    return x,np.vstack(K),np.vstack(W)
@lru_cache(None)
def probes(s):
    from scipy.spatial import ConvexHull
    x,k,w=cloud()
    foot='foot'+s;toe='ball'+s
    f=np.where(k==idx[foot],w,0.).sum(1)
    t=np.where(k==idx[toe],w,0.).sum(1)
    mask=(f+t>.7)&(x[:,2]<.07)
    # The lowest point lies on the convex hull of this two-bone embedding.
    pts=np.where(mask)[0]
    v=pts[ConvexHull(np.c_[x[mask],f[mask]]).vertices]
    return x[v],f[v],t[v]
def min_sole(A,X,s):
    x,f,t=probes(s)
    heel='foot'+s;toe='ball'+s
    v1= (x-J[heel])@A[heel][:,2,:].T +X[heel][:,2]
    v2= (x-J[toe])@A[toe][:,2,:].T +X[toe][:,2]
    return (v1*f[:,None]+v2*t[:,None]).min(0)
def samples(A,X,s):
    d=1 if s=='_l' else -1
    a='foot'+s;b='ball'+s
    heel=X[a]+apply(A[a],np.array([.007*d,-.049,-.08]))
    ping=X[b]+apply(A[b],np.array([.006*d,.018,-.007]))
    return heel,ping
def pin(A,X,s,L,contact):
    H,T=samples(A,X,s)
    n=len(T)-1
    ratio=np.clip(.5+9.*(H[:,2]-T[:,2]),0.,1.)
    b=.5*(ratio[:-1]+ratio[1:])
    d=(np.diff(H[:,:2],axis=0)*(1.-b[:,None])+np.diff(T[:,:2],axis=0)*b[:,None])+np.array([0.,L/n])
    speed=norm(d)
    contact=contact[:-1]*contact[1:]
    contact*=1.-np.clip((speed-.023)/.032,0.,1.)
    diff=diags([np.ones(n-1),-np.ones(n),np.ones(1)],[1,0,-n+1],shape=(n,n),format='csr')
    W=diags(1341.*contact**2)
    sec=diff@diff
    M=diff.T@W@diff+eye(n)*.77+(sec.T@sec)*41.1
    offset=spsolve(M.tocsc(),-(diff.T@(W@d)))
    offset=np.clip(offset,-.049,.049)
    return np.vstack([offset,offset[:1]])
def lock(A,X,d,kind,fk):
    move=kind in ('walk','run','climb','descend')
    feet=['_l','_r']
    n=len(X['root'])
    # Calibrate the foot angle from the quietest part of each take.
    # This prevents the sloping mocap reference foot from lifting a flat shoe.
    for s in feet:
        key='foot'+s;ball='ball'+s
        quiet=X[key][:,2]<np.percentile(X[key][:,2],39.)+.003
        pitch=np.median(np.arcsin(A[key][quiet,2,1]))
        roll=np.median(np.arcsin(A[key][quiet,2,0]))
        if not move:
            ang=Rotation.from_matrix(A[key]).as_euler('xyz')
            t=gaussian_filter1d(ang[:,2],5,mode='wrap')
            t=np.clip(t,-.32,.32)
            t=t*.15+np.mean(t)*.85
            A[key]=Rotation.from_euler('z',t[:,None]).as_matrix()
            A[ball]=A[key]
        else:
            pitch=np.clip(pitch,-.141,.297);roll=np.clip(roll,-.088,.088)
            C=Rotation.from_euler('xyz',[-pitch,roll,0.]).as_matrix()
            A[key]=A[key]@C
            # Keep the toes nearly horizontal during toe off, with the hindfoot free to roll.
            yaw=Rotation.from_matrix(A[key]).as_euler('xyz')[:,2]
            flat=Rotation.from_euler('z',yaw[:,None]).as_matrix()
            turn=1-np.clip((X[ball][:,2]-.012)/.089,0,1)
            A[ball]=blend(A[key],flat,.18+.819*turn)
    base=X['pelvis'].copy()
    X=fk(A,base)
    g={s:min_sole(A,X,s) for s in feet}
    low=np.minimum(g['_l'],g['_r'])
    flight=np.zeros(n)
    if kind=='run':flight=np.maximum(0.,low-.003)
    target={};delta=[];support={}
    for s in feet:
        height=(g[s]-low+flight) if move else np.zeros(n)
        # Blend two-foot support near contact. Never hover an idle heel above the street.
        height*=np.clip((height-.009)/.021,0.,1.)
        support[s]=1.-np.clip((height-.007)/.025,0.,1.)
        target[s]=X['foot'+s].copy()
        target[s][:,2]+=height-g[s]+.0016
        if move:
            target[s][:,:2]+=pin(A,X,s,d,support[s])
        else:
            target[s][:,:2]=np.median(target[s][:,:2],axis=0)
    # Constrain pelvis height by reachability. A bent support knee avoids a singular chain.
    corrected=base[:,2]+flight-low+.0016
    for s in feet:
        a='thigh'+s;b='calf'+s;c='foot'+s
        reach=norm(J[b]-J[a])+norm(J[c]-J[b])-.0011
        q=target[s]-X[a]
        limit=np.sqrt(np.maximum(.002,reach**2-(q[:,:2]**2).sum(-1)))
        corrected=np.minimum(corrected,base[:,2]+q[:,2]+limit)
    base[:,2]=np.minimum(corrected+.0016,gaussian_filter1d(corrected,1.444,mode='wrap'))
    base[-1]=base[0]
    X=fk(A,base)
    for s in feet:
        a='thigh'+s;b='calf'+s;c='foot'+s
        length1=norm(J[b]-J[a]);length2=norm(J[c]-J[b])
        q=target[s]-X[a]
        D=unit(q)
        span=np.clip(norm(q),abs(length1-length2)+.005,length1+length2-.0001)
        x=(span**2+length1**2-length2**2)/(2.*span)
        h=np.sqrt(np.maximum(0.,length1**2-x**2))
        # Keep the pole in front when the recorded knee passes near extension.
        p=X[b]-X[a];p-=D*(p*D).sum(1)[:,None]
        guide=apply(A['pelvis'],np.array([.14 if s=='_l' else -.14,1.,0.]))
        guide-=D*(guide*D).sum(1)[:,None]
        p=unit(p+unit(guide)*(.021+.054*np.clip(1-norm(p)/.041,0,1))[:,None])
        knee=X[a]+x[:,None]*D+h[:,None]*p
        A[a]=align(X[b]-X[a],knee-X[a])@A[a]
        A[b]=align(X[c]-X[b],target[s]-knee)@A[b]
        for tag,new in [('thigh',A[a]),('calf',A[b])]:
            for j in ('_twist_01','_twist_02'):A[tag+j+s]=new
    X=fk(A,base)
    return A,X

