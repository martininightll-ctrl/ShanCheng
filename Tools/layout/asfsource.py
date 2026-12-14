"""CMU Graphics Lab data imported as sampled rotations. A parsed ASF carries
its own joint basis, channel order, bind direction and measured segment lengths.
All rotations are handled on the unit sphere to avoid Euler wrapping."""
import re
from kinetic import *
from scipy.spatial.transform import Rotation
base=root/'Assets/Performers/CMU'
def rot(axis):
    return Rotation.from_euler('xyz',axis,degrees=True).as_matrix()
def rz(ang):
    return Rotation.from_rotvec(np.asarray(ang)[...,None]*np.array([0.,0.,1.])).as_matrix()
@lru_cache(None)
def armature(subject):
    s=(base/subject/(subject+'.asf')).read_text(errors='ignore')
    assert 'order TX TY TZ RX RY RZ' in s
    # The ASF length constant is the number of capture units per inch.
    scale=.0254/float(re.search(r'length\s+([\d.]+)',s).group(1))
    data=s.split(':bonedata')[1].split(':hierarchy')[0]
    bones={}
    for b in re.findall('begin(.*?)end',data,re.S):
        d={s[0]:s[1:] for s in (z.split() for z in b.splitlines()) if len(s)>1}
        v=np.array(d['direction'],float)*(float(d['length'][0])*scale)
        assert d['axis'][-1]=='XYZ'
        ax=rot(np.array(d['axis'][:3],float))
        chan=['xyz'.index(t[-1]) for t in d.get('dof',[])]
        bones[d['name'][0]]=(v,ax,chan)
    tree={}
    for row in s.split(':hierarchy')[1].splitlines():
        b=row.strip().split()
        if len(b)>1:tree[b[0]]=b[1:]
    return bones,tree,scale
@lru_cache(maxsize=6)
def read(label):
    subject=label.split('_')[0]
    bones,tree,scale=armature(subject)
    p=base/subject/(label+'.amc')
    raw=p.read_text(errors='ignore')
    assert ':DEGREES' in raw
    tracks={}
    for line in raw.splitlines():
        a,_,b=line.strip().partition(' ')
        if a=='root' or a in bones:tracks.setdefault(a,[]).append(b)
    counts=[len(a) for a in tracks.values()]
    assert max(counts)-min(counts)<=1, (label,counts)
    # Some archives end after the last foot channel, leaving a partial frame.
    N=min(counts)
    def parse(k):return np.fromstring(' '.join(tracks[k][:N]),sep=' ').reshape(N,-1)
    a=parse('root')
    P={'root':a[:,:3]*scale};R={'root':rot(a[:,3:])}
    def visit(b):
        for k in tree.get(b,[]):
            v,C,ch=bones[k]
            if ch:
                e=np.zeros((N,3))
                e[:,ch]=parse(k)
                R[k]=R[b]@C@rot(e)@C.T
            else:R[k]=R[b]
            P[k]=P[b]+apply(R[k],v)
            visit(k)
    visit('root')
    P={k:a@basis.T for k,a in P.items()}
    R={k:basis@a@basis.T for k,a in R.items()}
    return P,R
def facing(R):
    v=R['root'][:,:,1]
    return np.unwrap(np.arctan2(-v[:,0],v[:,1]))
def stats(label):
    P,R=read(label)
    top=norm(P['head']-P['root'])
    print(label,len(top),round(len(top)/120,2),'seconds; yaw',np.round(np.degrees(np.percentile(facing(R),[0,50,100])),0),
            'root spread',np.round(np.ptp(P['root'],0),2),
            'foot height',np.percentile(P['lfoot'][:,2],[10,90]).round(3),
            'spine',round(float(np.median(top)),3))
if __name__=='__main__':
    for d in sorted(base.glob('*/*.amc')):
        try:stats(d.stem)
        except Exception as e:print('Failed',d.stem,e)

