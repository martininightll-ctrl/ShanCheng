"""Engineering view. Local mesh and camera inspection only. Never used for recording or delivery."""
from scgeom import *
import moderngl as gl
from PIL import Image
from math import tan
from time import time

def matrix(yaw=0,pitch=0,roll=0):
    a,b,c=map(radians,(yaw,pitch,roll))
    ca,sa,cb,sb,cc,sc=cos(a),sin(a),cos(b),sin(b),cos(c),sin(c)
    return np.array([[ca*cb,ca*sb*sc-sa*cc,-(ca*sb*cc+sa*sc)],
        [sa*cb,sa*sb*sc+ca*cc,ca*sc-sa*sb*cc],[sb,-cb*sc,cb*cc]])
def VP(camera,ar):
    p=np.asarray(camera['loc'])
    d=np.asarray(camera['aim'])-p
    rot=matrix(degrees(atan2(d[1],d[0])),degrees(atan2(d[2],hypot(d[0],d[1]))),camera.get('roll',0))
    view=np.eye(4)
    view[:3,:3]=rot.T[[1,2,0]]
    view[:3,3]=-view[:3,:3]@p
    a=1./tan(radians(camera['hfov'])/2)
    P=np.zeros((4,4));n=.09;f=3500.
    P[0,0]=a;P[1,1]=a*ar;P[2,2]=(f+n)/(f-n);P[2,3]=-2.*f*n/(f-n);P[3,2]=1.
    return P@view
def camera_project(cam,points,w,h):
    p=np.c_[np.array(points),np.ones(len(points))]
    s=p@VP(cam,w/h).T
    return (s[:,:2]/s[:,3:4]*[.5,-.5]+[.5,.5])*[w,h]

