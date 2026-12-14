"""V01. Original Vanso field assistant. Hard-surface shell, articulated hands,
telescoping joints, sprung heel pads, a detachable audio receiver and matrix visor.
Rigged in metres in the measured Manny bind frame (X left, Y forward, Z up).
"""
from rig import idx,J,local
from scgeom import *
from vsign import Frame,logo,mark,prism
from shapely.geometry import Polygon
ivory='e7e6de';pearl='f1eee2';dark='202932';iron='363e45';chrome='9eacb6';gold='c98a56';dash='08dad0';orange='e65a25';navy='123644'
A='V01_Porcelain';B='V01_Rubber';C='V01_Alloy';D='V01_Glass';E='V01_Status'
def matter(w):
    for lab,r,m,p in [(A,.283,.169,0.),(B,.547,.117,0.),(C,.251,.832,0.),(D,.116,.528,0.),(E,.258,.088,3.551)]:
        w.mat(spec(lab,rough=r,metal=m,glow=p,kind='vanso'))
def shell(m,p,stations,ma,c,n=36,q=.77,openends=False):
    # Closed superelliptic sections in XY. Height, depth and forward rake vary by station.
    start=[];z0=stations[0][0];z1=stations[-1][0]
    def pow0(f):return (1. if f>=0 else -1.)*abs(f)**q
    for z,xr,yr,dy in stations:
        start.append([add(p,(xr*pow0(cos(a*2.*pi/n)),dy+yr*pow0(sin(a*2.*pi/n)),z))for a in range(n)])
    P=np.array(start)
    tangent=np.roll(P,-1,axis=1)-np.roll(P,1,axis=1)
    vertical=np.gradient(P,axis=0)
    normal=np.cross(tangent,vertical)
    normal/=np.maximum(.0000001,np.linalg.norm(normal,axis=2,keepdims=True))
    K=len(start)
    for j in range(K-1):
        for i in range(n):
            t=(i+1)%n
            m.quad(start[j][i],start[j][t],start[j+1][t],start[j+1][i],ma,c,
                uv=[(i/n,j/K),((i+1)/n,j/K),((i+1)/n,(j+1)/K),(i/n,(j+1)/K)],
                normals=[normal[j,i],normal[j,t],normal[j+1,t],normal[j+1,i]])
    if not openends:
        for j,sgn in [(0,-1),(-1,1)]:
            h,_,_,dy=stations[j]
            for i in range(n):m.tri(add(p,(0.,dy,h)),start[j][i],start[j][(i+1)%n],ma,c,front=(0.,0.,sgn))
def band(m,p,z,h,r,d,sy,ma,c,n=36):
    shell(m,p,[(z,r*.98,d*.98,sy),(z+h*.16,r,d,sy),(z+h*.84,r,d,sy),(z+h,r*.98,d*.98,sy)],ma,c,n,.77)
def capsule(m,a,b,r,c,ma=A,r2=None,n=18):
    m.tube(a,b,r,ma,c,n,r2)
    m.orb(a,r,ma,c,n,9);m.orb(b,r if r2 is None else r2,ma,c,n,9)
def line(m,pts,r,ma,c,n=10):
    for a,b in zip(pts,pts[1:]):m.tube(a,b,r,ma,c,n)
    for a in pts[1:-1]:m.orb(a,r,ma,c,n,5)
def arc(m,p,r,theta,theta2,gauge,ma,c,n=30,plane='yz'):
    P=[]
    for t in np.linspace(theta,theta2,n+1):
        a=r*cos(t);b=r*sin(t)
        P.append(add(p,(0,a,b) if plane=='yz' else (a,b,0.) if plane=='xy' else (a,0.,b)))
    for a,b in zip(P,P[1:]):m.tube(a,b,gauge,ma,c,8,caps=False)
def outline(m,x,y,h,b,top,dep,ma,c):
    m.box((x,y,h),(b,dep,top),ma,c,bevel=min(top,b,dep)*.291)
