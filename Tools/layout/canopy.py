"""Build canopy assets from the original Poly Haven glTF meshes.
The leaf samples are drawn as connected patches, never isolated triangles. Keep true scale at root."""
from scans import *
from levels import reduce_indices
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import gc
def source(key):
    name=props[key]
    return Source(assets/'PolyProps'/name/(name+'_2k.gltf'))
def leaf_groups(p,n,u,t,key):
    rng=np.random.default_rng(661453)
    edges=np.concatenate([t[:,[0,1]],t[:,[1,2]]])
    g=coo_matrix((np.ones(len(edges),dtype='u1'),edges.T),shape=(len(p),len(p)))
    N,groups=connected_components(g,directed=False)
    del g,edges
    q=np.bincount(groups)
    centers=np.stack([np.bincount(groups,weights=a)/q for a in p.T],axis=1)
    if key=='tree':
        density=np.where(q>62,.16,.326)
        zoom=np.where(q>62,1.13,1.288)
    else:
        density=.295;zoom=np.full(N,1.27)
    keep=rng.random(N)<density
    f=t[keep[groups[t[:,0]]]]
    ids,rev=np.unique(f.ravel(),return_inverse=True)
    grouping=groups[ids];v=centers[grouping];p1=v+(p[ids]-v)*zoom[grouping,None]
    c=(rng.uniform(.782,1.051,(N,1))*rng.uniform(.95,1.04,(N,3)))[grouping]
    return p1,n[ids],u[ids],rev.reshape(-1,3),c
def prepare(key):
    cp=stage/'Canopy'/(key+'_03.npz')
    cp.parent.mkdir(parents=True,exist_ok=True)
    if cp.exists():return cp
    src=source(key)
    result={}
    for i,p,n,u,t in src.pieces():
        name=src.g['materials'][i]['name']
        leaves=i==1
        if leaves:p,n,u,t,c=leaf_groups(p,n,u,t,key)
        else:c=np.ones((len(p),3),dtype='f4')
        v=np.ascontiguousarray(np.c_[p,n,u],dtype='f4')
        budget=111773 if leaves else 49331 if 'branches' in name else 23444
        f,e=reduce_indices(v,t,budget,perm=not leaves and 'branches' in name,err=.037)
        if len(f)>budget*1.63:
            f,e=reduce_indices(v,f,budget,perm=True,err=.024)
            if len(f)<budget*.42:f=t
        ids,rev=np.unique(f.ravel(),return_inverse=True)
        V=v[ids];C=np.clip(c[ids]*[235,255,241],0,255).astype('u1')
        result['v'+str(i)]=V
        result['c'+str(i)]=C
        result['f'+str(i)]=rev.reshape(-1,3).astype('<u4')
        print(key,i,len(v),len(t),'=>',len(V),len(f),round(e,5),flush=True)
        gc.collect()
    np.savez(cp,**result)
    return cp
def tree(w,key):
    data=np.load(prepare(key));src=source(key)
    m=w.mesh('Tree_'+key,'Foliage',auto=False,cull=472.,nanite=True)
    for i in range(3):
        V=data['v'+str(i)];t=data['f'+str(i)]
        color=np.c_[data['c'+str(i)],np.full(len(V),255,dtype='u1')]
        mat,shade=src.shading(w,m.name,i,'leaves' if i==1 else 'prop')
        if i==1:
            w.mats[mat].update(strength=1.618,rough=.671,metal=.0)
        m.addraw(mat,V[:,:3],V[:,3:6],V[:,6:8],color,t)
    w.freeze(m)
if __name__=='__main__':
    for k in ['tree','plane','fiddle']:
        prepare(k)


