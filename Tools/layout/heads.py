"""Study the LOD0 static head and local synthesis textures from the UE MetaHuman editor preview.
The fitting outputs are project-specific. No cloud rig, actor performance or commercial scan is required."""
from scgeom import *
from scipy.spatial import cKDTree
faces=stage/'Faces'
def read_head(n):
    path=faces/(n+'.scface')
    data=path.read_bytes()
    labels=(faces/(n+'.sections')).read_text(encoding='utf-8-sig').splitlines()
    nsec,=struct.unpack_from('<i',data)
    assert len(labels)==nsec
    pos=4;sections={}
    for label in labels:
        start,N,nf=struct.unpack_from('<3i',data,pos);pos+=12
        v=np.frombuffer(data,'<f4',N*8,pos).reshape(-1,8);pos+=N*32
        t=np.frombuffer(data,'<i4',nf*3,pos).reshape(-1,3);pos+=nf*12
        assert len(v)==N and len(t)==nf
        i,s,c,f,k=label.split(' ',4)
        assert int(s)==start and int(c)==N and int(f)==nf
        sections[int(i)]=(k,v[:,:3]*.01,v[:,3:6].copy(),v[:,6:8].copy(),t.copy())
    assert pos==len(data)
    return sections
def read_groom(n):
    data=(faces/(n+'.scgroom')).read_bytes()
    ng,=struct.unpack_from('<i',data);pos=4;groups=[]
    for i in range(ng):
        ns,npoints=struct.unpack_from('<2i',data,pos);pos+=8
        counts=np.frombuffer(data,'<u2',ns,pos);pos+=ns*2
        pts=np.frombuffer(data,'<f4',3*npoints,pos).reshape(-1,3)*.01;pos+=npoints*12
        assert counts.sum()==npoints
        groups.append((counts,pts))
    assert pos==len(data)
    return groups
def describe(n):
    if (faces/(n+'.scface')).is_file():
        for i,(k,p,d,u,f) in read_head(n).items():
            if not len(p):continue
            rate=np.mean(np.einsum('ij,ij->i',np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]),d[f[:,0]])<0)
            print(i,k,len(p),len(f),p.min(0).round(3),p.max(0).round(3),round(rate,4),u.min(0).round(3),u.max(0).round(3))
    if (faces/(n+'.scgroom')).is_file():
        for c,p in read_groom(n):
            if not len(p):continue
            print(n,len(c),len(p),round(float(np.mean(c)),1),p.min(0).round(3),p.max(0).round(3))
if __name__=='__main__':
    for n in sys.argv[1:]:describe(n)