def emblem(m,p,h):
    # Detached bronze and turquoise V motif for headphone docks, chest and power pack.
    R=Frame(p,180)
    for j,pts in enumerate([
           [(-.536,.39),(-.271,.39),(-.019,-.109),(-.142,-.377)],
           [(-.083,-.47),(.177,-.47),(.603,.457),(.327,.457)],
           [(-.168,.267),(-.019,-.034),(.127,.267)]]):
        prism(m,R,Polygon([(x*h,y*h)for x,y in pts]),.0032,[C,E,A][j],[gold,dash,orange][j],C,iron)
def eyegrid(m,p,sign):
    # Curved two-axis display. The visor sits proud of the softer face gasket.
    for n in range(5):
        for y in range(13):
            u=(n-2)/2.;v=(y-6)/6.
            if y in (0,12) and abs(n-2)>=1.5:continue
            x=sign*.044+u*.009;z=v*.028
            depth=.1277-.107*(x/.205)**4-.312*z*z
            c='9afff2' if y>=6 else '48e8e8'
            m.box(add(p,(x,depth,z)),(.0041,.0027,.00387),E,c,bevel=.00042)
def face(m,record):
    p=(0.,.024,1.698)
    shell(m,p,[(-.117,.076,.073,.006),(-.113,.102,.088,.008),(-.104,.12,.102,.002),
        (-.083,.139,.111,-.003),(-.047,.145,.113,-.008),(.032,.145,.114,-.011),(.079,.136,.106,-.012),
        (.103,.124,.098,-.012),(.118,.099,.079,-.011),(.125,.071,.056,-.007),(.129,.038,.03,-.004)],A,pearl,48,.73)
    # Chin vent and longitudinal joint between front and back shells.
    for z,r,yr,h in [(-.095,.131,.108,.006),(.086,.137,.106,.007)]:
        band(m,p,z,h,r,yr,-.009,C,'69737b',48)
    m.orb(add(p,(0.,.049,.007)),(.139,.0712,.094),B,'19212a',56,29)
    m.orb(add(p,(0.,.061,.005)),(.129,.0657,.086),D,'0b2430',58,28)
    for s in (-1,1):
        outline(m,.106*s,.128,1.717,.009,.025,.011,C,'d7a264')
        for a,r,b,ma,c in [(.128,.079,.15,C,iron),(.149,.073,.154,E,dash),(.154,.069,.166,A,ivory),
                   (.165,.052,.172,C,'b0afa4'),(.17,.043,.174,B,'33383b'),(.174,.019,.176,C,gold)]:
            m.tube(add(p,(a*s,-.017,0.)),add(p,(b*s,-.017,.0)),r,ma,c,38)
        arc(m,add(p,(s*.176,-.017,0.)),.031,.68,5.29,.0021,E,'8bfff4',31)
        a0=m.count
        eyegrid(m,p,s)
        record('Blink',a0,lambda v:np.c_[v[:,0]*0.,v[:,1]*0.,(1.698-v[:,2])*.956])
        record('Smile',a0,lambda v:np.c_[v[:,0]*0.,v[:,1]*0.,.006-.634*abs(abs(v[:,0])-.044)])
        # Protective jaw sweep.
        line(m,[(.126*s,.05,1.645),(.114*s,.081,1.611),(.073*s,.109,1.599)],.008,A,ivory,12)
    for i in range(11):
        x=(i-5)*.0077;y=.1341
        m.box((x,y,1.641),(.0038,.003,.006),E if abs(i-5)<3 else C,dash if abs(i-5)<3 else iron,bevel=.001)
    # Offset stereo antenna, not an animal ear. The tips have a small glazed strip.
    for s,h in [(-1.,.037),(1.,.073)]:
        a=add(p,(s*.129,-.039,.048));b=add(a,(s*.024,-.025,h))
        m.tube(a,b,.019,C,'6e767e',16,.01)
        m.tube(b,add(b,(s*.006,-.006,.017)),.011,E,'ffc389' if s<0 else dash,14,.009)
        m.orb(add(b,(s*.006,-.006,.017)),.0089,A,pearl,14,8)
    for i in range(7):
        z=1.651+.011*i
        m.box((0.,-.098,z),(.093+.008*sin(i*.6),.01,.0067),B,dark,bevel=.002)
    logo(m,Frame((0.,-.094,1.762)),(.0,0.,.0),.021,.004,C,'ad8b60',C,iron)
