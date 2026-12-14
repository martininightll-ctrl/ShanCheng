"""Character wardrobe for the street festival and office. Convert the provided
Blender assets using measured bind poses, authored corner normals and source
material graphs. Build a padded, angle-continuous colour atlas per performer.
Derived files stay under the project root. The input library stays read-only.
"""
from airwave import (idx, names, basis, J, key, col, stage, root, World, np,
    unitvec, spec, sparse4, linearmap, basex, norm_body, ease, partition,
    json, hashlib, rel, S)
from PIL import Image
from pathlib import Path
from collections import defaultdict
from dataclasses import dataclass
from levels import reduce_indices
import sys
from scipy.ndimage import distance_transform_edt

# Metres up to the crown, accounting for some of the costumes' elevated hats.
heights={1:1.806,2:1.798,3:1.808,4:1.696,5:1.797,6:1.652,7:1.84,8:1.698,9:1.807,
 10:1.884,13:1.78,14:1.797,16:1.841,17:1.662,19:1.987,20:1.803,
 21:1.679,22:1.663,25:1.576,26:1.624,27:1.679,
 29:1.678,30:1.846,31:1.703,32:1.659,33:1.844,36:1.644,37:1.705,38:1.632,39:1.747,40:1.733}
leads=(36,38,40,32,31,29)
guests=(21,22,25,26,27,37,39,2,3,4,8,9,17,20,6,30,14,10,19)
cache=stage/'YCCast'
def colour_map(mat):
    for node in mat['nodes']:
        if node['key']!='BSDF_PRINCIPLED':continue
        inputs=node.get('links',{})
        if 'Base Color' in inputs:
            img=next((n.get('img')for n in mat['nodes']if n['name']==inputs['Base Color'][0]),None)
            if img:return img
    return next((k for k in mat['imgs']if ('_basecolor' in k.lower() or 'albedo' in k.lower() or 'diffuse' in k.lower())),mat['imgs'][0] if mat['imgs'] else None)
def linear(mat):
    rgb=next((n['Base Color'] for n in mat['nodes'] if 'Base Color' in n),mat['color'])
    return tuple(np.rint(np.clip(rgb[:3],0,1)**(1./2.2)*255.).astype(int))
def local_tiles(uv):
    # Translate complete triangles to one repeat, preserving all internal gradients.
    c=uv.mean(axis=1,keepdims=True)
    d=uv-np.floor(c)
    lo=d.min(1,keepdims=True);hi=d.max(1,keepdims=True)
    far=(hi>1.124)|(lo<-.124)
    d=np.where(far,d-np.rint((lo+hi)*.5-.5),d)
    return d
