"""Restore the missing fabric between merged wide trouser cuffs."""
import numpy as np
def unpin(p,n,uv,t):
    t=t.astype('i4')
    x,y,z=p[t].mean(1).T
    region=(z<.354)&(y>0)
    allkey=np.rint(p*1e6).astype('i4')
    U,remap=np.unique(allkey,axis=0,return_inverse=True)
    a=remap[t]
    E=np.stack([a[:,[0,1]],a[:,[1,2]],a[:,[2,0]]],axis=1).reshape(-1,2)
    tags=np.repeat(region,3)
    keys,rev,cnt=np.unique(np.sort(E,axis=1),axis=0,return_inverse=True,return_counts=True)
    ind=rev.argsort()[np.repeat(cnt==2,cnt)].reshape(-1,2)
    join=ind[(tags[ind[:,0]]!=tags[ind[:,1]])&(U[E[ind[:,0],0],2]<300000)]
    edges=E[join[tags[join]]]
    # First column of the map identifies which leg a duplicated seam vertex belongs to.
    ids,rev=np.unique(t.ravel()+np.repeat(region,3)*len(p),return_inverse=True)
    sig=((ids//len(p))*2-1)
    q=p[ids%len(p)].copy()
    orig=q[:,1]
    def side(y,s):
        return s*np.where(y*s<.058,.016+.722*np.maximum(-.013,s*y),s*y)
    sel=q[:,2]<.312
    yalt=side(orig,sig)
    q[:,1]=orig+np.clip((.315-q[:,2])/.069,0.,1.)*(yalt-orig)
    # No gap at the cut's top ring
    q[:,1]=np.where(sel,q[:,1],orig)
    patches=[]
    while len(edges):
        chain=list(edges[0]);edges=edges[1:]
        while len(edges) and chain[-1]!=chain[0]:
            r=np.nonzero(edges[:,0]==chain[-1])[0]
            if not len(r):break
            chain.append(edges[r[0],1]);edges=np.delete(edges,r[0],0)
        if len(chain)<4:continue
        for s in (-1,1):
            rim=U[chain[:-1]].astype('f8')*1.e-6
            rim[:,1]=side(rim[:,1],s)
            pts=[];tri=[];N=len(rim);mid=rim.mean(0)
            for r in range(6):
                a=r/6
                pp=rim*(1-a)+mid*a
                pp[:,1]-=s*.008*np.sin(a*np.pi*.5)
                pts.extend(pp)
                for j in range(N):
                    h=j+r*N;k=(j+1)%N+r*N
                    if r+1<6:tri.extend([(h,k,k+N),(h,k+N,h+N)])
                    else:tri.append((h,k,6*N))
            mid[1]-=s*.008;pts.append(mid)
            pts=np.array(pts);tri=np.array(tri)
            nor=np.tile(np.array([[0.,-s,0.]]),(len(pts),1))
            bad=np.cross(pts[tri[:,1]]-pts[tri[:,0]],pts[tri[:,2]]-pts[tri[:,0]])[:,1]*s>0
            tri[bad]=tri[bad][:,[0,2,1]]
            patches.append((pts,nor,pts[:,[0,2]]*6.,tri))
    return q,n[ids%len(p)],uv[ids%len(p)],rev.reshape(-1,3),patches

