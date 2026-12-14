"""Long view motion LOD. The same fitted silhouettes and motion bank as the
near skeletal actors. Positions are sampled in the local tangent frame of each
pedestrian instance. No photographed or billboard people are used."""
from rig import root,assets,idx,names,parents,T,J,local
from scgeom import World,rel,spec
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from pathlib import Path
from PIL import Image
from functools import lru_cache
import numpy as np, json, fast_simplification as qem,struct
from access import Envelope
from life import route
from types import SimpleNamespace

data=assets/'Derived'/'Crowd'
MODELS=(2,3,6,12,26,27,28,29)
@lru_cache
def bank():
    f=(root/'Project/ShanCheng/Content/SCData/StreetMotion.scmotion').open('rb')
    _,_,n,j=struct.unpack('<4i',f.read(16))
    assert j==len(names)
    clips={}
    for _ in range(n):
        i,count,duration,stride,key=struct.unpack('<iiff32s',f.read(48))
        name=key.rstrip(b'\0').decode('ascii')
        row=np.fromfile(f,dtype='<f4',count=count*(7+j*4)).reshape(count,-1)
        frames=np.floor(np.arange(16)*(count-1)/16.+.5).astype(int)
        clips[name]=(row[frames,4:].astype('f8'),float(stride),float(duration))
    return clips

def towards(a,b):
    a=np.broadcast_to(a,b.shape).copy()
    a/=np.maximum(1.e-6,np.linalg.norm(a,axis=1))[:,None]
    b=b/np.maximum(1.e-6,np.linalg.norm(b,axis=1))[:,None]
    return Rotation.from_quat(np.c_[np.cross(a,b),1.+(a*b).sum(1)]).as_matrix()

@lru_cache
def transforms(walk,at_rest):
    all_clips=bank()
    w=all_clips[walk][0]
    a=all_clips[at_rest][0]
    off=np.concatenate((w,a,w,a),0)
    refs=np.asarray(T)
    loc=Rotation.from_quat(off[:,3:].reshape(-1,4)).as_matrix().reshape(len(off),len(names),3,3)
    G=np.empty_like(loc)
    X=np.zeros((len(off),len(names),3))
    for j,k in enumerate(names):
        if not j:G[:,j]=np.eye(3);continue
        p=parents[k]
        v=refs[p,:3,:3].T@(refs[j,:3,3]-refs[p,:3,3])
        X[:,j]=off[:,:3]*.01 if j==1 else X[:,p]+G[:,p]@v
        G[:,j]=G[:,p]@loc[:,j]
        # Keep the near actor's left hand on the tilted canopy shaft in
        # both standing and walking clips, even in a 40-pixel silhouette.
        if k=='upperarm_l' or k=='lowerarm_l':
            d=J['lowerarm_l' if k=='upperarm_l' else 'hand_l']-J[k]
            point=np.array([.332,.181,1.23] if k=='upperarm_l' else [.286,.298,1.41])
            G[32:,j]=towards(d,point-X[32:,j])@refs[j,:3,:3]
    skin=G@refs[None,:,:3,:3].swapaxes(2,3)
    return skin,X,all_clips[walk][1],all_clips[at_rest][2]

def load_mesh(defn):
    n=defn['verts']
    v=np.fromfile(root/defn['file'],offset=16,dtype='<f4',count=9*n).reshape(-1,9)
    faces=np.fromfile(root/defn['file'],offset=16+n*36,dtype='<u4').reshape(-1,3)
    skins=np.fromfile(root/defn['skin'],dtype=np.dtype([('K','<u2',(4,)),('W','<f4',(4,))]))
    assert len(skins)==n
    return v,faces,skins

