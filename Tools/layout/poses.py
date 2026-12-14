"""Look development using the same positions, bones and skin as the game."""
from castfit import replace_face
from rig import tailor,J,local,World,idx,T,names,parents
from kinetic import retarget,apply
import numpy as np
import sys
def matrices(clip,i):
    from natural import optical,tales
    d,A,X,dist=optical(clip) if clip in tales else retarget(clip)
    m=[]
    for u in names:
        M=np.eye(4)
        M[:3,:3]=A[u][i];M[:3,3]=X[u][i]-A[u][i]@J[u]
        m.append(M)
    return np.array(m)
def evaluate(w,style,keys):
    m,K,W=tailor(w,style)
    replace_face(w,m,K,W,style)
    v=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9).copy()
    K,W=np.vstack(K),np.vstack(W)
    for j,(clip,i) in enumerate(keys):
        M=matrices(clip,i)
        X=np.zeros((len(v),3,4))
        for b in range(4):X+=M[K[:,b],:3,:]*W[:,b,None,None]
        P=apply(X[:,:,:3],v[:,:3])+X[:,:,3]
        N=apply(X[:,:,:3],v[:,3:6])
        N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),.00001)
        obj=w.mesh('Still_%02d_%d'%(style,j),'Tailor',auto=False)
        u=v.copy();u[:,:3]=local(P);u[:,3:6]=local(N)
        obj.verts=bytearray(u.tobytes());obj.count=len(u);obj.faces=m.faces
        dx=-4.*j
        w.place(obj,(dx,0.,.0));w.freeze(obj)
        print(style,j,clip,i,'floor',np.round(P[:,2].min(),4),'top',np.round(P[:,2].max(),4),flush=True)
        for cam,pt,aim,fov in [
            ('F',[2.21,-.225,1.174],[.023,0,.952],42.),
            ('C',[1.344,-.143,1.424],[.017,0,1.323],42.),
            ('S',[.112,2.11,1.16],[.074,0,.946],43.),
            ('A',[1.26,-1.06,1.253],[.016,-.018,1.184],41.),
            ('D',[.24,-1.303,1.247],[.045,-.021,1.253],39.),
            ('R',[-1.667,.48,1.373],[.006,0,1.124],38.),
            ('W',[.911,-.28,.182],[0.,0.,.155],55.),
            ('N',[.773,-.245,1.617],[.045,0,1.427],39.),
            ('L',[.944,.112,1.057],[.07,0,.915],53.)]:
            w.cams.append(dict(id=cam+str(j),loc=[pt[0]+dx,*pt[1:]],aim=[aim[0]+dx,*aim[1:]],hfov=fov))
def main():
    w=World('Fitting')
    keys=[('Idle_relaxed',4),('Walk_forwards',4),('Idle_talking',29),('Action_interact',17),('Action_dance',9),('Idle_arms_folded_waiting',22),('Idle_sitting',12),('Run_jog_forwards',5),('Walk_formal',12),('Action_pick_up_from_a_table',12)]
    chosen=[]
    for item in sys.argv[2:]:
        if ':' in item:
            a,b=item.split(':')
            chosen.append((a,int(b)))
        else:chosen.append(keys[int(item)])
    evaluate(w,int(sys.argv[1]),chosen or keys[:3])
    w.save()
if __name__=='__main__':main()