def section(m,a,b,st,ma,c,n=24):
    for (j,r),(k,r2) in zip(st,st[1:]):m.tube(mix(a,b,j),mix(a,b,k),r,ma,c,n,r2)
def hinge(m,center,axis,r):
    m.orb(center,(r,r,r),B,dark,24,13)
    for s in (-1.,1.):
        vector=mul(axis,r*s)
        for a,b,rad,ma,c in [(.531,.807,.794,C,'9b9d9a'),(.812,.89,.629,B,'22262b'),(.889,.91,.534,C,'d38b4d'),(.907,.934,.481,A,ivory),(.933,.963,.203,C,'424b51')]:
            m.tube(add(center,mul(vector,a)),add(center,mul(vector,b)),r*rad,ma,c,24)
def hand(m,s,end):
    # Each of the fifteen articulated finger segments uses its own template joint.
    suffix='_l' if s>0 else '_r'
    wrist=J['hand'+suffix]
    m.orb(wrist,.034,B,iron,18,10)
    for j,n in enumerate(['thumb','index','middle','ring','pinky']):
        start=J[n+'_01'+suffix]
        if not j:
            m.tube(wrist,start,.021,B,dark,13,.017)
            continue
        a=mix(wrist,J[n+'_metacarpal'+suffix],.77)
        capsule(m,a,start,.0175,ivory,A,.0135,13)
    end('hand'+suffix)
    for j,n in enumerate(['thumb','index','middle','ring','pinky']):
        for k in range(1,4):
            part=n+'_0'+str(k)+suffix
            u=J[part]
            v=J[n+'_0'+str(k+1)+suffix] if k<3 else add(u,mul(sub(u,J[n+'_02'+suffix]),.749))
            r=(.0107 if j==0 else .00937 if j in (1,2) else .00872)*(1.061-.063*(k-1))
            m.orb(u,r*1.126,B,dark,11,7)
            m.tube(mix(u,v,.214),mix(u,v,.828),r,A,pearl,11,r*.952)
            if k==3:m.orb(mix(u,v,.83),r*.994,B,iron,12,7)
            end(part)
def arm(m,s,end):
    lr='_l' if s>0 else '_r'
    upper,elbow,wrist=[J[k+lr] for k in ('upperarm','lowerarm','hand')]
    m.tube((.084*s,.0,1.439),upper,.058,B,iron,26,.047)
    m.tube((.098*s,.0,1.439),(.162*s,-.026,1.434),.061,C,chrome,26)
    end('clavicle'+lr)
    hinge(m,upper,(1.,0.,0.),.083)
    section(m,upper,elbow,[(.08,.046),(.964,.039)],C,chrome)
    section(m,upper,elbow,[(.198,.059),(.266,.064),(.53,.061),(.69,.051),(.715,.043)],A,ivory)
    section(m,upper,elbow,[(.669,.0533),(.688,.052)],E,'14ccc7')
    section(m,upper,elbow,[(.328,.066),(.373,.065),(.436,.0641)],B,'324349')
    section(m,upper,elbow,[(.309,.066),(.326,.066)],C,gold)
    for f in (.742,.786,.83):section(m,upper,elbow,[(f,.045),(f+.023,.045)],B,dark,16)
    end('upperarm'+lr)
    hinge(m,elbow,(1.,0.,0.),.053)
    section(m,elbow,wrist,[(.051,.037),(.943,.031)],C,chrome)
    section(m,elbow,wrist,[(.164,.044),(.221,.065),(.378,.067),(.717,.047),(.812,.04)],A,pearl,28)
    section(m,elbow,wrist,[(.231,.067),(.258,.068)],C,gold)
    section(m,elbow,wrist,[(.711,.0483),(.817,.042)],B,dark)
    section(m,elbow,wrist,[(.819,.039),(.851,.038)],E,dash)
    section(m,elbow,wrist,[(.855,.038),(.884,.038)],A,ivory)
    a=mix(elbow,wrist,.293);b=mix(elbow,wrist,.654)
    m.beam(add(a,(s*.056,-.012,.01)),add(b,(s*.047,-.006,.009)),.02,C,'28373d',.019,bevel=.004)
    end('lowerarm'+lr)
    hand(m,s,end)


