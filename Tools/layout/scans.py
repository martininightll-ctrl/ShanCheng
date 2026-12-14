"""Read licensed glTF 2.0 sources without baking away their authored UVs, texture channels or normals."""
from scgeom import *
from scipy.spatial.transform import Rotation
from urllib.parse import unquote
import re
def legal(s):return re.sub('[^a-zA-Z0-9_]+','_',s).strip('_')
human_ids=['young-man-in-leather-jacket','realistic-young-asian-man','chinese-man-in-casual-clothes','korean-man-in-casual-clothes','man-in-winter-coat',
 'woman-in-raincoat','woman-in-casual-clothes','realistic-young-woman','woman-with-shopping-bags','walking-pedestrian-man','walking-pedestrian-woman','woman-in-winter-coat','young-woman-in-white-t-shirt']
human_heights=[1.779,1.764,1.71,1.748,1.804,1.69,1.632,1.704,1.601,1.766,1.665,1.659,1.69]
car_ids=['electric-taxi-car','realistic-modern-car','yellow-sedan-car','red-sedan-car','blue-minivan','black-sedan-car','beige-sedan-car','white-coupe-suv','white-electric-car','silver-sedan-car']
car_lengths=[4.41,4.646,4.224,4.511,4.62,4.895,4.71,4.645,4.55,4.737]
human_ids.extend(['elderly-asian-man','elderly-asian-woman','businessman-with-briefcase','businesswoman-character','chinese-woman-in-casual-clothes','female-chef-character','chef-in-white-uniform','delivery-driver-character','chinese-man-in-tang-suit'])
human_heights.extend([1.66,1.551,1.765,1.664,1.636,1.695,1.806,1.78,1.725])
cycles=['delivery-rider-on-scooter','delivery-motorcycle-with-box','modern-commuter-scooter','black-moped']
# Geometry vocabulary designed so that scattered models can be recompiled independently
props={'tea':'chinese_tea_table','seat':'chinese_stool','woodchair':'chinese_armchair','fold':'folding_wooden_stool','plastic':'plastic_monobloc_chair_01','trestle':'painted_wooden_table',
    'lychee':'food_lychee_01','pomegranate':'food_pomegranate_01','pear':'food_pears_asian_01',
    'bin':'metal_trash_can','binbag':'trashbag','crate':'plastic_crate_01','box':'cardboard_box_01','basket':'wooden_crate_02',
    'plant':'potted_plant_02','green':'potted_plant_04','pot':'ceramic_pot','urn':'brass_pot_02','cook':'pot_enamel_01','bucket':'wooden_bucket_01',
    'ladder':'wooden_ladder_02','broom':'wooden_broom','cablebox':'power_box_01','utility':'utility_box_01',
    'flowerbox':'planter_box_01','flowers':'planter_box_02','lamp':'wooden_lantern_01','parkbench':'painted_wooden_bench',
    'tree':'tree_small_02','plane':'island_tree_01','fiddle':'island_tree_02','cliff':'rock_face_01',
    'hedge':'shrub_01','bush':'shrub_02','tuft':'shrub_03','trail':'shrub_04','rock':'rock_moss_set_01'}

