"""Original locomotion sampler. Places recorded body motion into the rig.py bind pose.
The raw optical markers are never used as a skin. End effectors are solved
against the virtual shoe before converting back to compact local rotations."""
from asfsource import *
from scipy.ndimage import gaussian_filter1d
# Subject, inclusive source interval at 120 Hz, use, seconds of transition
tales={
  'Shift': ('111_28',32,1111,'stand',.4),
  'Think': ('111_28',1092,1854,'stand',.46),
  'Listen': ('18_08',532,1818,'upper',.511),
  'Explain': ('19_08',119,727,'upper',.43),
  'Discuss': ('19_08',1173,1997,'upper',.46),
  'Shrug': ('111_25',4,280,'upper',.21),
  'Wait': ('40_10',2033,2860,'stand',.436),
  'Ready': ('82_08',213,1006,'stand',.38),
  'WalkA': ('07_01',67,198,'walk',.141),
  'WalkB': ('02_01',146,277,'walk',.143),
  'WalkC': ('07_04',67,242,'walk',.149),
  'WalkD': ('07_12',30,136,'walk',.145),
  'JogA': ('02_03',49,142,'run',.11),
  'Up': ('83_27',527,731,'climb',.223),
  'Down': ('113_19',449,600,'descend',.219),
  'Sprint': ('09_01',35,124,'run',.145),
}
def smooth(r,sigma=1.6):
    v=Rotation.from_matrix(r).as_quat()
    v[1:]*=np.where(np.cumprod(np.sign((v[1:]*v[:-1]).sum(1)))<0.,-1.,1.)[:,None]
    return Rotation.from_quat(gaussian_filter1d(v,sigma,axis=0,mode='nearest')).as_matrix()
def close_gap(q,end):
    # Split seam compensation evenly across both ends. Only root-relative
    # samples are processed, establishing a shared contact pose for loops.
    t=np.minimum(np.arange(len(q)),np.arange(len(q))[::-1])/max(1.,end)
    k=(1.-np.clip(t,0.,1.))
    k=k*k*(3.-2.*k)
    if len(q.shape)==2:
        d=q[-1]-q[0]
        return q+np.multiply.outer(np.sign(np.arange(len(q))[::-1]-np.arange(len(q)))*.5*k,d)
    diff=Rotation.from_matrix(q[0].T@q[-1]).as_rotvec()
    return q@Rotation.from_rotvec(np.multiply.outer(np.sign(np.arange(len(q))[::-1]-np.arange(len(q)))*.5*k,diff)).as_matrix()
def source(tale):
    label,start,end,use,seconds=tales[tale]
    P,R=read(label)
    x=slice(start,end+1)
    a=P['root'][x]
    mobile=use in ('walk','climb','descend','run')
    if mobile:
        r=a[-1]-a[0];yaw=np.arctan2(-r[0],r[1])
        length=np.linalg.norm(r[:2])
    else:
        yaw=np.median(facing(R)[x]);length=0.
    A=rz(-yaw)
    X={k:(p[x]-a)@A.T for k,p in P.items()}
    Q={k:smooth(A@v[x],2.666 if ('hand' in k or 'wrist' in k or 'toes' in k or 'foot' in k) else 1.873) for k,v in R.items()}
    origin=a@A.T
    if mobile:origin-=np.linspace(origin[0],origin[-1],len(origin))
    else:origin-=np.median(origin,axis=0)
    origin[:,2]-=np.max(origin[:,2])
    if use in ('stand','upper'):
        origin[:,0]*=.533
        origin[:,1]*=.24
    return X,Q,origin,length,mobile
def clean_align(a,b,old):
    return align(apply(old,a),b)@old
def hinge(k,v,n):
    upper=n[0];lower=n[1];tip=n[2]
    a=k[upper];b=k[lower];c=k[tip]
    length1=norm(J[lower]-J[upper]);length2=norm(J[tip]-J[lower])
    reach=v-a
    d=np.clip(norm(reach),abs(length1-length2)+.001,length1+length2-.00013)
    D=unit(reach)
    x=(d*d+length1**2-length2**2)/(2.*d);h=np.sqrt(np.maximum(0,length1**2-x*x))
    plane=b-a
    plane=unit(plane-D*np.sum(plane*D,1)[:,None])
    knee=a+x[:,None]*D+h[:,None]*plane
    return knee,v
