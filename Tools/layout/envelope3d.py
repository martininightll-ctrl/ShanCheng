"""Model-space safety sweep on actual triangles, including decoration without UE collision.
The swept box has local axes along the path, across it and vertical. An exact
axis-separation pass follows broad-phase removal per instance and per triangle."""
from audit_view import *
from routes import INBOUND,OUTBOUND,EASTWAY,N_HIGH,S_HIGH
import sys
from scipy.spatial import cKDTree
def sat(t,s):
    # t [n,3,3] vertices, centered relative to boxes half size [n,3].
    use=np.all(t.min(axis=1)<s,axis=1)&np.all(t.max(axis=1)>-s,axis=1)
    if not use.any():return use
    j=np.where(use)[0];t=t[j];s=s[j]
    e=np.roll(t,1,axis=1)-t
    axes=np.concatenate([np.cross(e[:,0],e[:,1])[:,None,:],np.cross(e[:,:,None,:],np.eye(3)[None,None,:,:]).reshape(len(t),9,3)],axis=1)
    d=np.einsum('nkd,nid->nki',axes,t)
    r=np.einsum('nkd,nd->nk',np.abs(axes),s)+1e-7
    use[j]=((d.min(axis=2)<r)&(d.max(axis=2)>-r)).all(axis=1)
    return use
def check(data,name,target,half=1.29,above=.27,top=3.27):
    A=target[:-1];B=target[1:];P=(A+B)*.5
    P[:,2]+=(top+above)/2
    U=B-A;U[:,2]=0;L=np.linalg.norm(U,axis=1);U/=L[:,None]
    Z=U*0;Z[:,2]=1;V=np.cross(Z,U)
    rot=np.stack([U,V,Z],axis=1)
    dims=np.stack([L*.5+.045,np.zeros_like(L)+half,(top-above+np.abs(B[:,2]-A[:,2]))*.5],axis=-1)
    AABB=np.einsum('ni,nij->nj',dims,np.abs(rot))
    qmin,qmax=(P-AABB),(P+AABB)
    tmin,tmax=qmin.min(axis=0),qmax.max(axis=0)
    broad=cKDTree(P)
    hits=[]
    for o in data['meshes']:
        if not o['instances'] or o.get('group') in ('Water','Motor','Crowd') or o['name'].startswith('Distance'):continue
        X=np.array(o['instances']);C=X[:,:3]
        with (root/o['file']).open('rb') as f:
            header,nv,nf,ns=struct.unpack('<4sIII',f.read(16))
            v=np.fromfile(f,dtype='<f4',count=nv*9).reshape(nv,9)[:,:3].copy()
            triangles=np.fromfile(f,dtype='<u4',count=nf*3).reshape(nf,3)
        size=np.maximum(np.abs(v.min(axis=0)),np.abs(v.max(axis=0)))
        r=np.linalg.norm(size*X[:,6:9],axis=1)
        cand,=np.where(broad.query(C)[0]<r+np.linalg.norm(dims,axis=1).max())
        for i in cand:
            mat=matrix(*X[i,3:6])@np.diag(X[i,6:9])
            vv=v@mat.T+C[i]
            lo=vv.min(axis=0);hi=vv.max(axis=0)
            boxes,=np.where(((qmin<hi)&(qmax>lo)).all(axis=1))
            if not len(boxes):continue
            tr=vv[triangles]
            low=tr.min(axis=1);high=tr.max(axis=1)
            G=np.where(((low<tmax)&(high>tmin)).all(axis=1))[0]
            if not len(G):continue
            low,high=low[G],high[G]
            if len(G)>128 and len(boxes)>14:
                cent=(low+high)*.5;radius=np.linalg.norm(high-low,axis=1)*.5
                cand2=(broad.query(cent)[0] < np.linalg.norm(dims,axis=1).max()+radius)
                G=G[cand2];low=low[cand2];high=high[cand2]
            if not len(G):continue
            for j in boxes:
                SEL=G[((low<qmax[j])&(high>qmin[j])).all(axis=1)]
                if not len(SEL):continue
                T=(tr[SEL]-P[j])@rot[j].T
                inside=SEL[sat(T,np.broadcast_to(dims[j],(len(T),3)))]
                if len(inside):
                    materials=[a['name'] for a in o['slots'] if np.any((inside>=a['first']) & (inside<a['first']+a['count']))]
                    hits.append(dict(piece=o['name'],index=int(i),segment=int(j),station=P[j].round(2).tolist(),position=C[i].round(2).tolist(),n=len(inside),surfaces=materials))
    return hits
def audit(routes,targets):
    data=json.loads((stage/'hyc/manifest.json').read_bytes())
    for key in targets:
        hits=check(data,key,*routes[key])
        out=root/'Logs'/('envelope_'+key+'.json')
        out.write_text(json.dumps(hits,indent=2),encoding='utf8')
        print(key,len(hits),'intersections')
        group=defaultdict(list)
        for h in hits:group[h['piece']].append(h)
        for k,hh in group.items():
            p=[q['segment'] for q in hh]
            print(k,len(hh),min(p),max(p),hh[0]['station'],hh[0]['surfaces'][:3],flush=True)
if __name__=='__main__':
    audit(dict(inlet=(INBOUND[3:-8],),outlet=(OUTBOUND[8:-3],),east=(EASTWAY,1.318,.26,3.247),ramp_n=(N_HIGH[5:-9],),ramp_s=(S_HIGH[5:-9],)),sys.argv[1:] or ['inlet','outlet','east'])