def foot(m,s,end):
    lr='_l' if s>0 else '_r'
    A0=J['foot'+lr]
    heel=(A0[0],A0[1]-.016,.0)
    hinge(m,A0,(1.,0.,0.),.042)
    shell(m,heel,[(.002,.049,.076,.021),(.008,.058,.083,.02),(.027,.059,.086,.022),
        (.036,.061,.082,.026),(.044,.058,.075,.033)],B,dark,28,.59)
    shell(m,heel,[(.031,.059,.082,.026),(.043,.058,.085,.027),(.061,.054,.078,.024),
              (.098,.051,.062,.012),(.128,.04,.048,.002)],A,ivory,32,.794)
    band(m,heel,.021,.009,.062,.084,.027,C,'999691',32)
    m.box(add(heel,(.0,-.056,.057)),(.07,.018,.039),B,iron,bevel=.006)
    m.box(add(heel,(.0,-.067,.058)),(.041,.008,.008),E,'ff723e',bevel=.002)
    bridge=add(heel,(.006*s,.095,.042))
    m.box(bridge,(.105,.086,.045),B,iron,bevel=.012)
    for i in range(5):
        m.box(add(bridge,(0.,.014*i-.025,.025-.004*i)),(.105,.008,.019),C,'646665',bevel=.002)
    end('foot'+lr)
    toe=J['ball'+lr]
    p=(toe[0]-.004*s,toe[1]-.021,.001)
    shell(m,p,[(.002,.047,.056,.0),(.009,.061,.065,.0),(.024,.061,.073,.001),(.033,.061,.071,.0)],B,dark,28,.72)
    shell(m,p,[(.029,.059,.072,.0),(.043,.06,.072,.0),(.057,.055,.068,-.006),
        (.068,.047,.048,-.019),(.072,.033,.03,-.022)],A,pearl,28,.742)
    m.box(add(p,(0.,.068,.035)),(.067,.011,.019),C,'767a7b',bevel=.003)
    end('ball'+lr)
def leg(m,s,end):
    lr='_l' if s>0 else '_r'
    hip,knee,ankle=[J[k+lr]for k in ('thigh','calf','foot')]
    hinge(m,hip,(1.,0.,0.),.082)
    section(m,hip,knee,[(.048,.054),(.976,.049)],C,'898f93')
    section(m,hip,knee,[(.135,.077),(.184,.09),(.313,.092),(.521,.085),(.774,.069),(.829,.058)],A,ivory,32)
    section(m,hip,knee,[(.177,.094),(.257,.094)],B,navy,30)
    section(m,hip,knee,[(.251,.094),(.269,.094)],C,gold,32)
    section(m,hip,knee,[(.758,.071),(.776,.071)],B,dark,32)
    for i in range(4):
        p=add(mix(hip,knee,.443+i*.042),(s*.087,.0,.0))
        m.box(p,(.011,.05,.008),B if i else E,'353638' if i else dash,bevel=.002)
    m.beam(add(mix(hip,knee,.339),(0.,-.082,0.)),add(mix(hip,knee,.742),(0.,-.061,0.)),.046,B,'413e3b',.025,bevel=.006)
    end('thigh'+lr)
    hinge(m,knee,(1.,0.,0.),.067)
    m.orb(add(knee,(.0,.046,-.007)),(.06,.038,.063),A,pearl,28,18)
    m.box(add(knee,(0.,.085,.004)),(.052,.008,.013),B,iron,bevel=.002)
    section(m,knee,ankle,[(.086,.05),(.945,.038)],C,'b6c3c6')
    section(m,knee,ankle,[(.146,.051),(.197,.072),(.328,.073),(.504,.059),(.801,.045),(.849,.039)],A,ivory,28)
    section(m,knee,ankle,[(.204,.074),(.249,.075)],C,iron,28)
    section(m,knee,ankle,[(.258,.074),(.282,.074)],E,'00c9b7',28)
    section(m,knee,ankle,[(.787,.047),(.837,.044)],B,iron,24)
    section(m,knee,ankle,[(.771,.049),(.791,.047)],A,orange,24)
    a=mix(knee,ankle,.201);b=mix(knee,ankle,.805)
    m.beam(add(a,(s*.009,-.065,.0)),add(b,(s*.009,-.042,0.)),.066,B,dark,.033,bevel=.013)
    m.beam(add(a,(s*.009,-.086,.0)),add(b,(s*.009,-.063,0.)),.019,C,'aca497',.009,bevel=.003)
    for k in range(3):section(m,knee,ankle,[(.85+k*.027,.04),(.865+k*.027,.04)],B,iron,16)
    end('calf'+lr)
    foot(m,s,end)