def reduce(defn):
    v,tri,S=load_mesh(defn)
    # Weld UV cuts in bind space and decimate by part so the hair, hands
    # and shoes retain their own contours and draw as solid geometry.
    pts=[];norm=[];indices=[];colours=[];weights=[]
    for part in defn['slots']:
        m=part['name']
        if m in {'Smile','InnerEye','Iris','NeckCloth'}:continue
        f=tri[part['first']:part['first']+part['count']]
        a,inv=np.unique(f.ravel(),return_inverse=True)
        p=v[a,:3].astype('f8')
        _,w,ii=np.unique(np.round(p,4),axis=0,return_index=True,return_inverse=True)
        ff=ii[inv].reshape(-1,3).astype('i4')
        ff=ff[(ff[:,0]!=ff[:,1])&(ff[:,1]!=ff[:,2])&(ff[:,2]!=ff[:,0])]
        if len(ff)<1:continue
        shirt=m.startswith('PersonTunic')
        skin=m.startswith('Complexion') or m.startswith('Hands')
        dye='acaa9d' if shirt else '404958' if m=='RivetedDenim' else '433832' if m.startswith('Tail') else 'c38a6b' if skin else '251f20' if m=='Keratin' else '393739'
        budget=746 if shirt else 483 if m.startswith('Tail') or m=='RivetedDenim' else 372 if skin else 366 if m=='Keratin' else 217
        if m.startswith('V01_'):continue
        if m.startswith('Ensemble_'):budget=1611
        if len(ff)>budget:
            pp,tt=qem.simplify(np.ascontiguousarray(p[w]),ff,target_count=budget,agg=7.8)
        else:pp,tt=p[w],ff
        if not len(pp) or not len(tt):continue
        d,inds=cKDTree(p).query(pp)
        near=a[inds]
        indices.append(tt.astype('i4')+sum(map(len,pts)))
        # Clip far QEM outliers to the original skin. One material for all parts.
        bad=d>.026
        pp[bad]=p[inds[bad]]
        pts.append(pp);norm.append(v[near,3:6]);weights.append(S[near])
        c=np.tile(np.array([*bytes.fromhex(dye),255 if shirt else 0]),(len(pp),1))
        if shirt:c[:,:3]=(c[:,:3]*(.864+.145*(pp[:,2:3]>.924))).astype(int)
        if m=='KnitTrainers':c[pp[:,2]<.044,:3]=[134,132,123]
        if m.startswith('Ensemble_'):
            from castparty import distant_colors
            c=distant_colors(m,v[near,6:8])
        colours.append(c.astype('u1'))
    return np.vstack(pts),np.vstack(norm),np.vstack(colours),np.vstack(indices),np.concatenate(weights)