def hilltree(w,key,kind):
    """Intermediate-distance trees. Each leaf keeps its original UV island,
    curvature and tangent orientation. The branch and trunk masks stay separate.
    Thin individual leaves, not triangles, then redistribute the canopy coverage."""
    src=np.load(prepare(key))
    name='Tree_Bank_'+key
    if name in w.meshes:return name
    m=w.mesh(name,'Foliage',auto=False,cull=1160.,nanite=True,shadow=True,gi=False)
    rng=np.random.default_rng(5893+kind)
    for i in range(3):
        V=src['v'+str(i)].copy();p=V[:,:3];f=src['f'+str(i)]
        tint=src['c'+str(i)].astype('f4')
        if i==1:
            edges=np.concatenate([f[:,[0,1]],f[:,[1,2]]])
            graph=coo_matrix((np.ones(len(edges),dtype='u1'),edges.T),shape=(len(p),len(p)))
            N,g=connected_components(graph,directed=False)
            q=np.bincount(g)
            centers=np.stack([np.bincount(g,weights=a)/q for a in p.T],axis=1)
            active=rng.random(N)<np.where(q>29,.086,.123)
            f=f[active[g[f[:,0]]]]
            ids,rev=np.unique(f.ravel(),return_inverse=True)
            grouping=g[ids]
            v=centers[grouping];cs=centers- np.mean(centers,axis=0)
            t=np.maximum(0.,np.minimum(1.,cs[:,2]/(np.ptp(cs[:,2])+.03)+.516))
            rfac=np.linalg.norm(cs,axis=1)
            rfac/=np.percentile(rfac,97)
            gain=.632+.239*t+.17*np.minimum(1.0,rfac)
            hue=np.array([[.984,1.,.916],[1.032,.952,.779],[.849,.967,.979]])[kind]
            tint[ids]*=gain[grouping,None]*hue
            size=rng.uniform(1.867,2.688,(N,1))
            size[q>29]*=.794
            p[ids]=v+(p[ids]-v)*size[grouping]
            # Broad indirect normal lobe, restoring local sky occlusion
            # without flattening the serrated crown silhouette.
            normals=V[ids,3:6]
            outward=cs[grouping]+[0.,0.,.271]
            outward/=np.maximum(.01,np.linalg.norm(outward,axis=1,keepdims=True))
            normals=normals*.695+outward*.583
            V[ids,3:6]=normals/np.maximum(.002,np.linalg.norm(normals,axis=1,keepdims=True))
        else:
            f,_=reduce_indices(np.ascontiguousarray(V),f,1960 if len(f)>29000 else 916,perm=True,err=.103)
            ids,rev=np.unique(f.ravel(),return_inverse=True)
        v=V[ids]
        colors=np.c_[np.clip(tint[ids],0.,255.).astype('u1'),np.full(len(ids),255,dtype='u1')]
        mat='Tree_'+key+'_M'+str(i)
        if mat not in w.mats:tree(w,key)
        m.addraw(mat,v[:,:3],v[:,3:6],v[:,6:8],colors,rev.reshape(-1,3))
    w.freeze(m)
    return name

def reinforce_hills(w):
    """Avoid the far proxies anywhere they could subtend more than a few
    pixels from an accessible camera. Keep an appropriate horizon budget."""
    total=0;near=0
    for i,k in enumerate(['tree','fiddle','plane']):
        proxy=w.groups['FarCrown_'+k]
        name=hilltree(w,k,i)
        far=[]
        for p in proxy['instances']:
            x,y,z,_,_,_,sx,sy,sz=p[:9]
            if y<-301. or x< -551. or x>672. or y>547.:
                far.append(p);continue
            dist=hypot(x-min(268.,max(-165.,x)),y-min(89.,max(0.,y)))
            # Preserve full leaf density in the first band seen at eye level.
            if dist<64.57 and z>5. and x>-221.:
                w.groups['Tree_'+k]['instances'].append(p);near+=1
            else:w.groups[name]['instances'].append(p)
            total+=1
        proxy['instances']=far
    print('Graded scan canopies',total,'including',near,'foreground',flush=True)

