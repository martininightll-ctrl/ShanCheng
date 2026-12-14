"""Details for existing, measured faces on the upper bank. N08, N16 and
HU01 establish the colour changes and clumps of plants. Placement of
individual pots, window fittings, vines and lighting is estimated."""
from scgeom import *
from craft import Frame
from scipy.spatial.transform import Rotation
import random
def root_cover(w):
    # Use the authored scan vertices as sockets. A new crown must root in its
    # rock rather than sit on a guessed sloping plane from the DSM.
    name='Scan_cliff'
    if name not in w.frozen:return
    meta=w.frozen[name]
    vertex=np.fromfile(root/meta['file'],dtype='<f4',offset=16,count=9*meta['verts']).reshape(-1,9)
    rng=random.Random(533711)
    output=[]
    groups=['Creeper_0','Creeper_1','Creeper_2','Scan_bush_0','Scan_bush_1','Scan_bush_2']
    assert all(k in w.groups for k in groups)
    for k in groups:
        if w.groups[k]['cull']>0:w.groups[k]['cull']=max(274.,w.groups[k]['cull'])
    for inst in w.groups[name]['instances']:
        x,y,z,yaw,pitch,roll,sx,sy,sz=inst[:9]
        if not (-263.<x<-90.):continue
        m=Rotation.from_euler('ZYX',[yaw,-pitch,-roll],degrees=True).as_matrix()
        pos=(vertex[:,:3]*[sx,sy,sz])@m.T+[x,y,z]
        nor=vertex[:,3:6]@m.T
        height=pos[:,2].min()+sz*2.093
        # Grow only on the above-bank face, on shelves or in fissures.
        visible=(pos[:,1]<y+.69)&(pos[:,2]>max(4.,height))&(nor[:,2]>.146)
        sites=np.flatnonzero(visible)
        if len(sites)<5:continue
        grow=sorted(sites,key=lambda j:pos[j,1]*.43-nor[j,2]-pos[j,2]*.517)
        keep=[]
        for i in range(135):
            if len(keep)>=9 or (len(keep)>=5 and rng.random()<.029):break
            j=grow[int(len(grow)*rng.random()**1.68)]
            p=pos[j]
            if any(np.linalg.norm(q-p)<1.072 for q in keep):continue
            if any(np.linalg.norm(q-p)<.891 for q in output[-28:]):continue
            if nor[j,2]>.48 and rng.random()<.81:
                size=rng.uniform(.62,1.66)
                key=rng.choice(groups[3:])
                o=p-[0.,0.,.242*size]
                w.place(key,o,rng.uniform(-177.,177.),(1.39*size,1.15*size,.916*size))
            else:
                size=rng.uniform(.82,2.12)
                key=rng.choice(groups[:3])
                # The highest stem of a creeper is its mesh origin.
                w.place(key,p-nor[j]*.037,rng.uniform(-19,19)+yaw,(size,size,size*rng.uniform(.61,1.413)))
            keep.append(p)
        output+=keep
    print('Ravine planting anchored to exposed limestone',len(output),flush=True)
def lamplit(w):
    # Actual modeled downlights on a subset of the mapped roads. Keep
    # their falloff below the roadway on the opposite side of each slope.
    active=[]
    for j,s in enumerate(w.groups['HillLamp']['instances']):
        x,y,z,az=s[:4]
        if not (-267.<x<266. and 54.<y<413.) or j%5==3:continue
        if any((x-X)**2+(y-Y)**2<21.2**2 for X,Y in active):continue
        active.append((x,y))
        a=Frame((x,y,z),az)
        tint=['fbd49a','e1e6e7','fde1a6','ffce81','ffde9f'][j%5]
        w.light(a.pt(0.,-1.553,7.68),tint,7710.+1250.*(j%3),15.6,a.pt(.156,-3.41,.107),58.,28.,.304,False,'Hills')
    print('Upper street pools',len(active),flush=True)
def veneer(w):
    root_cover(w)
    lamplit(w)

