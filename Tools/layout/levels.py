"""Adaptive skeletal sections. Retain full eye detail, morphs and groom in conversation.
All reduced vertices are true existing vertices, retaining skin weights and source UV charts.
meshoptimizer v1.2, MIT, used only for offline asset preparation."""
from scgeom import *
import ctypes as C
import numpy.ctypeslib as NC
native=C.CDLL(str(root/'Tools/Meshopt/meshopt.dll'))
simpl=native.meshopt_simplifyWithAttributes
flt=NC.ndpointer(dtype='f4',flags='C_CONTIGUOUS')
flt3=NC.ndpointer(dtype='f4')
uint=NC.ndpointer(dtype='u4',flags='C_CONTIGUOUS')
simpl.argtypes=[uint,uint,C.c_size_t,flt3,C.c_size_t,C.c_size_t,flt3,C.c_size_t,flt,C.c_size_t,C.c_void_p,C.c_size_t,C.c_float,C.c_uint,C.POINTER(C.c_float)]
simpl.restype=C.c_size_t

def reduce_indices(v,f,num,perm=False,err=.31):
    if len(f)<=num:return f,0.
    assert f.min()>=0 and f.max()<len(v)
    src=np.ascontiguousarray(f,dtype='<u4')
    dst=np.empty_like(src)
    weights=np.array([.029,.029,.029,.053,.053],dtype='f4')
    error=C.c_float(0.)
    k=simpl(dst,src,src.size,v[:,:3],len(v),v.strides[0],v[:,3:8],v.strides[0],weights,len(weights),None,int(num)*3,err,2+(40 if perm else 0),C.byref(error))
    if k<3 and perm:return reduce_indices(v,f,num,False,err)
    if k<3 or k%3:return src,0.
    return dst[:k//3],float(error.value)
def lods(w,style,m,K,W):
    V=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)
    C0=V[:,8:].view('u1').reshape(-1,4)
    Bones=np.vstack(K).astype('<u2')
    Mass=np.vstack(W).astype('<f4')
    assert len(Bones)==len(Mass)==len(V)
    chain=[]
    for level in [1,2]:
        temp=w.mesh(m.name+'_LOD'+str(level),'Wardrobe',auto=False,nanite=False)
        srcids=[]
        for name,arr in m.faces.items():
            f=np.frombuffer(arr,dtype='<u4').reshape(-1,3)
            if not len(f): continue
            goals={'RivetedDenim':(5042,1422),'TailWool':(3833,1195),'TailWork':(4045,1220),'ShoeOxford':(1518,538),'SoftShoe':(1480,502),'KnitTrainers':(1955,766),'Keratin':(3100,1080),'NeckCloth':(602,161),'Tailoring':(912,264),'Slipware':(5288,1682),'GildedEdge':(2431,890),'LitPaper':(3255,1215),'Tassel':(178,91),'Thread':(450,118),'Button':(302,114),
                   'Iris':(387,127),'InnerEye':(114,56),'Smile':(340,116),'Shoe':(318,82),'Cuffs':(432,121)}
            if name.startswith('V01_'):n=(max(598,int(len(f)*.567)),max(233,int(len(f)*.178)))
            elif name.startswith('Ensemble_'):n=(18620,4670)
            elif name.startswith('AIR_'):n=(max(170,len(f)*49//100),max(110,len(f)*13//100))
            elif name.startswith('MPFB_male_'):n=(9570,3420)
            elif name.startswith('MPFB_shoes'):n=(1860,550)
            elif name.startswith('MPFB_Short_'):n=(7520,2490)
            elif name.startswith('MPFB_asian'):n=(8940,2450)
            elif name=='ArmSkin':n=(10955,3386)
            elif name=='RiverRib':n=(6815,1814)
            elif name.startswith('Complexion'):n=(5510,1129)
            elif name.startswith('Person'):n=(9420,2848)
            elif name.startswith('Hands'):n=(1790,432)
            else:n=goals.get(name,(566,198))
            goal=n[level-1]
            if name=='Keratin':
                # Keep complete hair and brow ribbons instead of trying to reduce isolated strips.
                offset=f.min()
                v=V[offset:f.max()+1]
                if np.min(v[:,7])<-.0001:raise ValueError()
                # Each two-triangle patch shares an edge with the next patch of its own lock.
                patches=f.reshape(-1,6)
                new=np.r_[True,patches[1:].min(1)>patches[:-1].max(1)]
                ends=np.flatnonzero(np.r_[new,True])
                group=np.cumsum(new)-1
                len0=np.diff(ends)
                alive=np.where(len0>2)[0]
                gain=min(1.,goal/(2*len0[alive].sum()))
                rng=np.random.default_rng(4310+style)
                chosen=alive[rng.random(len(alive))<gain]
                if not len(chosen):chosen=alive[:5]
                f=patches[np.isin(group,chosen)].reshape(-1,3)
                if not len(f):continue
            else:
                f,_=reduce_indices(V,f,goal,perm=level==2 or name in ['Smile','Thread','Button','Tailoring','InnerEye','NeckCloth'])
            ids,small=np.unique(f.ravel(),return_inverse=True)
            D=V[ids].copy();color=C0[ids].copy()
            if name=='Keratin' and len(D)%2==0:
                q=D[:,:3].reshape(-1,2,3)
                ctr=q.mean(1,keepdims=True)
                if np.max(np.linalg.norm(q-ctr,axis=2))<.008:
                    q[:]=ctr+(q-ctr)*min(5.8,.93/gain**.657)
            temp.addraw(name,D[:,:3],D[:,3:6],D[:,6:8],color,small.reshape(-1,3))
            srcids.extend(ids)
        S=np.array(srcids)
        skin=np.empty((len(S),24),dtype='u1')
        skin[:,:8]=Bones[S].view('u1')
        skin[:,8:]=Mass[S].view('u1')
        path=w.src/(temp.name+'.skin')
        path.write_bytes(skin.tobytes())
        w.freeze(temp)
        meta=w.frozen[temp.name].copy()
        meta.update(skin=rel(path),skinHash=hashlib.sha256(skin.tobytes()).hexdigest(),size=(.326,.117)[level-1])
        chain.append(meta)
    return chain
if __name__=='__main__':
    from rig import tailor
    from castfit import replace_face
    w=World('tailortest')
    for i in [1,2,13,17]:
        m,K,W=tailor(w,i)
        replace_face(w,m,K,W,i)
        ll=lods(w,i,m,K,W)
        print(m.name,m.count,[(s['verts'],s['tris']) for s in ll],[(s['name'],s['count']) for s in ll[-1]['slots']],flush=True)

