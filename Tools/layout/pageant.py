"""Two members of a fictional street act. Accessories are skinned with
their performers. No masks, real merchants or downloaded character art."""
from wardrobe import Fitting,chain,bez
from craft import roller
from scgeom import *

def goods(w):
    w.mat(spec('Slipware',kind='person',rough=.246,metal=.028,two=True))
    w.mat(spec('LitPaper',kind='person',glow=3.5,rough=.724,two=True))
    w.mat(spec('GildedEdge',kind='person',metal=.664,rough=.316,two=True))
    w.mat(spec('Tassel',kind='silkfin',rough=.596,two=True,glow=.61))
def seam(m,path,width,c,tex='Thread',n=6):
    chain(m,path,width,tex,c,n)
def noodle(F):
    # Double lip of a blue and white rice bowl, slip-painted cloud motifs and oil.
    m=F.temp
    O=np.array([.024,.0,1.762])
    g=random.Random(9817)
    def p(*args):return tuple(O+np.array(args))
    def radial(t,r,z):return p(r*cos(t),r*sin(t),z)
    def rim(z,r,s,c,mat):
        seam(m,[radial(t,r,z) for t in np.linspace(0.,2*pi,73)],s,c,mat,7)
    roller(m,p(0,0,-.046),.105,.084,[(0,.928),(.14,.951),(.55,1.),(.64,1.013),(.702,1.),(.82,.968),(.92,.918),(1.,.821)],'Weave','932014',48)
    for z in [-.03,-.024,-.019]:rim(z,.104,.0017,'f9be69','Thread')
    roller(m,O,.224,.141,[(.0,.372),(.056,.404),(.111,.414),(.143,.409),(.15,.427),(.178,.487),(.264,.599),(.377,.707),(.526,.817),(.683,.898),(.782,.941),(.896,.974),(.955,1.),(.994,1.013),(1.,1.009),(1.,.991),(.973,.971),(.942,.963),(.902,.956),(.839,.928),(.716,.895),(.587,.81),(.387,.671),(.236,.481),(.211,0.)],'Slipware','ece4cd',72)
    for z,r,e in [(.14,.226,.002),(.135,.223,.0023),(.126,.219,.0021),(.12,.217,.00091),(.038,.139,.0025),(.028,.115,.0016),(.018,.092,.0019)]:
        rim(z,r,e,'293d72','Slipware')
    zkey=[.022,.027,.037,.053,.074,.096,.111,.126]
    values=[.101,.116,.136,.159,.183,.202,.212,.219]
    for j in range(15):
        t0=2*pi*j/15.
        for z,rad,w in [(.081,.028,.0031),(.082,.011,.0021)]:
            path=[]
            for t in np.linspace(.0,pi*1.84,17):
                s=rad*(1.-t/(2.*pi)*.51)
                a=t+t0*.265
                d=z+.77*s*sin(a)
                path.append(radial(t0+5.86*s*cos(a),np.interp(d,zkey,values)+.001,d))
            seam(m,path,w,'243f74','Slipware')
        path=[]
        for t in np.linspace(-.5,.5,14):
            z=.0565+.0058*np.sin(6.283*t)
            path.append(radial(t0+t*2*pi/15.,np.interp(z,zkey,values),z))
        seam(m,path,.00264,'52658d','Slipware')
    m.tube(p(0,0,.103),p(0,0,.128),.192,'Slipware','a64410',52,.216)
    # Long curling noodles are bound to the hat so they never separate in the dance.
    for j in range(52):
        a=g.random()*pi*2
        r=g.uniform(.021,.137)
        line=[]
        for t in np.linspace(.0,pi*1.762,18):
            ang=a+t
            x=.044+(r+.013*cos(2.12*t+j))*cos(ang)
            y=-.019+r*sin(ang)
            line.append(p(x,y,.189-.35*r+.011*cos(ang*4.+j)))
        seam(m,line,.0042,g.choice(['dfb765','ffe0a3','e7b265','efc366']),'Slipware',7)
    for i in range(84):
        a=i*2.39596;r=.183*g.random()**.72
        x=r*cos(a);y=r*sin(a)
        c=g.choice(['815112','ca381a','49792a','884925','c95212','ef6725','8b3422','b29632'])
        q=p(x,y,.146+(1-r/.19)**2*.049+.009*cos(i))
        if i%4==1:m.orb(q,(.011,.009,.007),'Slipware',c,7,4)
        else:m.box(q,(.013,.011,.01),'Slipware',c,rot=g.random()*180)
    for k in range(24):
        a=k*2.39996;r=g.random()*.072
        m.orb(p(-.087+r*cos(a),.054+r*sin(a),.168+.013*sin(k)),(.022,.012,.011),'Slipware',g.choice(['51842e','76ae45','326c34']),9,4)
    m.orb(p(.021,-.084,.189),(.094,.080,.015),'Slipware','ffe9aa',27,8)
    m.orb(p(.021,-.084,.201),(.045,.043,.016),'Slipware','ffa31a',24,8)
    # Pair of red chopsticks and a single looping strand caught between them.
    for s in [-1.,1.]:
        A=p(-.067,.079+s*.014,.143); B=p(-.193,.238+s*.041,.388)
        m.tube(A,B,.0042,'Slipware','813721',12,.0077)
        for t in [.847,.864,.95,.961]:
            m.tube(mix(A,B,t),mix(A,B,t+.013),.0081,'GildedEdge','e3c27b',10)
    seam(m,bez([p(-.053,.065,.175),p(-.102,.122,.229),p(-.126,.153,.266),p(-.136,.166,.278),p(-.159,.147,.211),p(-.156,.12,.152)],35),.00392,'f1c772','Slipware')
    F.finish('head')