class Source:
    def __init__(self,path):
        self.path=Path(path)
        self.name=self.path.stem
        self.vars={}
        self.buffers=[]
        if self.path.suffix=='.glb':
            data=self.path.read_bytes()
            magic,version,total=struct.unpack_from('<4sII',data)
            assert magic==b'glTF' and version==2 and total==len(data)
            p=12
            while p<total:
                n,t=struct.unpack_from('<I4s',data,p);p+=8
                if t==b'JSON':self.g=json.loads(data[p:p+n])
                elif t==b'BIN\0':self.buffers.append(data[p:p+n])
                p+=n
        else:
            self.g=json.loads(self.path.read_bytes())
            for b in self.g['buffers']:
                self.buffers.append((self.path.parent/unquote(b['uri'])).read_bytes())
    def view(self,idx):
        v=self.g['bufferViews'][idx];p=v.get('byteOffset',0)
        return memoryview(self.buffers[v.get('buffer',0)])[p:p+v['byteLength']]
    def acc(self,idx):
        a=self.g['accessors'][idx];v=self.g['bufferViews'][a['bufferView']]
        dt=np.dtype({5120:'i1',5121:'u1',5122:'<i2',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']])
        dim={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
        stride=v.get('byteStride',dim*dt.itemsize)
        result=np.ndarray((a['count'],dim),dtype=dt,buffer=self.view(a['bufferView']),offset=a.get('byteOffset',0),strides=(stride,dt.itemsize))
        if a.get('normalized',False) and np.issubdtype(dt,np.integer):result=result.astype('f4')/np.iinfo(dt).max
        return result
    def image(self,tex):
        if not tex:return ''
        idx=tex['index']
        if idx in self.vars:return self.vars[idx]
        image=self.g['images'][self.g['textures'][idx]['source']]
        if 'uri' in image:
            path=self.path.parent/unquote(image['uri'])
            if not path.is_file():raise FileNotFoundError(path)
        else:
            data=self.view(image['bufferView'])
            if bytes(data[:3])==b'\xff\xd8\xff':ext='jpg'
            elif bytes(data[:4])==b'\x89PNG':ext='png'
            else:raise ValueError('Unknown native texture format '+str(image['mimeType']))
            folder=stage/'Embedded'/self.name
            folder.mkdir(parents=True,exist_ok=True)
            path=folder/(str(idx)+'_'+legal(image.get('name','map'))+'.'+ext)
            if not path.exists() or path.stat().st_size!=len(data):path.write_bytes(data)
        self.vars[idx]=path
        return path
    def shading(self,w,name,index,kind):
        src=self.g['materials'][index]
        pbr=src.get('pbrMetallicRoughness',{})
        C=self.image(pbr.get('baseColorTexture'));N=self.image(src.get('normalTexture'));A=self.image(pbr.get('metallicRoughnessTexture'))
        if not A:A=self.image(src.get('occlusionTexture'))
        alpha=src.get('alphaMode') in ('MASK','BLEND')
        two=src.get('doubleSided',False)
        metallic=pbr.get('metallicFactor',1.) if not A else 0.
        rough=pbr.get('roughnessFactor',.6) if not A else .61
        colf=pbr.get('baseColorFactor',[1.,1.,1.,1.])
        glow=.0
        strength=1.08
        if kind=='car':
            metallic=.26;rough=.18;strength=.93
        elif kind=='person':
            rough=.72;strength=1.14
        elif alpha:strength=1.32
        mat=w.mat(spec(legal(name)+'_M'+str(index),C,N,A,strength=strength,rough=rough,metal=metallic,glow=glow,two=two or alpha,kind=kind,gl=True,mask=alpha))
        return mat,np.array([int(255*(max(0.,min(1.,v))**(1./2.2))) for v in colf[:3]]+[255],dtype='u1')
    def pieces(self,subnode=None):
        for nodeidx,node in enumerate(self.g['nodes']):
            if 'mesh' not in node:continue
            if subnode is not None and subnode!=nodeidx:continue
            if 'matrix' in node:M=np.array(node['matrix'],dtype='f4').reshape((4,4)).T.copy()
            else:
                M=np.eye(4,dtype='f4')
                if 'rotation' in node:M[:3,:3]=Rotation.from_quat(node['rotation']).as_matrix()
                if 'scale' in node:M[:3,:3]=M[:3,:3]@np.diag(node['scale'])
                if 'translation' in node:M[:3,3]=node['translation']
            if subnode is not None:M[:3,3]=0.
            # +Z forward, +Y upward glTF to UE X forward, Y right, Z upward
            M=np.array([[0,0,1,0],[-1,0,0,0],[0,1,0,0],[0,0,0,1]],dtype='f4')@M
            for prim in self.g['meshes'][node['mesh']]['primitives']:
                assert prim.get('mode',4)==4
                a=prim['attributes'];mat=prim.get('material',0)
                xyz=self.acc(a['POSITION'])@M[:3,:3].T+M[:3,3]
                normal=self.acc(a['NORMAL'])@np.linalg.inv(M[:3,:3])
                normal/=np.maximum(1.e-8,np.linalg.norm(normal,axis=1,keepdims=True))
                uv=self.acc(a['TEXCOORD_0']) if 'TEXCOORD_0' in a else np.zeros((len(normal),2),dtype='f4')
                faces=self.acc(prim['indices']).reshape(-1,3)
                if np.linalg.det(M[:3,:3])<0:faces=faces[:,[0,2,1]]
                yield mat,xyz,normal,uv,faces

def bounds(parts):
    a=np.array([p[1].min(0) for p in parts]);b=np.array([p[1].max(0) for p in parts])
    return a.min(0),b.max(0)
def assignmodel(w,source,name,group,kind='prop',sub=None,size=None,dim=2,**opts):
    m=w.mesh(name,group,auto=False,**opts)
    parts=list(source.pieces(sub))
    lo,hi=bounds(parts)
    scale=(size/float(hi[dim]-lo[dim])) if size else 1.
    origin=(lo+hi)*.5
    origin[2]=lo[2]
    if name in ('plane','fiddle','tree'):
        # Use the true root position rather than the crown centre for contact alignment
        origin[:2]=0.
    for index,p,n,uv,tri in parts:
        mat,c=source.shading(w,name,index,kind)
        xyz=(p-origin)*scale
        colors=np.broadcast_to(c,(len(n),4)).copy()
        dotnorm=np.einsum('ij,ij->i',np.cross(p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]),n[tri[:,0]])
        if np.sum(dotnorm>0)<np.sum(dotnorm<0):raise ValueError('Winding '+name)
        m.addraw(mat,xyz,n,uv,colors,tri)
    dims=(hi-lo)*scale
    return m,dims
def person(w,i,tag='',fixed=False):
    src=Source(assets/'Mint/Crowd'/(human_ids[i]+'.glb'))
    return assignmodel(w,src,'Person%02d'%i,'People','person',size=human_heights[i],dim=2,tag=tag,cull=144. if not fixed else 320.,nanite=True,gi=False)
def car(w,i,dynamic=True):
    src=Source(assets/'Mint/Vehicles'/(car_ids[i]+'.glb'))
    return assignmodel(w,src,('Flow' if dynamic else 'Park')+'%02d'%i,'Vehicles','car',size=car_lengths[i],dim=0,tag='Vehicle_%02d'%i if dynamic else '',cull=1005.,nanite=True,gi=not dynamic)
def scale_report(w,rows):
    data={}
    for name,h in rows.items():
        meta=w.frozen.get(name)
        data[name]=dict(bounds_metres=h.round(3).tolist(),triangle_count=meta['tris'] if meta else 0)
    (w.src/'bounds.json').write_text(json.dumps(data,indent=1),encoding='utf8')
def diagnostics(which):
    w=World('stock'+which)
    rows={}
    if which=='people':
        for i in range(len(human_ids)):
            m,sz=person(w,i);rows[m.name]=sz
            x=-4.85*(i//5);y=-1.027*(i%5-2)
            w.place(m,(x,y,0))
            w.freeze(m)
        for i in range(3):
            x=-4.85*i
            w.cams.append(dict(id='P'+str(i),loc=[x+3.78,0,1.19],aim=[x,0.,.946],hfov=70.,roll=0))
        w.cams+=[dict(id='Profile',loc=[.395,-2.98,1.103],aim=[.0,-2.036,1.05],hfov=80),dict(id='Back',loc=[-2.61,1.553,1.303],aim=[0.,1.527,1.015],hfov=57)]
    if which=='cars':
        for i in range(len(car_ids)):
            m,sz=car(w,i)
            rows[m.name]=sz
            x=-15.*(i//5);y=-2.693*(i%5-2)
            w.place(m,(x,y,0),yaw=13.)
            w.freeze(m)
        for i in range(2):
            x=-15.*i
            w.cams.append(dict(id='V'+str(i),loc=[x+9.43,1.55,3.092],aim=[x,0.,.844],hfov=86.,roll=0))
    scale_report(w,rows)
    w.save()
if __name__=='__main__':
    diagnostics('people')
    diagnostics('cars')

