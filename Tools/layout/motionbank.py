"""Create the D-only game data for SCOptical using in-betweened local poses.
Pose data is read from the packaged content mount, never from a network path.
"""
from natural import *
from sole import min_sole,samples
import hashlib
def foot_metrics(A,X,dist):
    d={s:min_sole(A,X,s) for s in ('_l','_r')}
    low=np.minimum(d['_l'],d['_r'])
    errors=[]
    for s in ('_l','_r'):
        h,t=samples(A,X,s)
        for basis in [h,t]:
            q=basis[:,:2].copy();q[:,1]+=np.linspace(0,dist,len(q))
            g=1000.*norm(np.diff(q,axis=0))
            ground=np.maximum(basis[:,2],d[s])<.010
            ok=ground[1:]&ground[:-1]
            errors.extend(g[ok].tolist())
    return dict(min_mm=round(float(low.min()*1e3),3),median_mm=round(float(np.median(low)*1e3),3),
                p95_drift_mm=round(float(np.percentile(errors,95)),3) if errors else None)
extras=['Action_dance','Action_interact','Action_pick_up_from_a_table','Action_sit_down','Idle_sitting','Action_stand_up_from_sitting',
    'Idle_talking','Idle_arms_folded_waiting','Idle_relaxed','Walk_formal','Walk_carrying']
if __name__=='__main__':
    clips=list(tales)+extras
    body=bytearray(struct.pack('<4i',0x314d4353,1,len(clips),len(names)))
    out=root/'Project/ShanCheng/Content/SCData'
    stats={}
    for i,k in enumerate(clips):
        if k in tales:
            q,A,X,d=optical(k)
            label,s,e,kind,blendTime=tales[k]
            duration=(e-s)/120
            take='CMU '+label
            qc=foot_metrics(A,X,d)
            # Each track includes a continuous end frame.
            assert np.allclose(np.abs((q[0,3:].reshape(-1,4)*q[-1,3:].reshape(-1,4)).sum(1)),1.,atol=.001),k
        else:
            q,A,X,d=retarget(k)
            duration=(len(q)-1)/30.
            qc=foot_metrics(A,X,d)
            take='KinemIQ '+k
        feet=np.stack([X[s][:,a]*100. for s in ('foot_l','foot_r') for a in (1,2)],axis=1).astype('<f4')
        n=len(q)
        rows=np.concatenate([feet,q],1)
        assert rows.shape==(n,7+len(names)*4) and np.isfinite(rows).all()
        body+=struct.pack('<iiff32s',i,n,duration,100.*d,k.encode('ascii'))
        body+=rows.astype('<f4').tobytes()
        stats[k]=dict(name=k,index=i,source=take,samples=n,seconds=duration,metres=float(d),shoe=qc)
        print(i,k,n,round(float(d),3),qc,flush=True)
    target=out/'StreetMotion.scmotion'
    target.write_bytes(body)
    report=dict(note='Optical foot validation in reference-size rig space over a level surface, before runtime blending and terrain IK. Drift is per sampled interval for heel and toe within 10 mm of the ground.',bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),bones=names,takes=stats)
    (root/'Logs/movement.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf8')