vs="""#version 330
uniform mat4 vp;
in vec3 v,n;
in vec2 uv;
in vec4 color;
in vec4 m0,m1,m2;
out vec3 N,P;
out vec2 tx;
out vec4 C;
void main(){
    mat4 model=transpose(mat4(m0,m1,m2,vec4(0,0,0,1)));
    vec4 pos=model*vec4(v,1);
    P=pos.xyz;
    N=normalize(mat3(model)*n);
    tx=uv;
    C=color;
    gl_Position=vp*pos;
}
"""
fs="""#version 330
uniform vec3 eye;
uniform float glow,strength,night,useTex,river,woven;
uniform sampler2D dtex;
in vec3 N,P;
in vec2 tx;
in vec4 C;
out vec4 result;
void main(){
    vec3 n=normalize(N);
    vec3 V=normalize(eye-P);
    vec4 al=vec4(1);
    if(useTex>.5){al=texture(dtex,tx);if(al.a<.35)discard;}
    vec3 base=pow(al.rgb*C.rgb,vec3(2.2))*strength;
    if(woven>.5 && C.a<.998)base=mix(pow(clamp((C.rgb-C.a)/max(.001,1.-C.a),0.,1.),vec3(2.2)),pow(al.rgb,vec3(2.2)),C.a)*strength;
    vec3 key=normalize(vec3(-.58,-.71,.47));
    float d=length(P-eye);
    vec3 dir=mix(vec3(.32,.40,.48),vec3(.077,.117,.186),night);
    vec3 lit=base*(dir*(n.z*.4+.6)+mix(vec3(.97,.82,.65),vec3(.115,.12,.132),night)*max(dot(n,key),0.));
    float edge=pow(1.-abs(dot(n,V)),4.);
    vec3 amb=vec3(.12,.18,.21)*mix(.38,.055,night);
    lit+=amb*(edge*.56+.15);
    if(river>.5)lit=vec3(.011,.022,.032);
    lit+=pow(al.rgb*C.rgb,vec3(2.2))*glow*C.a;
    float f=1.-exp(-.00076*max(d-50.,0.));
    vec3 hz=mix(vec3(.42,.56,.65),vec3(.024,.037,.058),night);
    lit=mix(lit,hz,f);
    lit=max(lit,vec3(0));
    vec3 a=lit*1.25;
    if(night>.5)a=lit*.80;
    a=clamp((a*(2.51*a+0.03))/(a*(2.43*a+.59)+.14),0.,1.);
    result=vec4(pow(a,vec3(1./2.2)),1);
}
"""
class Inspection:
    def __init__(self,path,w=1300,h=734,night=False,with_textures=False,filters=None):
        self.ctx=c=gl.create_standalone_context()
        self.prg=c.program(vertex_shader=vs,fragment_shader=fs)
        self.w,self.h=w,h;self.night=night
        self.screen=c.simple_framebuffer((w,h),components=3,samples=4)
        self.resolved=c.simple_framebuffer((w,h),components=3)
        self.man=json.loads((stage/path/'manifest.json').read_text(encoding='utf8'))
        self.mats={m['name']:m for m in self.man['materials']};self.tex={}
        self.drawlist=[]
        self.blank=c.texture((1,1),4,bytes([255]*4))
        self.with_textures=with_textures
        self.load(filters)
    def load(self,filters=None):
        ctx=self.ctx
        for m in self.man['meshes']:
            if not m['instances']:continue
            if filters and not any(t in m['group'] for t in filters):continue
            with (root/m['file']).open('rb') as f:
                header,nv,nf,ns=struct.unpack('<4sIII',f.read(16))
                assert header==b'SCM3'
                vbo=ctx.buffer(f.read(nv*36))
                ibo=ctx.buffer(f.read(nf*12))
            transforms=[]
            for inst in m['instances']:
                x,y,z,yaw,pit,rl,sx,sy,sz,var=inst
                T=np.column_stack([matrix(yaw,pit,rl)@np.diag([sx,sy,sz]),[x,y,z]])
                transforms.append(T)
            mbo=ctx.buffer(np.array(transforms,dtype='f4').tobytes())
            vao=ctx.vertex_array(self.prg,[(vbo,'3f 3f 2f 4f1','v','n','uv','color'),(mbo,'4f 4f 4f /i','m0','m1','m2')],index_buffer=ibo,index_element_size=4)
            for s in m['slots']:
                self.drawlist.append((s['name'],vao,s,len(transforms)))
    def texture(self,path):
        if path in self.tex:return self.tex[path]
        with Image.open(root/path) as im:
            if im.width>1024 and 'Signs' not in path:im.draft('RGB',(768,768))
            if im.mode not in ('RGB','RGBA'):im=im.convert('RGBA')
            tex=self.ctx.texture(im.size,len(im.getbands()),im.tobytes())
            tex.build_mipmaps()
            self.tex[path]=tex
            return tex
    def view(self,camera,save=None):
        c=self.ctx;p=self.prg;w,h=self.w,self.h
        self.screen.use()
        c.enable(gl.DEPTH_TEST)
        c.disable(gl.CULL_FACE)
        bg=(.054,.09,.145) if self.night else (.54,.65,.75)
        c.clear(*bg,1,depth=1.)
        p['vp'].write(VP(camera,w/h).T.astype('f4').tobytes());p['eye'].value=camera['loc'];p['night'].value=int(self.night)
        p['dtex'].value=0
        self.blank.use(0)
        for name,vao,s,num in self.drawlist:
            m=self.mats[name]
            p['glow'].value=m['glow']
            p['strength'].value=m['strength'] if self.with_textures else 1.
            p['river'].value=float(m['kind']=='river')
            p['woven'].value=float(m['kind']=='woven')
            ok=(self.with_textures or m['kind']=='sign') and bool(m['base'])
            p['useTex'].value=int(ok)
            if ok:self.texture(m['base']).use(0)
            vao.render(mode=gl.TRIANGLES,vertices=s['count']*3,first=s['first']*3,instances=num)
        c.copy_framebuffer(self.resolved,self.screen)
        if save:
            dat=self.resolved.read(components=3,alignment=1)
            im=Image.frombytes('RGB',(w,h),dat,'raw','RGB',0,-1)
            im.save(root/'Cache'/('geometry_only_'+save+'.jpg'),quality=94,subsampling=0)
    def close(self):self.ctx.release()
if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('scene')
    ap.add_argument('cams',nargs='*')
    ap.add_argument('--width',type=int,default=1110)
    ap.add_argument('--height',type=int,default=624)
    ap.add_argument('--night',action='store_true')
    ap.add_argument('--tex',action='store_true')
    ap.add_argument('--only')
    a=ap.parse_args()
    sim=Inspection(a.scene,a.width,a.height,a.night,a.tex,a.only.split(',') if a.only else None)
    for camera in sim.man['cameras']:
        if a.cams and camera['id'] not in a.cams:continue
        sim.view(camera,a.scene+'_'+camera['id'])
    sim.close()