def solve_fk(A,base):
    X={'root':np.zeros_like(base),'pelvis':base}
    for j,u in enumerate(names[2:],2):
        k=names[parents[u]]
        if u not in A:A[u]=A[k]
        X[u]=X[k]+apply(A[k],J[u]-J[k])
    return X
def pose(tale):
    label,start,end,use,secs=tales[tale]
    P,R,origin,length,mobile=source(tale)
    n=len(origin);I=np.tile(np.eye(3),(n,1,1))
    A={'root':I,'pelvis':R['root']}
    e=(end-start)/120.
    for j,(u,v,f) in enumerate([('root','lowerback',.68),('lowerback','upperback',.21),('lowerback','upperback',.83),
                              ('upperback','thorax',.39),('upperback','thorax',1.)]):
        A['spine_0'+str(j+1)]=blend(R[u],R[v],f)
    A['neck_01']=R['lowerneck'];A['neck_02']=R['upperneck'];A['head']=R['head']
    # Set a shared forward rest gaze but retain the captured nods and glances.
    walking=use in ('walk','run')
    target={'walk':[-8.,0.,0.],'run':[-6.,0.,0.],'stand':[-7.,0.,0.],
            'upper':[-6.,0.,0.],'climb':[-2.,0.,0.],'descend':[-19.,0.,0.]}[use]
    for k,f in [('neck_01',.459),('neck_02',.71),('head',1.)]:
        rot=Rotation.from_matrix(A[k]).as_euler('xyz',degrees=True)
        ref=np.median(np.unwrap(rot,period=360.,axis=0),0)
        delta=np.unwrap(rot,period=360.,axis=0)-ref
        amount=np.array([.69,.571,.487 if mobile else .636])
        angle=np.array(target)*f+np.clip(delta*amount,[-16.,-11.,-24.],[12.,11.,24.])
        A[k]=Rotation.from_euler('xyz',angle,degrees=True).as_matrix()
    if tale in ('Shift','Think','Shrug'):
        for j in range(1,6):
            k='spine_0'+str(j)
            A[k]=Rotation.from_euler('x',-4.7 if j>1 else -3.,degrees=True).as_matrix()@A[k]
    # Calibrate for marker subjects who lean strongly or turn away from the other actor.
    reference=armature(label.split('_')[0])[0]
    for side,f in [('l',1.),('r',-1.)]:
        tail='_'+side
        A['clavicle'+tail]=blend(R['thorax'],R[side+'clavicle'],.72)
        for u,v,b in [('upperarm','lowerarm','humerus'),('lowerarm','hand','radius'),('thigh','calf','femur'),('calf','foot','tibia')]:
            a=J[v+tail]-J[u+tail]
            dest=basis@reference[side+b][0]
            A[u+tail]=R[side+b]@align(a,dest)
        # Reproduce capture wrist rotations but ignore the dummy finger
        # data in this database. Use a relaxed grasp carried by the wrist.
        wrist=blend(R[side+'wrist'],R[side+'hand'],.312)
        palm=frame(J['middle_01'+tail]-J['hand'+tail],J['index_01'+tail]-J['pinky_01'+tail])
        horizontal=frame(np.array([f,0.,0.]),np.array([0.,1.,0.]))
        A['hand'+tail]=wrist@horizontal@palm.T
        A['foot'+tail]=R[side+'foot']@align(J['ball'+tail]-J['foot'+tail],basis@reference[side+'foot'][0])
        A['ball'+tail]=blend(A['foot'+tail],R[side+'toes']@align(np.array([0.,1.,0.]),basis@reference[side+'toes'][0]),.647)
    base=origin+J['pelvis']
    X=solve_fk(A,base)
    # Constrain the medial elbow and wrist by the actual garment envelope.
    # A light medial clearance is only needed near the side of the torso.
    # Raised and crossed arms in speech stay free. Keep the optical twist.
    for tail,sgn in [('_l',1.),('_r',-1.)]:
        u,v,b='upperarm'+tail,'lowerarm'+tail,'hand'+tail
        chest='spine_04'
        right=sgn*A[chest][:,:,0]
        fore=A[chest][:,:,1]
        medial=X[v]-X[chest]
        across=(medial*right).sum(1)
        forward=(medial*fore).sum(1)
        dist=np.sqrt(across**2+(.91*forward)**2)
        growth=np.clip(.228-dist,.0,.098)*np.clip((across-.084)*13.,0.,1.)
        growth*=np.clip((X[u][:,2]-X[v][:,2]-.03)/.153,0.,1.)
        growth=gaussian_filter1d(growth,2.396)
        upper=unit(X[v]+right*growth[:,None]-X[u])
        A[u]=clean_align(J[v]-J[u],upper,A[u])
        new_elbow=X[u]+upper*norm(J[v]-J[u])
        reach=X[b]+new_elbow-X[v]
        hip=reach-X['pelvis']
        across=(hip*right).sum(1)
        forward=(hip*fore).sum(1)
        adj=np.clip(.251-np.sqrt(across**2+forward**2),.0,.077)
        adj*=np.clip((across-.10)*12.,0.,1.)*np.clip((1.107-reach[:,2])/.103,0.,1.)
        reach+=right*gaussian_filter1d(adj,2.56)[:,None]
        A[v]=clean_align(J[b]-J[v],reach-new_elbow,A[v])
    X=solve_fk(A,base)
    # Preserve the vertical swing of the feet. When one is planted, match
    # with a two-bone solve without moving the planted heel with the pelvis.
    z0={};z1={};actual={};target={}
    for side in ('l','r'):
        tail='_'+side
        heel='foot'+tail;ball='ball'+tail
        z0[side]=np.minimum(X[heel][:,2]-J[heel][2],X[ball][:,2]-J[ball][2])
    minimum=np.minimum(z0['l'],z0['r'])
    raiseby=np.zeros(n)
    if use=='run':
        q=np.minimum.reduce([(P[s+'foot']+origin)[:,2] for s in 'lr'])
        raiseby=(q-np.percentile(q,8)).clip(0.,.134)
    base[:,2]+=gaussian_filter1d(raiseby-minimum,.91)
    X=solve_fk(A,base)
    if not mobile:
        for s in ('l','r'):
            thigh,shin,ankle=['%s_%s'%(b,s) for b in ('thigh','calf','foot')]
            heel=X[ankle].copy();target[s]=np.median(heel,0)
            target[s][0]=(1 if s=='l' else -1)*np.clip(abs(target[s][0]),.119,.206)
            target[s][1]=np.clip(target[s][1],-.126,.119)
            heel[:,:2]=target[s][:2]
            heel[:,2]-=np.minimum(X[ankle][:,2]-J[ankle][2],X['ball_'+s][:,2]-J['ball_'+s][2])
            knee,heel=hinge(X,heel,[thigh,shin,ankle])
            A[thigh]=clean_align(J[shin]-J[thigh],knee-X[thigh],A[thigh])
            A[shin]=clean_align(J[ankle]-J[shin],heel-knee,A[shin])
    # Smoothly close the loop and sample at 60 Hz, retaining foot contacts.
    nt=int(np.ceil((end-start)/2.))+1
    frames=np.rint(np.linspace(0,end-start,nt)).astype(int)
    base=close_gap(base[frames],int(secs*60))
    targetA={key:close_gap(r[frames],int(secs*60)) for key,r in A.items()}
    X=solve_fk(targetA,base)
    ground=np.minimum.reduce([(X[b+s])[:,2]-J[b+s][2] for s in ('_l','_r') for b in ('foot','ball')])
    X['pelvis'][:,2]+=close_gap(raiseby[frames,None],int(secs*60))[:,0]-ground
    X=solve_fk(targetA,X['pelvis'])
    from sole import lock
    targetA,X=lock(targetA,X,length,use,solve_fk)
    return targetA,X,length
@lru_cache(maxsize=16)
def optical(key):
    a,x,length=pose(key)
    return as_tracks(a,x),a,x,length
if __name__=='__main__':
    for k in tales:
        q,a,x,d=optical(k)
        print(k,len(q),'cycle',round(d,3),'root',np.round(np.median(q[:,:3],0),1),'height',np.round(np.percentile(x['head'][:,2],[3,96]),2),
             'wrist',np.round(x['hand_l'][0],2),flush=True)

