"""Fit the two unseen sides of sleeves cut from a scanned standing pose.
Each cloth side follows its own bone chain from waist to armpit and joins
the other across the shared axillary fold, never down at the wrist."""
import numpy as np
from scipy.spatial import Delaunay,cKDTree
from scipy.ndimage import gaussian_filter1d
from math import pi
def norm(a): return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-10)
def cubic(x):
    a=np.clip(x,0.,1.)
    return a*a*(3.-2.*a)

def seams(p,n,uv,arm,loops,refine=False):
    adjusted=p.copy()
    db=[]
    for side,raw in loops:
        # Recover true subdivided border points and compatible UV islands.
        if refine: raw=np.stack([raw,.5*(raw+np.roll(raw,-1,axis=0))],axis=1).reshape(-1,3)
        rim=[];indices={}
        for key in [0,side]:
            ids=np.flatnonzero(arm==key)
            tree=cKDTree(p[ids])
            dist,match=tree.query(raw)
            assert np.max(dist)<.0021
            indices[key]=ids[match]
            rim.append(p[ids[match]])
        border=np.mean(rim,axis=0)
        guide=gaussian_filter1d(border,1.58 if refine else .921,axis=0,mode='wrap')
        # Fair the open edge, but keep the original elbow volume.
        offset=guide-border
        scale=np.minimum(.823,.0097/np.maximum(1.e-7,np.linalg.norm(offset,axis=1)))
        guide=border+scale[:,None]*offset
        dd,nearest=cKDTree(border).query(p)
        adjust=dd<.0006
        adjusted[adjust]=guide[nearest[adjust]]
        # Both chains are already identically bound above this line. Closing
        # across the outer shoulder would double over the garment.
        high=guide[:,2]>=1.282
        k=np.argmax(guide[:,2])
        assert high[k]
        order=np.roll(np.arange(len(guide)),-k)
        a,b=np.where(~high[order])[0][[0,-1]]
        if b==len(order)-1:order=np.r_[order,order[0]]
        keep=order[max(a-1,0):b+2]
        arc=guide[keep]
        if len(arc)<4:continue
        gap=np.linalg.norm(arc[0]-arc[-1])
        # Sewn ridge at the armpit of the jacket.
        close=np.linspace(arc[-1],arc[0],max(3,int(gap/.012)+2))[1:-1]
        close[:,2]=np.maximum(close[:,2],1.283)
        d=np.sin(np.linspace(0,pi,len(close)+2)[1:-1])
        close[:,1]-=side*.014*d
        close[:,2]+=.004*d
        pts=np.vstack([arc,close])
        e=np.linalg.norm(pts-np.roll(pts,1,axis=0),axis=1)
        angle=2*pi*(np.cumsum(e)-e[0])/e.sum()
        outer=np.c_[np.cos(angle),np.sin(angle)]
        # Circular domain gives a positive-weight smooth interpolation even
        # when the standing reference silhouette is locally nonconvex.
        res=np.clip(int(e.sum()/.079),6,18)
        grid=np.linspace(-.965,.965,2*res+1)
        X,Y=np.meshgrid(grid,grid)
        X[1::2]+=.5*(grid[1]-grid[0])
        inside=X*X+Y*Y<(.986-.66/res)**2
        uv0=np.c_[X[inside],Y[inside]]
        r=uv0[:,None,:]-outer[None,:,:]
        dot=np.sum(r*np.roll(r,-1,axis=1),axis=2)
        num=r[:,:,0]*np.roll(r[:,:,1],-1,axis=1)-r[:,:,1]*np.roll(r[:,:,0],-1,axis=1)
        dist=np.linalg.norm(r,axis=2)
        ang=num/np.maximum(1.e-9,dist*np.roll(dist,-1,axis=1)+dot)
        ww=(ang+np.roll(ang,1,axis=1))/dist
        ww/=ww.sum(axis=1,keepdims=True)
        q=np.vstack([outer,uv0])
        faces=Delaunay(q).simplices.copy()
        # Orientation of the border follows the arm shell.
        base=np.vstack([pts,ww@pts])
        radius=np.linalg.norm(q,axis=1)
        db.append((side,indices,keep,close,faces,base,radius,ww))
    return adjusted,db

def patches(db,n,uv,cloth,rgba):
    for side,indices,keep,close,faces,base,radius,ww in db:
        for key in [0,side]:
            axis=side if key==0 else -side
            ids=indices[key][keep]
            count=len(ids)
            cf=uv[ids]
            rgb=cloth[(cf[:,1]*cloth.shape[0]).astype(int)%cloth.shape[0],(cf[:,0]*cloth.shape[1]).astype(int)%cloth.shape[1],:3].astype(float)
            rgb*=rgba[ids,:3].astype(float)/255.
            rgb=gaussian_filter1d(rgb,1.17,axis=0,mode='nearest')
            # Fall back to the neighbouring wool rather than printing a
            # black drop shadow from the texture baked at the old armpit.
            med=np.percentile(rgb,68,axis=0)
            rgb=np.clip(rgb,med*.702,np.minimum(255.,med*1.217+18.))
            cl=np.linspace(rgb[-1],rgb[0],len(close)+2)[1:-1]
            colors=np.vstack([rgb,cl])
            colors=np.vstack([colors,ww@colors])
            u=cubic((1-radius)/.72)
            colors=(1.-.312*u[:,None])*colors+.312*u[:,None]*med
            rgba1=np.clip(np.c_[colors,255*np.ones(len(colors))],0,255).astype('u1')
            p=base.copy()
            # Arced inset and a faint fold line at the sleeve join.
            amp=.013 if key==0 else .009
            p[:,1]-=axis*amp*u
            p[:,1]+=axis*(.0019*np.sin(70.*p[:,2]+34.*p[:,0])+.0011*np.sin(135.*p[:,2]-45.*p[:,0]))*u
            f=faces.copy()
            a,b,c=p[f].transpose(1,0,2)
            geo=np.cross(b-a,c-a)
            flip=geo[:,1]*axis<0.
            f[flip]=f[flip][:,[0,2,1]];geo[flip]*=-1
            nor=np.zeros_like(p)
            for j in range(3):np.add.at(nor,f[:,j],geo)
            new=norm(nor)
            new=norm(.683*new+np.array([0.,.317*axis,0.]))
            new[:count]=norm(.844*n[ids]+.156*new[:count])
            yield p,new,p[:,[0,2]]*2.3,f,np.full(len(p),key),rgba1