def wardrobe(w,defn):
    data.mkdir(parents=True,exist_ok=True)
    j=defn['id']
    source=defn['lods'][-1]
    P,N,C,I,S=reduce(source)
    walk=('WalkB','WalkA','WalkC','WalkD')[j%4]
    idle=('Ready','Shift','Think','Wait','Ready','Shift')[j%6]
    G,X,stride,seconds=transforms(walk,idle)
    assert len(P)<=2048
    Y=np.zeros((len(X),len(P),3))
    A=np.zeros((len(P),3))
    for t in range(4):
        k=S['K'][:,t];weights=S['W'][:,t,None]
        p=P-np.asarray(T)[k,:3,3]
        R=G[:,k]
        Y+=weights[None]*(X[:,k]+np.einsum('mnij,nj->mni',R,p))
        A+=weights*np.einsum('nij,nj->ni',R[16],N)
    Y=local(Y);A=local(A)
    Y[:,:,2]-=np.minimum(.045,np.maximum(-.045,Y[:,:,2].min(axis=1)))[:,None]
    pose=Y[16]
    height=64
    tex=np.full((64,2048,3),128,dtype='u1')
    diff=(Y-pose[None])/.008
    tex[:,:len(P)]=np.clip(128+np.round(diff),0,255).astype('u1')
    buf=tex.reshape(height,2048,3)
    name='Distance%02d'%j
    out=data/(name+'.png');Image.fromarray(buf).save(out,compress_level=2)
    uv=(np.stack([np.arange(len(P))%2048,np.arange(len(P))//2048],axis=-1)+.5)/[2048.,64.]
    tag='Move_Distance%02d'%j
    m=w.mesh(name,'Crowd',nanite=False,auto=False,gi=False,shadow=False,tag=tag,cull=965.)
    w.mat(spec(name,kind='pedestrian',arm=rel(out),rough=.763,two=True))
    m.addraw(name,pose,A/np.maximum(.0001,np.linalg.norm(A,axis=1))[:,None],uv,C,I)
    w.freeze(m)
    errors=(tex[:,:len(P)].astype(float)-128-diff)*8
    feet=Y[:,:,2].min(axis=1)
    print(name,len(P),len(I),'heel mm',np.round(feet.min()*1000,1),np.round(feet.max()*1000,1),'delta mm',np.round(abs(errors).max(),1),flush=True)
    return dict(tag=tag,name=name,verts=len(P),triangles=len(I),walk=walk,idle=idle,stride=round(stride,5),seconds=round(seconds,5),
                gap_mm=np.round(np.percentile(feet*1000,[0,50,100]),2).tolist(),max_quantization_mm=round(float(abs(errors).max()),3))


def audience(w,extra=True):
    # Append only after cast, vendors and storytellers. Their save IDs never change.
    from story import pavement,bank as bankpoint,upper
    P=w.play
    hull=Envelope(w.colliders)
    rng=np.random.default_rng(2578)
    make=lambda options:options[rng.integers(0,len(options))]
    count=len(P['pedestrians'])
    B=P['pedestrians']
    fixed=[*P['neighbours'],{'p':P['start']},*P['stamps']]
    spots=[q['p'] for q in B+fixed if 'p' in q]
    def guest(p,yaw,rain=False,gap=.925,**opts):
        if np.linalg.norm(np.array(spots)-p,axis=1).min()<gap:return
        if hull.margin(p,.341,1.857)[0]<.04:return
        model=make(MODELS)
        woman=model in [6,12,29]
        chat=make([0,2,4,6,9] if woman else [1,3,5,7,8,10,11])
        umbrella=-1
        canopy=int(rng.integers(5))
        if rain:
            key='BambooParasol'+(str(canopy) if canopy else '')
            umbrella=len(w.groups[key]['instances'])
            w.place(key,(*p[:2],p[2]-48.),scale=.01)
        B.append(dict(model=model,p=list(p),yaw=float(yaw),scale=round(float(rng.uniform(.944,1.054)),4),
                      woman=woman,chat=chat,umbrella=umbrella,canopy=canopy,**opts))
        spots.append(list(p))
        return True
    if extra:
        for key,add in [('street',19),('river',14),('gallery',8),('city',13)]:
            length,sample=route(w,key)
            for i in range(add):
                # The bridge deck and the driving lane both remain clear. Walk
                # opposing pairs in speed bands along the four surveyed paths.
                sign=1 if i%2 else -1
                for trial in range(12):
                    s=round((i+rng.uniform(.04,.962))*(length-8.)/add+4.,3)
                    lane=sign*rng.uniform(.296,.842)
                    if key=='river':lane=lane*.86+.21
                    if key=='gallery':lane*=.65
                    p,yaw=sample(s,lane)
                    if key=='street' and 57.<p[0]<166.:continue
                    if guest(p,yaw+(180. if sign<0 else 0.),key!='gallery' and rng.random()>.269,1.49,
                             track=key,s=s,sign=sign,lane=round(lane,3),pace=round(float(rng.uniform(.87,1.46)),3)):break
        # Clusters are kept in front of shop windows, at tree wells and at
        # the riverside rail, not sprinkled midway through pedestrian traffic.
        for j,g in enumerate(P['stores']):
            x,y,z=g['p']
            if j==0 or 96.<x<140.:continue
            s=-1. if j%2 else 1.
            for k in range(1+j%3):
                px=x+s*(.533-1.158*k)
                py=max(-1.924,min(y-1.146-rng.uniform(.06,.491),.495))
                if 91.7<px<98.4:continue
                guest(pavement(px,py),rng.uniform(45,130) if k!=1 else (176. if s>0 else 14.),False,1.018)
        for x in [2.1,13.6,16.7,24.75,48.6,55.14,63.1,71.8,86.9,98.05,122.381,145.591,163.09,173.88]:
            for i in range(2):
                px=x+i*rng.uniform(1.132,1.628)
                guest(bankpoint(px,rng.uniform(.677,.928)),-80 if i==0 else -138,rng.random()<.59,1.126)
        for i,x in enumerate([21.7,26.4,32.2,48.37,52.51,58.12,61.928,69.71,81.26,88.52,94.213,108.41,117.521,127.06,132.779,149.741,158.65,173.46,178.46]):
            for k in range(i%3+1):
                X=x+k*1.261
                # The ground at eleven is a stepped polygon in plan. On the
                # pavilion side a single rectangular bound could allow a
                # visitor to stand on the far side of the stone parapet.
                edge=47.62 if X<34. else 42.645 if X<58. else 42.102 if X<96.402 else 42.15 if X<104.707 else 41.048 if X<129.797 else 45.362 if X<143. else 45.376 if X<173.845 else 43.622
                Y=edge+rng.uniform(1.10,1.854) if i%5 else rng.uniform(54.45,55.23)
                guest(upper(X,Y),
                      -71. if k!=1 else -144.,i%3==1,1.17)
        # West service apron, 809713509. Place shoppers only on the flat sill
        # or on the surveyed ground clear of the sloping entrance and through lane.
        from westapron import walk_surface
        from site_frame import W
        vertices=np.asarray(W['809713509'][0])
        for edge,count in [(2,8),(4,4)]:
            a,b=vertices[edge],vertices[edge+1]
            e=(b-a)/np.linalg.norm(b-a)
            outward=np.array([e[1],-e[0]])
            for cell in range(count):
                c=a+(b-a)*(cell+.5)/count
                for n in range(1+(edge==2 and cell in (1,3,6) or edge==4 and cell in (0,2))):
                    for off in ([.113,-1.26,.88,-.477,1.172] if n==0 else [-1.31,1.375]):
                        p=c+outward*1.275+e*off
                        if guest([float(p[0]),float(p[1]),1.189],rng.uniform(66,118) if n==0 else (-8. if off<0 else 193.),False,1.081):
                            break
        for i,(px,py,a) in enumerate([(-12.11,1.915,166),(-15.815,.742,14),(-20.88,-.389,172),
                (-22.21,-.497,22),(-23.877,.06,74),(-29.24,-.503,129),(-33.286,-.54,-8),(-39.77,4.711,-136),
                (-40.944,3.501,51),(-61.55,-5.249,99),(-64.714,-6.02,-145),(-67.32,-5.431,62),
                (-77.336,-8.02,22),(-76.126,-7.673,194),(-88.1,-9.232,100),(-96.91,-10.56,198),
                (-99.271,-10.127,13),(-111.125,-11.274,10),(-113.581,-11.449,142)]):
            guest([px,py,walk_surface(px,py)],a,i%3!=1,1.145)
    # Group by the corresponding cut of cloth. Per-instance custom data holds
    # the same gait, dye, stance and direction as the near actor.
    from castparty import vote
    vote(w)
    longrange=set(MODELS)|{a['model']for a in B if a['model']>=41 and not a.get('indoor')}
    suites={s['id']:wardrobe(w,s) for s in P['people'] if s['id'] in longrange}
    for item in B:
        j=item['model']
        if j not in suites or item.get('streetRole'):continue
        model=suites[j]
        name=model['name']
        item.update(rangeSlot=len(w.groups[name]['instances']),rangeGait=model['stride'],rangeHold=model['seconds'])
        w.place(name,[*item['p'][:2],item['p'][2]-37.],scale=.001)
    report={'initial':count,'after':len(B),'walking':sum('track' in a for a in B),
            'people':len(B)+len(P['neighbours']),'canopies':sum(a.get('umbrella',-1)>=0 for a in B),'lod':suites}
    (root/'Logs/visitor_qc.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('Crowd',len(B)+len(P['neighbours']),'including',report['walking'],'walking,',report['canopies'],'umbrellas',flush=True)

def test():
    M=json.loads((assets/'Derived/hyc/manifest.json').read_bytes())
    w=World('CrowdTest');w.play=M['play'];w.colliders=M['colliders'];w.reroutes=M['traffic']
    w.play['pedestrians']=w.play['pedestrians'][:77]
    w.groups.update({k['name']:k for k in M['meshes'] if 'Umbrella' in k['tag']})
    audience(w)
if __name__=='__main__':test()