def core(m,end):
    p=(0.,.019,0.)
    shell(m,p,[(.844,.061,.054,.002),(.874,.104,.067,.014),(.915,.15,.081,.007),(.98,.151,.091,.003),
            (1.024,.123,.074,.003),(1.037,.108,.071,.0)],B,'252c32')
    band(m,p,.985,.047,.156,.095,.004,A,ivory)
    band(m,p,1.025,.022,.15,.092,.004,C,'505455')
    m.box((0.,.104,1.01),(.114,.047,.063),C,'474f54',bevel=.009)
    m.box((0.,.128,1.009),(.063,.009,.024),B,'141e27',bevel=.003)
    for i in range(7):m.box(((i-3)*.007,.135,1.009),(.004,.007,.011),E if i<5 else B,dash if i<5 else iron)
    for s in (-1.,1.):
        m.box((.135*s,.016,.998),(.054,.131,.085),A,navy,bevel=.014)
        m.box((.161*s,.016,.997),(.012,.07,.053),C,gold,bevel=.004)
        m.box((.166*s,.016,.997),(.012,.058,.041),B,dark,bevel=.004)
    end('pelvis')
    for j,(a,b) in enumerate([(1.032,1.088),(1.089,1.152),(1.149,1.234),(1.231,1.31)]):
        t=.107+.012*abs(j-1.563)
        if j==3:b=1.267;t=.086
        if j==2:b=1.212;t=.098
        band(m,p,a-.015,b-a+.036,t-.008,.074 if j<2 else .057,.0,B,'293135')
        band(m,p,a,b-a-.004,t,.084 if j<2 else .059,.007,C,'3c4549' if j!=2 else '636865')
        band(m,p,a+.007,.008,t+.002,.086 if j<2 else .062,.007,A,'c7c1b7' if j!=3 else orange)
        for i in range(5):
            m.box(((i-2)*.019,-.057,(a+b)*.5),(.012,.027,.033),B,'232932',bevel=.004)
        end('spine_0'+str(j+1))
    # Chest ceramic wraps the upper trunk, leaving the middle joint bellows free to turn.
    shell(m,p,[(1.222,.1,.081,-.002),(1.249,.139,.094,-.004),(1.364,.177,.114,-.014),(1.422,.177,.113,-.02),
         (1.458,.142,.096,-.017),(1.489,.101,.076,-.023),(1.502,.078,.069,-.026)],A,pearl,48,.712)
    band(m,p,1.255,.013,.148,.098,-.006,C,'c6965d',40)
    m.box((0.,.107,1.372),(.243,.045,.096),B,navy,bevel=.017)
    m.box((0.,.129,1.374),(.211,.008,.072),D,'0c222b',bevel=.003)
    logo(m,Frame((0.,.135,1.372),180.),(.0,.0,.0),.043,.003,E,'ccfff7',C,'8c9691')
    emblem(m,(0.,.112,1.451),.05)
    # Metered locator lights, charging pins and the clipped-on acoustic backpack.
    m.box((0.,-.095,1.386),(.252,.101,.221),B,navy,bevel=.031)
    m.box((0.,-.146,1.389),(.228,.048,.207),A,ivory,bevel=.018)
    m.box((0.,-.171,1.401),(.183,.022,.112),B,'0e222c',bevel=.008)
    logo(m,Frame((0.,-.188,1.411)),(.0,.0,.0),.036,.003,E,'c3fcf4',C,iron)
    for j in range(18):
        x=(j-8.5)*.0073
        m.box((x,-.183,1.37),(.004,.003,.014+.007*sin(j)),E if j<13 else A,dash if j<13 else iron)
    for s in (-1,1):
        m.tube((s*.065,-.181,1.315),(s*.065,-.17,1.315),.011,C,'b49160',14)
        m.tube((s*.084,-.181,1.315),(s*.084,-.17,1.315),.006,B,'292929',14)
        line(m,[(s*.118,-.128,1.361),(s*.143,-.129,1.312),(s*.132,-.107,1.279),(s*.077,-.044,1.232)],.008,C,'9d7c54',9)
    band(m,p,1.486,.035,.088,.082,-.025,B,iron)
    end('spine_05')
    m.tube((.0,-.014,1.469),(.0,-.007,1.58),.062,B,dark,32)
    for i in range(4):band(m,(0.,0.,0.),1.505+i*.015,.007,.066,.064,-.009,C,chrome,26)
    end('neck_01')
    m.tube((.0,-.009,1.542),(.0,.006,1.663),.056,A,'b5b4a8',30)
    band(m,(0.,0.,0.),1.572,.019,.069,.067,.001,E,'0b998e',28)
    end('neck_02')