def shoulder_webbing(F,left='#302936'):
    m=F.temp
    from scipy.ndimage import gaussian_filter1d
    for d in (-1,1):
        # Trace the outer layer of the actual garment in a vertical slice. Garment
        # and strap must deform about the same joints as the shoulders swing.
        def band(t,sign):
            y=d*(.108+(.036 if sign>0 else .025)*t)
            z=1.439-.369*t
            ids=F.torso[(np.abs(F.p[F.torso,1]-y)<.026)&(np.abs(F.p[F.torso,2]-z)<.027)]
            cur=np.percentile(sign*F.p[ids,0],96) if len(ids) else .068
            return [sign*(max(.075,cur)+.011),y,z]
        a=np.array([band(t,1) for t in np.linspace(0.,1.,20)])
        b=np.array([band(t,-1) for t in np.linspace(0.,1.,20)])
        for q in (a,b):q[:,0]=gaussian_filter1d(q[:,0],.87)
        crown=[]
        for x in np.linspace(b[0,0]+.013,a[0,0]-.013,12):
            sub=F.torso[(np.abs(F.p[F.torso,1]-.108*d)<.024)&(np.abs(F.p[F.torso,0]-x)<.022)]
            crown.append((x,d*.108,max(1.462,np.max(F.p[sub,2],initial=0.)+.014)))
        path=np.asarray(list(b[::-1])+crown+list(a))
        path[:,0]=gaussian_filter1d(path[:,0],.88)
        path[:,2]=gaussian_filter1d(path[:,2],.85)
        tangent=np.gradient(path,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
        across=np.tile([0.,1.,0.],(len(path),1))
        outer=np.cross(tangent,across)
        across=np.cross(outer,tangent)
        for k in range(len(path)-1):
            l,r=path[k:k+2];a0,a1=across[k:k+2]*.021
            m.quad(l-a0,l+a0,r+a1,r-a1,'Strap',left,uv=[(0,k*.096),(.151,k*.096),(.151,(k+1)*.096),(0,(k+1)*.096)])
        for side in (-1.,1.):
            seam(m,path+side*.018*across,.0032,left,'Strap')
            seam(m,path+side*.013*across+outer*.0027,.0013,'c49b61')
        tend=bez([a[-1],(.058,d*.163,1.037),(-.006,d*.179,1.023),(-.124,d*.148,1.068),(-.14,d*.105,1.155)],16)
        seam(m,tend,.011,left,'Strap')
        center=a[8]
        m.box(add(center,(.007,0.,0.)),(.011,.05,.054),'Button','c7a769',bevel=.002)
        m.box(add(center,(.014,0.,0.)),(.01,.036,.04),'Strap',left,bevel=.002)
    F.finish('fit')
def fish(F):
    shoulder_webbing(F,'472518')
    m=F.temp
    # Bamboo frame, warm core, paper fins and gold-rimmed gills. Head points up.
    m.box((-.131,0,1.28),(.071,.268,.382),'Weave','ab3221',bevel=.032)
    for z in (1.104,1.389):m.box((-.15,0,z),(.066,.279,.027),'Strap','673126',bevel=.011)
    O=np.array([-.274,.011,1.271])
    def p(x,y,z):return tuple(O+np.array([x+.113*z,y+.176*z,z]))
    radii=[(-.306,.044),(-.27,.052),(-.146,.094),(-.011,.151),(.114,.166),(.182,.155),(.23,.131),(.275,.082),(.287,.052),(.3,.051)]
    def hoop(z):
        a,b=np.array(radii).T
        return float(np.interp(z,a,b))
    def point(t,z,d=0.):
        r=hoop(z)+d
        return p(.765*r*cos(t),r*sin(t),z)
    for i in range(28):
        z0=-.305+.605*i/28;z1=-.305+.605*(i+1)/28
        for j in range(36):
            t0=j*pi/18;t1=(j+1)*pi/18
            c='fddf9f' if cos(t0)>.42 else 'd63312' if cos(t0)<-.55 else 'ef641c'
            if i in (0,1,20,26,27):c='a9190c' if i!=20 else 'ffb743'
            m.quad(point(t0,z0),point(t1,z0),point(t1,z1),point(t0,z1),'LitPaper',tone(c,.95+.085*cos(j*.714+i*1.744)))
    for z in [-.305,-.282,-.19,-.103,-.023,.057,.141,.215,.279,.298]:
        seam(m,[point(t,z,.0011) for t in np.linspace(0,2*pi,37)],.00265,'9d451a' if z<.17 else 'f2c56b','GildedEdge',7)
    for j in range(10):
        seam(m,[point(j*pi/5,z,.001) for z in np.linspace(-.302,.292,21)],.0023,'b84313','GildedEdge',6)
    for k in range(6):
        z=.106-.059*k
        for j in range(3,14):
            line=[]
            for t in np.linspace(-1.,1.,8):
                a=pi*(j+(k%2)*.5+t*.493)/8
                line.append(point(a,z-.031*(1.-t*t),.0039))
            seam(m,line,.00291,'fed584','LitPaper',5)
    for d in [-1,1]:
        m.orb(p(-.042,.119*d,.194),(.048,.045,.047),'GildedEdge','e3ac56',16,9)
        m.orb(p(-.055,.129*d,.197),(.043,.042,.043),'LitPaper','fff1c9',16,9)
        m.orb(p(-.071,.151*d,.198),(.027,.026,.028),'Slipware','161b18',16,8)
        m.orb(p(-.082,.17*d,.213),(.008,.008,.008),'LitPaper','ffeccd',8,5)
        for h in range(8):
            path=bez([p(-.036,.112*d,.071),p(-.071,.19*d,.073-.017*h),p(-.125,.218*d,.041-.024*h)],9)
            seam(m,path,.0061,'e86b17' if h%2 else 'efb23b','LitPaper',6)
        for j in (0,1):
            q=p(-.033,.017*d,.275)
            seam(m,bez([q,p(-.067,.069*d,.343),p(-.085,.122*d,.307),p(-.076,.187*d,.319+j*.04)],22),.00225,'eeb553','GildedEdge')
    def tail(u,v):
        return p(-.007-.081*v-.042*sin(4.46*u)*v,u*(.043+.257*v),-.285-v*(.183+.155*abs(u))+.024*v*sin(12.*u))
    for i in range(24):
        a=i/12.-1;b=(i+1)/12.-1
        for j in range(7):
            t=j/7.;s=(j+1)/7.
            m.quad(tail(a,t),tail(b,t),tail(b,s),tail(a,s),'Tassel',('e65e12' if i%3 else 'ffe392') if j<6 else 'e77914',uv=[(a,t),(b,t),(b,s),(a,s)])
    F.finish('spine_04')
def fit(m,K,W,style):
    from rig import axis,local,idx
    goods(m.world)
    F=Fitting(m,K,W,axis,local,idx)
    if style==24:noodle(F)
    if style==25:fish(F)
def stroll(w):
    from story import pavement
    for model,x,y,ang,name,chat in [(24,121.83,-1.411,-115.,'小面哥',12),(25,94.316,-.861,-57.,'鱼灯姑娘',13)]:
        w.play['pedestrians'].append(dict(model=model,p=pavement(x,y),yaw=ang,name=name,streetRole=model-21,chat=chat,woman=model==25))

