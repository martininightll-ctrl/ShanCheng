"""Geometry for the Hongyadong study. Metric left-handed site frame, +Z up.
Triangles are authored using mathematical cross products, then reversed at UE import.
All packaged resources are built into /Game. Files in this module are editable sources only.
"""
from pathlib import Path
from math import sqrt,sin,cos,pi,radians,atan2,ceil,degrees,floor,hypot
import array, struct, json, random, hashlib, sys, os
import numpy as np
from functools import lru_cache
from collections import defaultdict
root=Path(__file__).resolve().parents[2]
assets=root/'Assets'
stage=assets/'Derived'
stage.mkdir(parents=True,exist_ok=True)
def norm(v):
    q=sqrt(sum(k*k for k in v))
    return (v[0]/q,v[1]/q,v[2]/q) if q>1e-9 else (0.,0.,1.)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def add(a,b):return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def mul(a,m):return (a[0]*m,a[1]*m,a[2]*m)
def mix(a,b,t):return tuple(v+t*(w-v) for v,w in zip(a,b))
def unit(p,q):return norm(sub(q,p))
def smooth(t):
    t=max(0,min(1,t));return t*t*(3-2*t)
def circle(n):
    return [(cos(i*2*pi/n),sin(i*2*pi/n)) for i in range(n+1)]
def clamp(x,a=0,b=255):return max(a,min(b,x))
@lru_cache(maxsize=12000)
def col(c):
    if isinstance(c,str):c=tuple(bytes.fromhex(c.strip('#')))
    return (*c,255) if len(c)==3 else c
def tone(c,f=1.,a=None):
    c=col(c)
    return (clamp(round(c[0]*f)),clamp(round(c[1]*f)),clamp(round(c[2]*f)),clamp(round(c[3] if a is None else a)))
def rel(path):
    p=Path(path)
    if p.is_absolute():p=p.relative_to(root)
    return p.as_posix()
def spec(name,base='',normal='',arm='',size=1.,strength=1.,rough=.6,metal=0.,glow=0.,two=False,kind='surface',**kw):
    return dict(name=name,base=rel(base) if base else '',normal=rel(normal) if normal else '',arm=rel(arm) if arm else '',size=size,strength=strength,rough=rough,metal=metal,glow=glow,two=two,kind=kind,**kw)
def pbr(name,folder,repeat,**kw):
    p=assets/'PolyHaven'/folder
    return spec(name,p/'Diffuse_4k.jpg',p/'nor_dx_4k.jpg',p/'arm_4k.jpg',size=repeat,**kw)