def outfit(w,style=32):
    matter(w)
    m=w.mesh('Rig%02d'%style,'Wardrobe',auto=False,nanite=False)
    k=[];last=0;ranges={}
    def end(name):
        nonlocal last
        k.extend([idx[name]]*(m.count-last))
        last=m.count
    def record(key,a,fn):
        p=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)[a:,:3].copy()
        delta=fn(p)
        keep=np.flatnonzero(np.linalg.norm(delta,axis=1)>.000019)
        ar=np.empty((len(keep),4),dtype='<f4')
        ar[:,0].view('u4')[:]=a+keep;ar[:,1:]=delta[keep]
        ranges.setdefault(key,bytearray()).extend(ar.tobytes())
    core(m,end)
    face(m,record);end('head')
    for s in (-1.,1.):
        arm(m,s,end);leg(m,s,end)
    K=np.zeros((len(k),4),dtype='u2');K[:,0]=k
    W=np.zeros((len(k),4),dtype='f4');W[:,0]=1.
    m.openhero=True;m.movement=[]
    for key,buf in ranges.items():
        path=w.src/(m.name+'_'+key+'.pose');path.write_bytes(buf)
        m.movement.append(dict(key=key,file=rel(path),count=len(buf)//16,sha=hashlib.sha256(buf).hexdigest()))
    if w.path in ('hyc','VLab'):
        from vstory import F
        from poses import matrices
        from kinetic import apply
        v=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9).copy()
        G=matrices('Ready',292)[K[:,0]]
        p=apply(G[:,:3,:3],v[:,:3])+G[:,:3,3]
        n=apply(G[:,:3,:3],v[:,3:6])
        p[:,2]-=p[:,2].min()
        v[:,:3]=local(p);v[:,3:6]=local(n)
        # Staged on a real plinth with its game scale; the display clears on unlock.
        o=w.mesh('Vanso_V01','Inventory',auto=False,tag='Move_robot',gi=False,nanite=False,cull=56.)
        o.verts=bytearray(v.tobytes());o.count=len(v);o.faces=m.faces.copy()
        F.place(w,o,(4.31,2.689,.19),1.652/1.809,-116.)
        w.freeze(o)
    return m,[K],[W]
if __name__=='__main__':
    w=World('V01Test');m,K,W=outfit(w)
    print(m.count,[(k,len(v)//3) for k,v in m.faces.items()])

