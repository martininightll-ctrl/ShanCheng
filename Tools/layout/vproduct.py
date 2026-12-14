"""Orthographic assembly illustration for the global HQ boardroom.
Drawn directly from the actual articulated V01 shell in showroom pose."""
from scgeom import *
@lru_cache(maxsize=1)
def assembly():
    # The exhibition mesh is created by v01.outfit in the authoring step.
    path=stage/'hyc/Vanso_V01.scm'
    if not path.exists():
        import v01
        v01.outfit(World('VLab'))
        path=stage/'VLab/Vanso_V01.scm'
    magic,n,nf,ns=struct.unpack('<4sIII',path.read_bytes()[:16])
    assert magic==b'SCM3'
    buf=np.fromfile(path,dtype='<f4',offset=16,count=9*n).reshape(-1,9)
    tri=np.fromfile(path,dtype='<u4',offset=16+36*n).reshape(-1,3)
    tint=buf[:,8].copy().view('uint8').reshape(-1,4)[:,:3]
    return buf,tri,tint
def project(draw,cx,cy,height,angle,tilt=.0,wire=False):
    buf,tri,tint=assembly()
    a=angle*pi/180.
    b=tilt*pi/180.
    axis=np.array([cos(a)*cos(b),sin(a)*cos(b),sin(b)])
    right=np.array([sin(a),-cos(a),0.])
    down=np.cross(axis,right)
    x=buf[:,:3].astype('f8').copy()
    x[:,2]-=.908
    pix=np.array([cx,cy])[None,:]+height/1.816*(x@np.stack([right,down]).T)
    light=np.array([.28,-.81,.83])
    light/=np.linalg.norm(light)
    normal=buf[:,3:6].astype('f8')
    vis=normal@axis
    lum=normal@light
    order=(x@axis)[tri].mean(1).argsort()
    area=pix[tri[:,1]]-pix[tri[:,0]]
    vert=pix[tri[:,2]]-pix[tri[:,0]]
    good=(vis[tri].mean(1)>-.013)&(abs(area[:,0]*vert[:,1]-vert[:,0]*area[:,1])>.043)
    palette=np.tile(np.array([83.,170.,186.]),(len(buf),1))
    palette[tint.sum(1)>500]=np.array([244.,242.,225.])
    palette[(tint[:,1].astype(int)-tint[:,0].astype(int))>110]=np.array([48.,255.,217.])
    palette[tint.sum(1)<246]=np.array([30.,52.,68.])
    if wire:palette[:]=np.array([65.,130.,153.])
    color=np.minimum(255,np.round(palette*(.52+.48*lum.clip(0.,1.))[:,None]+(1.-vis.clip(0.,1.))[:,None]**3*[19.,72.,75.])).astype(int)
    rgb=(color[tri].sum(1)//12)*4
    draw('<g stroke-linejoin="round" stroke-width="'+('.54' if wire else '1.21')+'">')
    for k in order[good[order]]:
        (x1,y1),(x2,y2),(x3,y3)=pix[tri[k]]
        c='%02x%02x%02x'%tuple(rgb[k])
        stroke="8bcfd2" if wire else c
        draw(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f} {x3:.1f} {y3:.1f}Z" fill="#{c}" stroke="#{stroke}"/>')
    draw('</g>')
def slides(j,draw,rect,line,dot,typeout):
    pale='f1f1e2';aqua='83f4db';orange='ffaa67';muted='74a6b4'
    rect(0,0,2048,1024,'0b1b26')
    for x in range(40,2040,43):line(x,123,x,864,.91,'153342')
    for y in range(123,882,43):line(40,y,2010,y,.91,'153342')
    if j==6:
        typeout(82,36,59,'Vanso',pale)
        typeout(346,48,36,'ROBOTICS    /    PRODUCT DESIGN',aqua)
        typeout(1625,47,37,'V01   /   28F',muted)
        line(82,128,1966,128,2.,'407787')
        typeout(68,202,249,'V 01',pale)
        typeout(92,513,63,'通用服务机器人',aqua)
        typeout(95,678,34,'环境感知    /    空间音频    /    运动控制',muted)
        rect(94,790,81,6,orange)
        typeout(92,895,37,'Vanso Research     /     Chongqing',pale)
        for x in [1183,1714]:
            draw(f'<ellipse cx="{x}" cy="869" rx="153" ry="23" fill="#184654" stroke="#3b737e" stroke-width="3"/>')
        project(draw,1184,515,706,30.,5.)
        project(draw,1714,515,706,-144.,4.,True)
        for x in [933,1451,1967]:
            line(x,174,x,866,1.34,'497284')
            for y in range(174,869,18):line(x-7,y,x+7,y,1.2,'62869b')
        typeout(1070,912,30,'01   /   SHELL',aqua)
        typeout(1581,912,30,'02   /   MESH',aqua)
    elif j==3:
        typeout(85,46,55,'Vanso',pale)
        typeout(1301,61,38,'GLOBAL OPERATIONS',aqua)
        line(85,144,1963,144,2.,'406171')
        typeout(78,195,104,'CHONGQING',pale)
        typeout(94,392,48,'HQ     /     28F',orange)
        for k,(t,l) in enumerate([('01','ROBOTICS'),('02','VISION'),('03','SPATIAL AUDIO')]):
            y=562+118*k
            typeout(96,y,49,t,muted)
            typeout(237,y,48,l,aqua if k==0 else pale)
            line(97,y+82,853,y+82,1.6,'385864')
        for k in range(17):
            b=k*pi/17.
            draw(f'<ellipse cx="1482" cy="559" rx="{330*abs(cos(b)):.1f}" ry="330" fill="none" stroke="#4a9195" stroke-width="2" transform="rotate(-21 1482 559)"/>')
        for k in range(1,17):
            b=k*pi/17.
            draw(f'<ellipse cx="1482" cy="{559+330*cos(b):.1f}" rx="{330*sin(b):.1f}" ry="{47*sin(b):.1f}" fill="none" stroke="#3d9396" stroke-width="2" transform="rotate(-21 1482 559)"/>')
        for x,y in [(1343,367),(1729,472),(1286,742),(1548,798),(1193,551),(1592,320),(1721,657),(1382,561)]:
            draw(f'<path d="M1488 474 Q{.5*x+716} {y-147} {x} {y}" fill="none" stroke="#a6f2df" stroke-width="3"/>')
            dot(x,y,10,aqua)
        dot(1488,474,19,orange)