class World:
    def __init__(self,path='hyc'):
        self.src=stage/path
        self.src.mkdir(exist_ok=True,parents=True)
        self.path=path
        self.mats={};self.meshes={};self.groups={};self.lights=[];self.cams=[];self.reroutes=[];self.vfx=[];self.colliders=[]
        self.frozen={};self.keep=set();self.ui=[];self.play={}
        self.defmats()
    def defmats(self):
        for m in (
            spec('Matte',rough=.74),spec('Metal',rough=.33,metal=.81),spec('Film',rough=.15,metal=.48),spec('Bronze',rough=.37,metal=.66),
            spec('Glass',rough=.18,metal=.499,glow=.023),spec('Enamel',rough=.21,metal=.18),spec('Crowd',rough=.73),
            spec('Warm',glow=5.5,rough=.51),spec('Room',glow=2.33,rough=.39),spec('Strip',glow=13.,kind='light',two=True),spec('Pearl',glow=28.,kind='light',two=True),
            spec('Lamps',glow=8.,kind='light',two=True),spec('Bounce',glow=1.15,rough=.67,two=True),spec('Paper',glow=2.63,rough=.68,two=True),
            spec('Print',base='Assets/Derived/Signs.png',kind='sign',glow=.09,rough=.48,two=True),spec('Signs',base='Assets/Derived/Signs.png',kind='sign',glow=3.86,rough=.3,two=True),spec('Panel',rough=.72,two=True),spec('Silk',rough=.68,two=True),
            pbr('Pavement','concrete_pavement_02',1.8,rough=.57,strength=1.6,kind='paving'),
            pbr('Asphalt','clean_asphalt',3.63,rough=.456,strength=1.62,kind='road'),
            pbr('Beam','dark_wood',2.5,rough=.45,strength=3.13),
            pbr('Polished','lacquered_cherry_wood',1.7,rough=.36,strength=2.5),
            pbr('Lacquer','fine_grained_wood',1.6,rough=.4,strength=2.5),
            pbr('TimberLight','dark_wood',2.5,rough=.48,strength=2.38,glow=6.8),
            pbr('StuccoLight','grey_plaster',2.6,rough=.74,strength=2.11,glow=4.12),
            spec('Filament',glow=3.15,rough=.34,two=True),spec('Diffuse',glow=.49,rough=.72,two=True),
            spec('FacadeGlass',rough=.213,metal=.42,glow=.586),
            spec('TileLED',glow=3.71,kind='light',two=True),spec('Trace',glow=2.35,kind='light',two=True),
            pbr('Plaster','grey_plaster',2.6,rough=.75,strength=1.5),
            pbr('Tiles','grey_roof_tiles',2.1,rough=.56,strength=1.6,two=True),
            pbr('Concrete','concrete_wall_004',3.5,rough=.7,strength=1.6),
            pbr('Brick','old_stone_wall',3.,rough=.7,strength=1.4),
            pbr('Cliff','rock_wall_06',4.8,rough=.76,strength=1.37,two=True),
            pbr('Stone','japanese_stone_wall',3.5,rough=.7,strength=1.3),
            pbr('Moss','concrete_moss',3.2,rough=.67,strength=1.4),
            pbr('Facing','concrete_tile_facade',3.2,rough=.5,strength=1.5),
            pbr('Oxide','rusty_metal_02',2.0,rough=.58,metal=.65,strength=1.45),
            pbr('River','concrete_wall_004',7.,rough=.13,kind='river',strength=.7,metal=.3),
            pbr('Scarp','marble_cliff_02',6.5,rough=.7,strength=1.4,two=True),
            pbr('Terrain','forest_ground_05',7.24,rough=.86,kind='terrain',strength=1.482),
            spec('Mist',glow=1.71,two=True,kind='mist'),spec('Spray',glow=1.4,two=True,kind='spray'),spec('Rain',glow=2.74,two=True,kind='rain'),
            pbr('Limestone','concrete_pavement_02',2.43,rough=.54,strength=1.24,kind='paving'),
            pbr('Tunnel','concrete_tile_facade',3.94,rough=.54,strength=3.93),
            pbr('Paint','grey_plaster',1.4,rough=.37,strength=2.86,glow=.073),
            pbr('WeatherSteel','rusty_metal_02',1.73,rough=.35,metal=.61,strength=1.6),
            spec('Leaf',rough=.62,two=True),spec('Fall',rough=.28,glow=.32,kind='fall',two=True)
        ):self.mat(m)
    def mat(self,m):
        self.mats[m['name']]=m; return m['name']
    def mesh(self,name,group='Structures',origin=(0,0,0),nanite=True,collision=False,shadow=True,auto=True,gi=True,tag='',cull=0.):
        if name in self.meshes:raise ValueError('duplicate asset '+name)
        obj=Mesh(self,name,origin)
        self.meshes[name]=obj
        self.groups[name]=dict(name=name,group=group,nanite=nanite,collision=collision,shadow=shadow,gi=gi,instances=[],tag=tag,cull=cull)
        if auto:self.place(name,origin)
        return obj
    def freeze(self,m):
        meta=m.save()
        self.frozen[m.name]=meta
        self.meshes[m.name]=None
    def place(self,mesh,p=(0,0,0),yaw=0,scale=1.,pitch=0.,roll=0.,variant=0):
        name=mesh if isinstance(mesh,str) else mesh.name
        sx,sy,sz=(scale,)*3 if isinstance(scale,(int,float)) else scale
        if min(sx,sy,sz)<=1e-6:raise ValueError(f'Invalid instance scale for {name}')
        self.groups[name]['instances'].append([round(float(v),5) for v in (*p,yaw,pitch,roll,sx,sy,sz,variant)])
    def light(self,p,c,intensity=50,radius=5,aim=None,outer=52,inner=28,source=.06,shadow=False,group='Practical',type='point',size=None):
        self.lights.append(dict(p=list(map(float,p)),c=col(c)[:3],lm=float(intensity),radius=float(radius),aim=list(aim) if aim is not None else [],outer=outer,inner=inner,source=source,shadow=shadow,group=group,type=type if aim is None else 'spot' if type=='point' else type,size=size or []))
    def collide(self,p,dim,yaw=0,pitch=0,roll=0):
        self.colliders.append([round(float(v),5) for v in (*p,*dim,yaw,pitch,roll)])
    def save(self):
        import time
        used=set(self.keep)
        meshes=[]
        for n,o in self.meshes.items():
            g=self.groups[n].copy()
            if not g['instances'] and g['group']!='Motor':continue
            if n in self.frozen:meta=self.frozen[n]
            else:meta=o.save()
            if not meta:continue
            g.update(meta)
            meshes.append(g);used.update(m['name'] for m in meta['slots'])
        for k in used:
            for field in ['base','normal','arm']:
                path=self.mats[k][field]
                if path and not (root/path).is_file():raise FileNotFoundError(path)
        obj=dict(format='SCM3',world=self.path,materials=[self.mats[n] for n in sorted(used)],meshes=meshes,lights=self.lights,cameras=self.cams,traffic=self.reroutes,effects=self.vfx,colliders=self.colliders,play=self.play,ui=self.ui)
        dat=json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'))
        (self.src/'manifest.json').write_text(dat,encoding='utf8')
        stats=dict(unique_meshes=len(meshes),instances=sum(len(m['instances']) for m in meshes),materials=len(used),triangles=sum(m['tris'] for m in meshes),placed_triangles=sum(m['tris']*len(m['instances']) for m in meshes),lights=len(self.lights),collision_boxes=len(self.colliders),sha256=hashlib.sha256(dat.encode()).hexdigest())
        print('scene',self.path,stats,flush=True)
        (self.src/'stats.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
        return obj
VERT=struct.Struct('<8f4B')
class Mesh:
    def __init__(self,world,name,org):
        self.world=world; self.name=name;self.org=org; self.verts=bytearray();self.faces=defaultdict(lambda:array.array('I'));self.count=0
        self.ouv=(org[0]%5,org[2]%5)
    def _v(self,p,n,u,v,rgba):
        o=self.org
        self.verts.extend(VERT.pack(p[0]-o[0],p[1]-o[1],p[2]-o[2],n[0],n[1],n[2],u,v,*rgba))
    def addraw(self,mat,points,normals,uv,colors,triangles):
        o=np.array(self.org,dtype='f4')
        V=np.empty((len(points),9),dtype='<f4')
        V[:,:3]=np.asarray(points,dtype='f4')-o
        V[:,3:6]=normals;V[:,6:8]=uv
        V.view('u1').reshape(len(V),-1)[:,32:36]=colors
        self.verts.extend(V.tobytes())
        self.faces[mat].frombytes((np.array(triangles,dtype='<u4')+self.count).tobytes())
        self.count+=len(V)
    def tri(self,a,b,c,mat,tint,uv=None,front=None,normals=None):
        n=norm(cross(sub(b,a),sub(c,a)))
        reverse=front is not None and dot(n,front)<0
        if reverse:n=mul(n,-1)
        if not uv:uv=((0,0),(1,0),(0,1))
        i=self.count;self.count+=3;rgba=col(tint)
        for k,p in enumerate((a,b,c)):self._v(p,normals[k] if normals else n,*uv[k],rgba)
        self.faces[mat].extend((i,i+2,i+1) if reverse else (i,i+1,i+2))
    def quad(self,a,b,c,d,mat,tint,uv=None,front=None,normals=None,colors=None):
        e1=sub(b,a);e2=sub(d,a);n=norm(cross(e1,e2))
        rev=front is not None and dot(n,front)<0.
        if rev:n=mul(n,-1)
        if uv is None:
            s=1./self.world.mats[mat]['size']
            U=s*sqrt(dot(e1,e1));V=s*sqrt(dot(e2,e2))
            u0=(dot(a,norm(e1))*s)%3;v0=(dot(a,norm(e2))*s)%3
            uv=((u0,v0+V),(u0+U,v0+V),(u0+U,v0),(u0,v0))
        i=self.count;self.count+=4
        rgb=col(tint)
        for k,p in enumerate((a,b,c,d)): self._v(p,normals[k] if normals is not None else n,*uv[k],col(colors[k]) if colors else rgb)
        self.faces[mat].extend((i,i+2,i+1,i,i+3,i+2) if rev else (i,i+1,i+2,i,i+2,i+3))
    def box(self,center,dims,mat,tint,rot=0,axes=None,omit='',bevel=0.):
        if axes is None:
            if rot==0:axes=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
            else:
                cr,sr=cos(radians(rot)),sin(radians(rot));axes=((cr,sr,0),(-sr,cr,0),(0,0,1))
        if bevel>0:return self.bevelbox(center,dims,mat,tint,axes,bevel,omit)
        ha,hb,hc=[mul(axis,sz*.5) for axis,sz in zip(axes,dims)]
        x,y,z=center
        if min(dims)<=.000001: raise ValueError((center,dims))
        def pp(s,t,u):return (x+s*ha[0]+t*hb[0]+u*hc[0],y+s*ha[1]+t*hb[1]+u*hc[1],z+s*ha[2]+t*hb[2]+u*hc[2])
        a,b,c,d,e,f,g,h=pp(-1,-1,-1),pp(1,-1,-1),pp(1,1,-1),pp(-1,1,-1),pp(-1,-1,1),pp(1,-1,1),pp(1,1,1),pp(-1,1,1)
        rgba=col(tint);s=1./self.world.mats[mat]['size']
        for fid,pts,n,iw,ih in [('F',(a,b,f,e),mul(axes[1],-1),0,2),('B',(c,d,h,g),axes[1],0,2),('R',(b,c,g,f),axes[0],1,2),('L',(d,a,e,h),mul(axes[0],-1),1,2),('T',(e,f,g,h),axes[2],0,1),('D',(d,c,b,a),mul(axes[2],-1),0,1)]:
            if fid in omit:continue
            u0=((x if iw==0 else y)*s+z*.213)%2
            v0=(z*s+(x+y)*.179)%2
            U=dims[iw]*s;V=dims[ih]*s
            uv=((u0,v0+V),(u0+U,v0+V),(u0+U,v0),(u0,v0))
            i=self.count;self.count+=4
            for k,p in enumerate(pts):self._v(p,n,*uv[k],rgba)
            self.faces[mat].extend((i,i+1,i+2,i,i+2,i+3))
    def bevelbox(self,p,dims,mat,tint,ax,r,omit=''):
        from itertools import product
        r=min(r,min(dims)*.405);half=[d*.5 for d in dims]
        def pos(sign,i):
            return tuple(p[j]+sum(ax[k][j]*sign[k]*(half[k]-(0 if i==k else r)) for k in range(3)) for j in range(3))
        signs=[(-1,-1),(1,-1),(1,1),(-1,1)]
        for i in range(3):
            u=(i+1)%3;v=(i+2)%3
            for s in (-1,1):
                if ('LFD'[i] if s<0 else 'RBT'[i]) in omit and i!=2:continue
                if i==2 and ('D' if s<0 else 'T') in omit:continue
                pts=[]
                for a,b in signs:
                    sign=[0]*3;sign[i]=s;sign[u]=a;sign[v]=b;pts.append(pos(sign,i))
                self.quad(*pts,mat,tint,front=mul(ax[i],s))
            for a,b in signs:
                P=[]
                for s,edge in [(-1,u),(1,u),(1,v),(-1,v)]:
                    sign=[0]*3;sign[i]=s;sign[u]=a;sign[v]=b;P.append(pos(sign,edge))
                self.quad(*P,mat,tint,front=add(mul(ax[u],a),mul(ax[v],b)))
        for signs in product((-1,1),repeat=3):
            t=[pos(signs,i) for i in range(3)]
            self.tri(*t,mat,tint,front=sub(t[0],p))
    def beam(self,a,b,width,mat,tint,height=None,up=(0.,0.,1.),bevel=0.,omit=''):
        e=sub(b,a);L=sqrt(dot(e,e))
        if L<.0001:return
        ax=norm(e)
        if abs(dot(ax,up))>.998:up=(0.,1.,0.)
        ay=norm(cross(up,ax));az=cross(ax,ay)
        self.box(mix(a,b,.5),(L,width,height or width),mat,tint,axes=(ax,ay,az),bevel=bevel,omit=omit)
    def tube(self,a,b,r,mat,tint,n=10,r2=None,caps=True):
        axis=unit(a,b);L=sqrt(dot(sub(a,b),sub(a,b)))
        if L<.0001:return
        r2=r if r2 is None else r2
        ex=norm(cross((0,1,0) if abs(axis[2])>.94 else (0,0,1),axis))
        ey=cross(axis,ex)
        start=self.count;rgba=col(tint);s=1/self.world.mats[mat]['size']
        front=[];back=[];F=self.faces[mat]
        for i,(c,t) in enumerate(circle(n)):
            d=add(mul(ex,c),mul(ey,t));N=norm(add(d,mul(axis,(r-r2)/L)))
            p=add(a,mul(d,r));q=add(b,mul(d,r2))
            u=s*i/n*2*pi*r
            self._v(p,N,u,s*L,rgba);self._v(q,N,u,0,rgba)
            if caps:front.append(p);back.append(q)
            if i:
                j=start+2*i;F.extend((j-2,j,j+1,j-2,j+1,j-1))
        self.count+=2*(n+1)
        if caps:
            for i in range(1,n-1):
                self.tri(front[0],front[i+1],front[i],mat,tint)
                self.tri(back[0],back[i],back[i+1],mat,tint)
    def orb(self,p,r,mat,tint,n=14,rings=9):
        if isinstance(r,(int,float)):r=(r,r,r)
        rgba=col(tint);circleN=circle(n);start=self.count;F=self.faces[mat]
        for i in range(rings+1):
            t=(i/rings-.5)*pi
            for j,(c,s) in enumerate(circleN):
                d=(cos(t)*c,cos(t)*s,sin(t))
                N=norm(tuple(k/v for k,v in zip(d,r)))
                pos=tuple(x+k*v for x,k,v in zip(p,d,r))
                self._v(pos,N,j/n,1.-i/rings,rgba)
                if i>0 and j>0:
                    a=start+(i-1)*(n+1)+j-1;b=a+1;d0=a+n+1;c0=d0+1
                    if i!=1:F.extend((a,b,c0))
                    if i!=rings:F.extend((a,c0,d0))
        self.count+=(rings+1)*(n+1)
    def save(self):
        if not self.count:return None
        assert len(self.verts)==36*self.count
        slots=[];offset=0
        for name,faces in self.faces.items():
            assert len(faces)%3==0
            if not faces:continue
            slots.append(dict(name=name,first=offset,count=len(faces)//3))
            offset+=len(faces)//3
        filename=self.world.src/(self.name+'.scm')
        with open(filename,'wb') as f:
            f.write(struct.pack('<4sIII',b'SCM3',self.count,offset,len(slots)))
            f.write(self.verts)
            for sl in slots:self.faces[sl['name']].tofile(f)
        return dict(file=rel(filename),verts=self.count,tris=offset,slots=slots,hash=hashlib.sha256(filename.read_bytes()).hexdigest())