class Atlas:
    def __init__(self,outfit,r):
        self.folder=outfit.folder
        self.surfaces=outfit.c['materials']
        self.filename=self.folder/(('RainPost_NoHat_' if outfit.i==36 else 'Ensemble')+'%d.png'%r)
        self.wh=r
        self.res={}
        self.regions={}
        self.rating=defaultdict(float)
        self.limits={}
        self.cutout=False
        for name,mat in self.surfaces.items():
            k=colour_map(mat)
            pic=outfit.c['images'].get(k,{}).get('file')
            self.res[name]=pic or linear(mat)
    def reserve(self,name,uv,area,prior):
        if not len(uv):return
        ref=self.res[name]
        uv=uv.reshape(-1,2)
        v=uv.min(0);u=uv.max(0)
        if ref in self.limits:
            low,high=self.limits[ref]
            v=np.minimum(v,low);u=np.maximum(u,high)
        # Extra repetitions are handled by tiling, with slight overscan for bilinear sampling.
        self.limits[ref]=(v,u)
        self.rating[ref]+=max(.000001,float(area))*prior
    def splits(self,order,box):
        x,y,s,t=box
        if len(order)==1:
            self.regions[order[0][0]]=box
            return
        total=sum(v for k,v in order)
        a=min(range(1,len(order)),key=lambda j:abs(sum(v for k,v in order[:j])-total*.5))
        f=sum(v for k,v in order[:a])/total
        if s>=t:
            L=round(s*f)
            self.splits(order[:a],(x,y,L,t))
            self.splits(order[a:],(x+L,y,s-L,t))
        else:
            L=round(t*f)
            self.splits(order[:a],(x,y,s,L))
            self.splits(order[a:],(x,y+L,s,t-L))
    def build(self):
        sizes=[]
        for k,rating in self.rating.items():
            low,high=self.limits[k]
            span=np.maximum(high-low,.002)
            area=float(np.prod(span))
            grade=(.003 if not isinstance(k,str) else max(.012,min(3.11,rating)**.72*max(area,.13)**.21))
            sizes.append((k,grade))
        self.splits(sorted(sizes,key=lambda item:-item[1]),(0,0,self.wh,self.wh))
        data=Image.new('RGBA',(self.wh,self.wh),(0,0,0,255))
        self.maps={}
        for ref,(x,y,a,b) in self.regions.items():
            low,high=self.limits[ref]
            if not isinstance(ref,str):
                data.paste((*ref,255),(x,y,x+a,y+b))
                self.maps[ref]=(np.zeros(2),np.array([x+a/2,y+b/2])/self.wh)
                continue
            span=np.maximum(high-low,.003)
            margin=max(2,min(8,min(a,b)//6))
            scale=np.array([(a-2*margin)/span[0],(b-2*margin)/span[1]])
            self.maps[ref]=(scale/self.wh,([x+margin,y+margin]-low*scale)/self.wh)
            with Image.open(self.folder/ref) as img:
                w,h=img.size
                img=img.convert('RGBA')
                # Compose a small tile sheet; crop before rescaling to keep faces sharp.
                start=low-margin/scale
                finish=low+([a-margin,b-margin]/scale)
                bw,bh=np.maximum(1,np.ceil(finish)-np.floor(start)).astype(int)
                if bw*bh*w*h>11000000:
                    ratio=np.sqrt(10900000./(bw*bh*w*h))
                    w=max(4,round(w*ratio));h=max(4,round(h*ratio))
                    img=img.resize((w,h),Image.Resampling.LANCZOS)
                if bw*bh>1:
                    tiled=Image.new('RGBA',(w*bw,h*bh))
                    for j in range(bh):
                        for i in range(bw):tiled.paste(img,(i*w,j*h))
                    img=tiled
                origin=np.floor(start)
                rect=np.r_[(start-origin)*[w,h],(finish-origin)*[w,h]]
                rect=np.maximum(0.,np.minimum(rect,[0.+w*bw,h*bh,w*bw,h*bh]))
                panel=img.resize((a,b),Image.Resampling.LANCZOS,box=tuple(rect))
                if panel.getextrema()[-1][0]<90:
                    rgba=np.array(panel);sel=rgba[:,:,3]<65
                    if sel.all():
                        rgba[:,:,3]=255
                    elif sel.any():
                        self.cutout=True
                        # Preserve hidden RGB along cutout borders in lower mips.
                        iy,ix=distance_transform_edt(sel,return_indices=True,return_distances=False)
                        rgba[sel,:3]=rgba[iy[sel],ix[sel],:3]
                    panel=Image.fromarray(rgba)
                data.paste(panel,(x,y))
        if not self.cutout:data=data.convert('RGB')
        data.save(self.filename,compress_level=2)
    def map(self,label,points):
        m,c=self.maps[self.res[label]]
        return points*m+c

class Wardrobe:
    def __init__(self,i):
        self.i=i
        self.folder=cache/('%02d'%i)
        self.c=json.loads((self.folder/'model.json').read_bytes())
        self.bones=self.c['bones']
        self.mapping={j:key(b['name']) for j,b in enumerate(self.bones) if b['deform']}
        assert len(self.mapping)==65
        self.lookup=np.array([idx[self.mapping.get(j,'pelvis')] for j in range(len(self.bones))])
        self.src={}
        for j,v in self.mapping.items():self.src.setdefault(v,basis(self.bones[j]['p']))
        s=self.src
        self.h=s['head'][2]
        self.a=s['pelvis'][2]
        self.r=1.596/self.h
        self.foot=s['foot_l'][2]
        self.ranges={}
        self.centres={}
        self.signs=[]
        self.verts=[]
        self.atlas=Atlas(self,4096 if i in leads else 2048)
    def weight(self,k,w):
        out=np.zeros((len(k),len(names)),float)
        for b in range(4):
            out[np.arange(len(k)),self.lookup[k[:,b]]]+=w[:,b]
        assert out.sum(1).min()>.02
        return out/out.sum(1)[:,None]
    def body(self,p):
        s=self.src;x,y,z=p.T
        r=self.r;h=self.h;mid=self.a
        sz0=np.array([s[n][2] for n in ['pelvis','spine_03','spine_05','neck_01','head']])
        end=np.interp(sz0[-2],(sz0[-3],sz0[-1]),(1.408,1.598))
        vz=np.interp(z,[-.06,0.,*sz0,h+.64],[-.06*r,0.,.953,1.141,1.408,end,1.598,1.598+.64*r])
        # Crouched characters and wide armatures must not shear face surfaces.
        torso=.029-s['pelvis'][1]*r
        nape=-.011-s['neck_01'][1]*r
        chin=.023-s['head'][1]*r
        vy=y*r+np.interp(z,[mid,s['spine_05'][2],h-.065/r,h],[torso,nape,chin,chin])
        return np.c_[x*r,vy,vz]
    def bind(self,p,w,name,label):
        s=self.src;z=p[:,2];r=self.r
        if self.i==36 and label=='yuyouchai_body_body_02_M':
            # Bare new hairstyle. Recess the hidden cranium above the brow,
            # stopping before the forehead, temple locks and long ears.
            cap=ease(1.451,1.487,z)*ease(.014,.063,np.abs(p[:,0])+.022)
            p=p.copy()
            p[:,0]*=1.-.198*cap
            p[:,1]=.036+(p[:,1]-.036)*(1.-.236*cap)
            p[:,2]-=.0082*cap
            z=p[:,2]
        headpiece=any(k in name for k in ('_headgear','_eye_','_hair'))
        eyes='_eye_' in label or '_eye_' in name
        if headpiece or eyes:
            w[:]=0.
            hair='_hair' in name
            f=ease(self.h-.286/r,self.h-.019/r,z) if hair else np.ones_like(z)
            w[:,idx['head']]=f;w[:,idx['spine_05']]=1.-f
            q=self.body(p)
            if not hair or z.min()>self.h-.18/r:
                q[:]=(p-s['head'])*r+np.array([0.,.023,1.598])
            return q,w
        q=np.zeros_like(p)
        for j,bone in enumerate(names):
            use=w[:,j]>1e-6
            if not use.any():continue
            part=p[use];u=w[use,j,None];a=bone[:-2];lr=bone[-2:]
            if lr not in ('_l','_r'):v=self.body(part)
            elif a in ('upperarm','lowerarm','thigh','calf'):
                k={'upperarm':'lowerarm','lowerarm':'hand','thigh':'calf','calf':'foot'}[a]+lr
                M,c=linearmap(s[bone],s[k],J[bone],J[k])
                D=(s[k]-s[bone])/np.linalg.norm(s[k]-s[bone])
                shape=part+(r-1.)*(part-s[bone]-np.outer((part-s[bone])@D,D))
                v=shape@M.T+c
            elif a=='clavicle':
                v=self.body(part)
                k='upperarm'+lr
                v+=(J[k]-self.body(s[k][None])[0])*.49*ease(.03,.15,abs(part[:,0])*r)[:,None]
            elif a in ('ball','foot'):
                k='foot'+lr
                v=(part-s[k])*[r,r,min(r,1.02)]+J[k]
                v[:,2]+=.001+s[k][2]*min(r,1.02)-J[k][2]
            elif a=='hand':
                R=basex(J,lr)@basex(s,lr).T
                v=(part-s[bone])@R.T*np.clip(r,1.,1.202)+J[bone]
            else:
                a1=bone;a2=bone.replace('_02_','_03_').replace('_01_','_02_')
                if a1==a2:a1=bone.replace('_03_','_02_')
                M,c=linearmap(s[a1],s[a2],J[a1],J[a2])
                v=part@M.T+c
            q[use]+=u*v
        return q,partition(q,w)

    def collect(self):
        for j,part in enumerate(self.c['meshes']):
            if part['hide']:continue
            if self.i==36 and part['name'].endswith('_headgear'):continue
            b=np.load(self.folder/part['file'])
            p=basis(b['p'])
            uv=b['uv'].copy();uv[:,1]=1.-uv[:,1]
            mask=b['m'];corners=b['f'];vertex=b['sv'];normal=basis(b['n'])
            w=self.weight(b['k'],b['w'])
            for a,label in enumerate(part['materials']):
                active=mask==a
                if not active.any():continue
                tri=corners[active][:,[0,2,1]]
                old,gather=np.unique(vertex[tri],return_inverse=True)
                model=part['name']
                q,joints=self.bind(p[old],w[old].copy(),model,label)
                source=gather.ravel()
                u=local_tiles(uv[tri])
                n=normal[tri.ravel()]
                t=u.reshape(-1,2)
                signature=np.c_[source,np.rint(t*1000000.),np.rint(n*(0 if self.i==19 else 512))].astype('i8')
                _,sel,ix=np.unique(signature,axis=0,return_index=True,return_inverse=True)
                f=ix.reshape(-1,3)
                lv=source[sel];Q=q[lv]
                faces=Q[f]
                area=np.linalg.norm(np.cross(faces[:,1]-faces[:,0],faces[:,2]-faces[:,0]),axis=1)
                kp,wp=sparse4(joints[lv])
                region=Q[:,2]>1.544
                eyeball=('_eye_' in label or '_eye_' in model) and Q[:,2].min()>1.46
                profile=('_body' in model or '_body_' in label or 'skin' in label or 'face' in label or 'head_' in label) and region.mean()>.05
                hair='_hair' in model or '_hair_' in label
                if eyeball and (np.abs(Q[:,0])<.102).any():self.signs.append(Q)
                priority=59. if eyeball else 5.43 if profile else 1.66 if hair else .974
                self.atlas.reserve(label,u,area.sum()*.5,priority)
                N=norm_body(Q,f)
                stable=(kp[:,0]==idx['head']) & (wp[:,0]>.954)
                stable|=np.linalg.norm(N,axis=1)<.01
                N[stable]=unitvec(n[sel][stable])
                # Alpha marks the location of glass eyes, face, hair and enamel for the UE master.
                colr=np.full((len(Q),4),255,dtype='u1')
                colr[:,3]=250 if eyeball else 60 if hair else 123 if '_gear_' in label else 7
                if profile and not eyeball:colr[region,3]=196
                if eyeball or profile:
                    # Retain sharp, often less than two millimetres wide, eye contours at talking distance.
                    reduce=1.
                elif self.i in leads:reduce=min(1.,101000/sum(a['nf'] for a in self.c['meshes']))
                else:reduce=min(1.,54200/sum(a['nf'] for a in self.c['meshes']))
                if reduce<.99 and len(f)>240:
                    v=np.ascontiguousarray(np.c_[Q,N,t[sel]],dtype='<f4')
                    f,_=reduce_indices(v,f,int(reduce*len(f)),perm=False,err=.047)
                    take,remap=np.unique(f,return_inverse=True);f=remap.reshape(-1,3)
                else:take=np.arange(len(Q))
                self.verts.append((label,Q[take],N[take],t[sel][take],colr[take],f,kp[take],wp[take]))
        if self.signs:
            Q0=np.concatenate(self.signs)
            zmin,zmax=np.percentile(Q0[:,2],[5,95])
            self.centres=dict(x=float(np.median(abs(Q0[:,0]))),z=float((zmin+zmax)*.5),h=float(zmax-zmin),y=float(np.median(Q0[:,1])))
    def morph(self,q,c,offset):
        x,y,z=q.T
        def save(name,delta):
            k=np.flatnonzero(np.linalg.norm(delta,axis=1)>.000017)
            if not len(k):return
            buf=np.empty((len(k),4),dtype='<f4')
            buf[:,0].view('<u4')[:]=k+offset;buf[:,1:]=delta[k]
            self.ranges.setdefault(name,bytearray()).extend(buf.tobytes())
        if not len(q) or z.max()<1.521:return
        # During speech the sides of the smile move less than the centre of the lower lip.
        ctr=self.centres
        ez=ctr.get('z',1.649)
        ex=ctr.get('x',.032)
        ey=ctr.get('y',.111)
        if not 1.58<ez<1.726:ez=1.647
        if not .017<ex<.056:ex=.032
        front=ease(.017,.055,y)*ease(.074,.049,abs(x))
        skin=front*(c[:,3]!=60)
        strength=.043 if self.i in leads else .051
        mid=ez-strength
        jaw=ease(mid+.012,mid-.008,z)*ease(mid-.051,mid-.021,z)*skin
        save('Jaw',np.c_[x*0.,-.0026*jaw,-.00817*jaw])
        smile=np.exp(-((abs(x)-.015)/.013)**2-((z-mid)/.012)**2)*skin
        save('Smile',np.c_[.00186*smile*np.sign(x),-.0005*smile,.00273*smile])
        if self.i in (3,9,10,19,30):return
        eh=np.clip(ctr.get('h',.018),.011,.032)
        eye=ease(.028,.017,abs(abs(x)-ex))*ease(.024,.010,abs(z-ez))*skin
        save('Blink',np.c_[eye*0.,-.0021*eye,eye*np.clip(-.95*(z-ez)-.0017,-.61*eh,.52*eh)])
    def write(self,w):
        self.collect()
        self.atlas.build()
        m=w.mesh('Rig%02d'%(40+self.i),'Wardrobe',auto=False,nanite=False)
        tag=w.mat(spec('Ensemble_%02d'%self.i,self.atlas.filename,kind='illustration',
           rough=.58,strength=1.162 if self.i>=21 else 1.088,glow=1.,two=True,mask=self.atlas.cutout))
        K=[];W=[]
        for label,q,n,t,c,f,k,b in self.verts:
            uv=self.atlas.map(label,t)
            assert np.isfinite(q).all() and np.isfinite(n).all() and np.isfinite(b).all() and np.isfinite(uv).all()
            self.morph(q,c,m.count)
            m.addraw(tag,q,n,uv,c,f)
            K.append(k);W.append(b)
        m.movement=[];m.openhero=True
        for alias,buf in self.ranges.items():
            path=w.src/(m.name+'_'+alias+'.pose')
            path.write_bytes(buf)
            m.movement.append(dict(key=alias,file=rel(path),count=len(buf)//16,sha=hashlib.sha256(buf).hexdigest()))
        v=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)[:,:3]
        print('Cast',self.i,m.count,len(m.faces[tag])//3,round(float(v[:,2].min()),3),round(float(v[:,2].max()),3),
              'cutout',self.atlas.cutout,'eyes',np.round(list(self.centres.values()),3),flush=True)
        return m,K,W
def outfit(w,style):
    return Wardrobe(style-40).write(w)

def prepare(i):
    from rig import rig_file
    from levels import lods
    from castparty import badge
    w=World('FittingCrew')
    m,K,W=outfit(w,i+40)
    badge(w,m,K,W,i+40)
    ll=lods(w,i+40,m,K,W)
    rig_file(w,i+40,m,K,W)
    w.play['people'][-1].update(expressions=m.movement,lods=ll)
    meta=w.play['people'][-1]
    keys={v['name']:w.mats[v['name']] for v in meta['slots']}
    (w.src/('Cast%02d.json'%i)).write_text(json.dumps(dict(body=meta,mat=keys)),encoding='utf8')
if __name__=='__main__':
    import traceback
    from castparty import selection
    failed=[]
    for i in ([int(v) for v in sys.argv[1:]] or selection):
        try:prepare(i)
        except Exception as exc:
            print('CAST FAILED',i,exc,flush=True)
            traceback.print_exc();failed.append(i)
    assert not failed,failed
