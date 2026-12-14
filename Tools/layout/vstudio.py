"""A double-height Vanso gallery in the mapped 809713486 Cangbai office tower.
The floor plate, walls and sight lines follow the building polygon. Furniture,
light sculpture, workspaces and fixtures are designed for this game.
Local +X toward Chaotianmen, -Y towards the Jialing, door to the landward side.
"""
from vsign import *
from vstory import inside,F,ORIGIN,TILT,liftpoints
from district import horizontal_poly
from scans import Source,assignmodel
import random
from shapely.geometry import Point
brass='d7ae77';zinc='413c39';stone='e1e9fa';teal='59ded0';cream='f9e9ce';amber='ffb566'
def materials(w):
    glyphs(w)
    for m in [
        pbr('VStone','marble_01',3.41,strength=1.468,rough=.203),
        pbr('VTerra','terrazzo_tiles',2.388,strength=1.86,rough=.246),
        pbr('VOak','mocha_oak_veneer',1.968,strength=1.412,rough=.489),
        pbr('VVein','white_oak_veneer',2.336,strength=1.724,rough=.389),
        pbr('VShade','black_oak_veneer',1.848,strength=1.123,rough=.433),
        pbr('VParquet','herringbone_parquet',3.46,strength=1.329,rough=.589),
        pbr('VChalk','white_plaster_02',2.469,strength=2.018,rough=.627),
        pbr('VSuede','rough_linen',.426,strength=1.817,rough=.724),
        pbr('VHide','leather_white',.553,strength=1.318,rough=.445),
        spec('VBrass',rough=.247,metal=.831),spec('VInox',rough=.322,metal=.828),
        spec('VPane',rough=.117,metal=.789,glow=.06),
        spec('VPlastic',rough=.445,metal=.062),spec('VName',rough=.269,glow=7.46,two=True),
        spec('VOpal',rough=.344,glow=1.617,two=True),
        spec('VLace',rough=.321,glow=4.848,two=True),
        spec('Vitrine',rough=.08,metal=.068,two=True,kind='vitrine')
    ]:w.mat(m)
def box(m,p,d,mat='VShade',c='cbc2ae',bevel=0.,solid=False,R=F):
    R.box(m,p,d,mat,c,bevel=bevel)
    if solid:m.world.collide(R.at(p),d,R.angle)
def lit(w,p,target,watts,r=6.,c='ffe0bd',size=None,shade=False,R=F,angle=52,spot=.177):
    w.light(R.at(p),c,watts,r,R.at(target),angle,min(34.,angle*.56),spot,shade,'Hall','rect' if size else 'spot',size)
def solid(w,p,d,R=F):w.collide(R.at(p),d,R.angle)
def view(w,name,p,q,f=65.,R=F):w.cams.append(dict(id='V'+name,loc=R.at(p),aim=R.at(q),hfov=f))
def cup(m,R,p,h=.143,colr='394b4b'):
    A=here(R,p);r=h*.311
    A.tube(m,(0,0,.003),(0,0,h*.95),r*.747,'VPlastic',colr,28,r)
    A.tube(m,(0,0,h*.47),(0,0,h*.647),r*.895,'Panel','dabe90',28,r*.931,False)
    for u,v,k in [(.947,.975,1.063),(.974,1.,.975)]:A.tube(m,(0,0,h*u),(0,0,h*v),r*k,'VPlastic','eeece3',30)
    A.box(m,(0.,-.74*r,h*1.012),(.016,.009,.006),'VInox','343434',bevel=.0021)
    pennant(m,A,(0.,-.945*r,h*.556),r*.36,.001,False)
def stadium(m,R,p,b,d,H,rad,mat,color,step=14):
    C=here(R,p)
    pad=min(d*.499,b*.499,rad);rim=[]
    for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
        for k in range(step+1):
            a=(i+k/step)*pi*.5
            rim.append((sx*(b*.5-pad)+pad*cos(a),sy*(d*.5-pad)+pad*sin(a)))
    level=H*.5
    for (x,y),(u,v) in zip(rim,rim[1:]+rim[:1]):
        a,b0,c,d0=C.pt(x,y,-level),C.pt(u,v,-level),C.pt(u,v,level),C.pt(x,y,level)
        m.quad(a,b0,c,d0,mat,color)
        for pts,sgn in [((c,d0),1),((a,b0),-1)]:
            scale=m.world.mats[mat]['size']
            m.tri(C.pt(0.,0.,level*sgn),*pts,mat,color,uv=[(.5,.5),(.5+(u if sgn>0 else x)/scale,.5+(v if sgn>0 else y)/scale),(.5+(x if sgn>0 else u)/scale,.5+(y if sgn>0 else v)/scale)],front=(0.,0.,sgn))
def floorplate(w,t,g):
    z=ORIGIN[2]
    assert abs(t['z']+t['pitch']*27-z)<.0005
    m=w.mesh('Vanso_Floor28','Vanso',origin=ORIGIN,nanite=False,collision=True)
    horizontal_poly(m,g,z,'VStone','e4effb')
    horizontal_poly(m,g,z-.283,'VChalk','dfdacc',(0,0,-1))
    w.freeze(m)
    m=w.mesh('Vanso_Facade','Vanso',origin=ORIGIN,cull=498.)
    gm=w.mesh('Vanso_Views','Vanso',origin=ORIGIN,nanite=False,shadow=False,gi=False,cull=321.)
    pts=list(g.exterior.coords)
    height=t['pitch']*2.
    horizontal_poly(m,g,z+height-.299,'VChalk','f4f2ed',(0,0,-1))
    for i,(b,e) in enumerate(zip(pts,pts[1:])):
        dx=e[0]-b[0];dy=e[1]-b[1]
        R=Frame((*b,z),degrees(atan2(dy,dx)))
        span=hypot(dx,dy)
        n=max(1,round(span/1.741))
        pitch=span/n
        back=i in (2,3,4,5,6)
        for h,D,H,mat,c in [(.06,.41,.331,'VShade','988c7c'),(6.988,.524,.551,'VInox','75614d'),
                 (.243,.436,.039,'VBrass',brass),(6.714,.402,.052,'VBrass','fac883')]:
            R.box(m,(span*.5,.025,h),(span+.027,D,H),mat,c)
        for h in (.099,6.817):
            R.box(m,(span*.5,-.267,h),(span,.082,.051),'VLace','ffdd98')
        for k in range(n+1):
            x=k*pitch
            R.box(m,(x,.013,3.427),(.075,.257,6.79),'VInox','3a3530',bevel=.012)
            R.box(m,(x,.147,3.487),(.032,.024,6.419),'VBrass','e7ba85',bevel=.005)
            R.box(m,(x,-.139,3.483),(.046,.061,6.641),'VBrass','c29e74')
            if k==n:continue
            R.quad(gm,x+.021,x+pitch-.019,.197,6.742,.024,'Vitrine',tone('bad8df',1.,32 if back else 21))
            if back or i in (1,7):
                lift=1.4+.732*cos(k*1.703+i)+.342*sin(k*3.27)
                R.box(m,(x+pitch*.5,.21,6.694-lift*.5),(pitch-.046,.039,lift),'VSuede','b7a891')
                R.box(m,(x+pitch*.5,.207,6.694-lift),(pitch-.043,.049,.031),'Metal','5f5549')
        if i in (1,7,10,0):
            for h in (.871,):
                R.tube(m,(0.,.235,h),(span,.235,h),.016,'VBrass',brass,12)
        # Keep the complete perimeter solid, including the shorter north re-entrant edge.
        if span<1.4:solid(w,(span*.5,.019,3.521),(span+.03,.211,7.071),R)
    w.freeze(m);w.freeze(gm)
    m=w.mesh('Vanso_Interior','Vanso',origin=ORIGIN,cull=92.)
    # Work bays on wood inlay. The stone strip continues to the front window.
    for x,y,b,d,mat,c in [(-8.874,-2.16,11.73,12.876,'VParquet','efe3ca'),(10.55,-3.91,7.634,13.639,'VParquet','e7e4d5'),
        (10.981,-14.3245,7.026,7.149,'VTerra','eee8d8'),(-.058,-7.15,5.225,9.64,'VTerra','e8e8e3'),
        (9.219,7.79,10.57,8.12,'VTerra','ebdece')]:
        box(m,(x,y,.003),(b,d,.009),mat,c)
        for s in (-1.,1.):
            box(m,(x+s*b*.5,y,.008),(.022,d,.007),'VBrass',brass)
            box(m,(x,y+s*d*.5,.008),(b,.022,.007),'VBrass',brass)
    # Fluted columns stop the span without clipping a path or a chair.
    for x,y in [(-12.793,-8.69),(-5.332,-10.92),(6.019,-11.68),(13.981,-11.688),(-12.793,2.326),
                (-5.437,2.14),(5.729,2.118),(13.951,2.221),(-12.787,11.782),(5.677,11.827)]:
        H=6.961;A=here(F,(x,y,0.))
        A.tube(m,(0.,0.,.0),(0.,0.,H),.348,'VShade','b49a81',44)
        for a,b,r,mat,c in [(0.,.186,.398,'VBrass','c7a678'),(.186,.216,.367,'VLace',cream),
                         (6.41,6.514,.376,'VBrass',brass),(6.521,6.596,.39,'VLace',cream),(6.591,H,.438,'VOak','c49066')]:
            A.tube(m,(0,0,a),(0,0,b),r,mat,c,48)
        for k in range(36):
            theta=k*pi/18
            here(A,(.349*cos(theta),.349*sin(theta),0.),10*k).box(m,(0.,0.,3.311),(.037,.04,6.224),'VOak','c4a387')
        solid(w,(x,y,3.46),(.706,.706,6.922))
    # Floating angled acoustic rafts. High-CRI linear luminaires concealed in each reveal.
    for x,y,b,d,h in [(-9.385,-2.371,10.282,11.711,5.27),(10.381,-3.911,7.874,13.951,4.197),
              (10.875,-14.318,6.505,6.678,5.15),(-8.683,10.017,11.483,7.894,4.565),
              (9.292,7.872,10.71,8.337,5.397),(-.034,10.175,10.764,7.808,5.686)]:
        box(m,(x,y,h+.426),(b,d,.811),'VChalk','fff8e9',.032)
        box(m,(x,y,h),(b-.075,d-.075,.052),'VShade','aca1a2')
        for j in range(int((b-.114)/.16)):
            px=x-b*.5+.132+j*.16
            line=j in (5,int(b/.16)-7)
            box(m,(px,y,h-.065),(.087,d-.194,.099),'VLace' if line else 'VVein',cream if line else 'bc9274')
        for sy in (-1.,1.):
            box(m,(x,y+sy*(d*.5-.087),h-.081),(b-.071,.052,.091),'VBrass','a7987b')
        for u in (-.292,.292):
            for v in (-.295,.295):
                A=here(F,(x+u*b,y+v*d,h))
                A.tube(m,(0.,0.,-.261),(0.,0.,-.024),.148,'Metal','363430',22)
                A.tube(m,(0.,0.,-.27),(0.,0.,-.256),.112,'VLace','ffedd6',20)
    # Slender strips continue over the double-height reception spine.
    for x in (-4.61,-3.83,3.915,4.705):
        box(m,(x,-4.25,6.852),(.19,20.,.126),'VBrass','b18963')
        box(m,(x,-4.25,6.777),(.089,19.926,.025),'VLace',cream)
    return m


def loadprops(w):
    # Prop density in the office falls off before the nearest game camera at street level.
    book={}
    for short,key in [('Arm','modern_arm_chair_01'),('Bench','sofa_03'),('Table','modern_coffee_table_02'),
          ('Soft','mid_century_lounge_chair'),('Angle','desk_lamp_arm_01'),('Pendant','modern_ceiling_lamp_01'),
          ('Notes','binder_notebook'),('Foliage','potted_plant_01'),('Flower','potted_plant_04'),
          ('Vase','ceramic_vase_04'),('Pillows','throw_pillows_01'),('Clock','wall_clock'),
          ('Tape','portable_cassette_player'),('Bar','bar_chair_round_01'),('Seat','coffee_table_round_01')]:
        k='Loft'+short
        source=Source(next((assets/'PolyProps'/key).glob('*.gltf')))
        obj,dims=assignmodel(w,source,k,'Vanso',cull=51. if short in ['Notes','Vase','Angle','Flower','Tape'] else 87.)
        book[short]=list(map(float,dims));w.freeze(obj)
    w.loft=book
def item(w,k,p,yaw=0.,size=1.,obstacle=False,R=F):
    R.place(w,'Loft'+k,p,size,yaw)
    if obstacle:
        size0=np.array(w.loft[k])*np.asarray(size)
        if obstacle is not True:size0[:2]*=obstacle
        w.collide(R.at((p[0],p[1],p[2]+.5*size0[2])),size0.tolist(),R.angle+yaw)
def pendants(w,m,R,p,ceiling,s=.733,n=1,gap=1.33):
    for j in range(n):
        a,b,z=p
        x=a+(j-(n-1)*.5)*gap
        item(w,'Pendant',(x,b,z),0.,s,R=R)
        R.tube(m,(x,b,z+.892*s),(x,b,ceiling),.007,'VInox','4a4033',8)
        R.tube(m,(x,b,z+.009),(x,b,z+.047),.116*s,'VLace',cream,32)
def reception(w,m):
    # Back-of-house acoustic core and elevator bank. Side passages let the player
    # walk behind the reception island, between offices and across the whole floor.
    box(m,(.038,10.821,3.369),(9.607,6.372,6.755),'VShade','b7a691',.08,True)
    for s in [-1.,1.]:
        box(m,(s*4.879,10.941,2.78),(.184,6.297,5.606),'VChalk',stone,.02)
        for i in range(34):
            x=s*(2.822+i*.062)
            h=4.374+.356*cos(i*.091)
            box(m,(x,7.51,h*.5),(.032,.171,h),'VOak','d5ae88')
    # Bronze fillets on bookmatched stone. Doubled baffle isolates the emissive lettering from the wall.
    for k in range(6):
        x=-2.296+.921*k
        box(m,(x,7.527,2.644),(.917,.298,5.288),'VShade','b4b1b1',.009)
        box(m,(x+.461,7.368,2.627),(.009,.018,5.218),'VBrass','be995e')
    for s in (-1.,1.):
        box(m,(s*2.821,7.391,2.576),(.026,.053,5.21),'VLace',cream)
    box(m,(.03,7.473,.132),(9.365,.312,.26),'VBrass','b5946c',.018)
    # This is the corporate mark. Keep the stone clear below it, with no event
    # names, departmental identification or taglines. Exhibits have their own panels.
    logo(m,F,(.0,7.321,2.597),1.09,.115,'VName','ffe7b8')
    pennant(m,F,(0.,7.339,3.962),.765,.104)
    view(w,'Mark',(.0,.297,1.636),(.0,7.20,2.569),49.3)
    # Reception island with flush brass toe kick and fluted timber sides.
    for b,d,z,h,r,mat,c in [(6.31,.844,.088,.174,.372,'VBrass','be9265'),(6.365,.883,.192,.027,.392,'VLace','ffcb83'),
            (6.403,.912,.529,.651,.425,'VOak','cca775'),(6.457,.961,.865,.078,.444,'VStone',stone),
            (6.378,.923,.923,.046,.432,'VBrass','bea371'),(6.461,.982,.99,.093,.473,'VStone',stone)]:
        stadium(m,F,(.0,4.818,z),b,d,h,r,mat,c,18)
    for j in range(104):
        x=-2.768+.05364*j
        box(m,(x,4.357,.536),(.028,.041,.651),'VOak','ffdfa7',.006)
    solid(w,(0.,4.831,.514),(6.322,.936,1.036))
    box(m,(0.,4.309,.512),(1.289,.055,.534),'VShade','d5c4ae',.032)
    logo(m,F,(.0,4.265,.512),.236,.028,'Filament','fff3d6')
    item(w,'Vase',(-2.801,4.84,1.039),18,1.23)
    item(w,'Flower',(2.74,4.857,1.04),153,1.46)
    item(w,'Notes',(-1.019,4.795,1.04),-93.,.93)
    cup(m,F,(-2.213,4.687,1.038))
    # Preview listening station. A pair of isolated nearfield speakers and a spectral display.
    for x in (1.375,2.274):
        speaker(m,F,(x,4.831,1.039),.696)
    display(m,F,(1.821,4.938,1.04),.512,3)
    # Floating ring chandelier, drawn as two interlocking river traces and 132 brass tuning tubes.
    for i,(a,b,h) in enumerate([(3.379,2.336,4.965),(2.716,1.796,4.566),(1.845,1.264,4.739)]):
        point=lambda t:(.0+a*cos(t),.879+b*sin(t),h+.236*cos(t+.699*i)+.124*sin(2.*t))
        for j in range(144):
            t=j*pi/72.;p=point(t);q=point(t+pi/72.)
            F.tube(m,p,q,.044,'VBrass','e0b971',8,caps=False)
            F.tube(m,add(p,(0.,0.,-.043)),add(q,(0.,0.,-.043)),.026,'VLace','ffe4b8',8,caps=False)
            if j%24==0:F.tube(m,p,(p[0],p[1],6.94),.004,'Metal','84735e',8)
            if i==0:
                drop=.107+.773*(.56+.36*sin(4.1*t+.77*sin(t*6.))+abs(sin(t*7.))*.157)
                end=add(p,(0.,0.,-drop))
                F.tube(m,p,end,.012 if j%4 else .024,'VBrass','f8ce95',9)
                if j%3==0:F.tube(m,end,add(end,(0.,0.,-.126)),.012,'VLace','ffd391',8)
    for j in range(6):
        t=pi*j/3.
        lit(w,(2.45*cos(t),.88+1.714*sin(t),4.216),(.97*cos(t),.88+1.33*sin(t),.51),488,6.636,'ffe2b6',[1.02,.256],j in (0,3),angle=66)
    lit(w,(.0,4.426,4.94),(0.,7.402,2.346),743,7.1,'ffd9ab',[3.429,.396])
    lit(w,(-1.562,3.167,2.831),(-1.749,5.923,1.371),263,4.65,'ffeacc',[1.881,1.271],True)
    lit(w,(1.266,5.782,3.896),(.47,2.673,1.278),689,5.821,'91dbff',[1.89,1.04])
    for p in [(-4.079,6.744,.01),(4.124,6.789,.01),(5.451,-9.852,.011),(-4.869,-8.956,.014)]:
        item(w,'Foliage',p,int(p[1]*23),1.286,.59)
    # A matching set of lifts, call panel and tactile marks.
    box(m,(-9.971,11.641,2.921),(10.377,4.716,5.851),'VShade','93847b',.062,True)
    for i,x in enumerate([-12.491,-8.381]):
        R=here(F,(x,9.349,0.))
        for s in (-1.,1.):
            R.box(m,(s*1.148,-.162,1.586),(.142,.358,3.166),'VBrass','ceaa74',bevel=.023)
            R.box(m,(s*.526,-.108,1.46),(1.042,.138,2.928),'VInox','958676',bevel=.013)
            R.box(m,(s*.522,-.18,1.466),(.948,.009,2.826),'Metal','898581')
            R.box(m,(s*.522,-.192,.391),(.996,.021,.044),'VBrass',brass)
            R.box(m,(s*1.274,-.152,1.576),(.033,.037,3.138),'VLace','fff3c5')
        R.box(m,(0.,-.163,3.025),(2.428,.35,.219),'VBrass','b0886d',bevel=.021)
        R.box(m,(0.,-.352,3.032),(.883,.066,.186),'VPlastic','1d2333',bevel=.024)
        label(m,R,(0.,-.397,3.032),'28   ▼' if i else '01   ▲',.171,'8bfff4',.582,True)
        for j in range(6):R.box(m,(0.,-.696-.05*j,.012),(1.854,.031,.019),'VBrass','997956')
        lit(w,R.pt(0.,-1.528,3.938),R.pt(0.,-.141,.273),703,5.237,'ffe0bc',[1.92,.34],R=Frame((0.,0.,0.)))
    R=here(F,(-6.327,9.174,0.))
    R.box(m,(0.,0.,1.436),(.229,.19,.717),'VInox','433b33',bevel=.031)
    R.tube(m,(0.,-.087,1.359),(0.,-.129,1.359),.058,'VLace',teal,32)
    label(m,R,(0.,-.114,1.576),'▼',.102,'ffffc8',lit=True)
    label(m,R,(.0,-.111,2.32),'回 沧 白 路',.205,cream,1.341,True)
    label(m,R,(.0,-.111,2.868),'28',.542,'fbdfb1',.867,True)
    item(w,'Foliage',(-14.532,8.388,.014),-128,1.589,.527)
    view(w,'Front',(-1.362,-4.47,1.543),(-.116,5.517,2.532),68.)
    view(w,'Logotype',(3.697,.959,1.628),(.456,5.237,1.86),62.)
    view(w,'Door',(-8.67,3.651,1.653),(-8.461,9.121,1.751),72.)
    view(w,'Atrium',(-8.27,7.322,1.693),(.112,1.137,1.781),79.)
    w.cams.append(dict(id='VCurtain',loc=inside(1.05,-14.762,1.741),aim=[160.46,-161.319,54.81],hfov=74.))
    w.cams.append(dict(id='VCrown',loc=[53.,32.,150.26],aim=[33.,100.,142.618],hfov=47.73))


from vdesign import screen,path as poster
def speaker(m,R,p,s=1.):
    G=here(R,p)
    def pt(x,y,z):return(x*s,y*s,z*s)
    G.box(m,pt(0,0,.172),pt(.214,.241,.344),'VPlastic','24252a',bevel=.024*s)
    G.box(m,pt(0,-.122,.15),pt(.193,.013,.29),'Metal','373433',bevel=.006)
    for z,r in [(.121,.079),(.266,.031)]:
        for y,rad,c in [(-.127,r,'16151b'),(-.135,r*.87,'af8253'),(-.146,r*.784,'312f2e'),(-.151,r*.37,'181b1c')]:
            G.tube(m,pt(0,y+.008,z),pt(0,y,z),rad*s,'VPlastic',c,26)
    G.box(m,pt(.074,-.124,.316),pt(.014,.013,.004),'VLace',teal)
def display(m,R,p,b,k):
    G=here(R,p)
    z=b*.417;h=b*.507
    G.box(m,(0.,0.,b*.009),(b*.403,b*.271,b*.017),'VInox','393a3b',bevel=.005)
    G.box(m,(0.,.032,z*.5),(.066,.032,z),'VInox','747371',bevel=.006)
    G.box(m,(0.,0.,z),(b,.045,h+.023),'VPlastic','11141a',bevel=.013)
    screen(m,G,(0.,-.024,z+.004),b-.024,h-.008,k)
    G.box(m,(-.446*b,-.024,z-.5*h-.003),(.012,.003,.002),'VLace',teal)
    G.box(m,(0.,.022,z),(.16,.06,.134),'VInox','63666c',bevel=.018)
def keys(m,R,p,c='273038',f=.976):
    A=here(R,p)
    A.box(m,(0.,0.,.012),(.396*f,.143*f,.024),'VPlastic',c,bevel=.009)
    for j in range(5):
        for i in range(15):
            if j==0 and i in range(5,10):continue
            sp=j==0 and i==4
            A.box(m,((i-7+(2.5 if sp else 0.))*.0254*f,(-2.+j)*.0256*f,.026),
                  ((.149 if sp else .0219)*f,.022*f,.009),'VPlastic',('535457' if j else '434249') if i!=13 or j!=2 else 'ba6937')
    m.orb(A.pt(-.292,0.,.016),(.034,.061,.021),'VPlastic','3c3b39',14,9)
def table(m,R,b,d,h=.761):
    for i in (-1.,1.):
        x=(b*.5-.196)*i
        R.box(m,(x,0.,.37),(.074,d-.131,.735),'VShade','b39780',bevel=.013)
        R.box(m,(x,0.,.027),(.129,d-.083,.054),'VBrass',brass,bevel=.009)
        R.box(m,(x,0.,.71),(.097,d-.099,.057),'VBrass',brass)
    R.box(m,(0.,0.,h-.037),(b,d,.074),'VVein','ffe0b3',bevel=.022)
    R.box(m,(0.,0.,h-.067),(b+.005,d+.004,.012),'VBrass','e8c785')
    solid(m.world,(0.,0.,h*.5),(b-.032,d-.037,h),R)
def chairmesh(w):
    m=w.mesh('Vanso_TaskSeat','Vanso',auto=False,cull=41.)
    R=Frame((0.,0.,0.))
    for j in range(5):
        P=here(R,delta=j*72.)
        P.box(m,(.148,0.,.095),(.306,.042,.035),'VInox','999794',bevel=.013)
        P.tube(m,(.294,-.024,.044),(.294,.024,.044),.043,'VPlastic','343639',16)
        P.tube(m,(.294,-.027,.044),(.294,.025,.044),.018,'Metal','7c8082',16)
    m.tube((0.,0.,.061),(0.,0.,.222),.056,'VPlastic','2c2b2a',12)
    m.tube((0.,0.,.149),(0.,0.,.424),.033,'VInox','acaaa7',16)
    stadium(m,R,(0.,.0,.41),.473,.43,.084,.089,'VPlastic','22252a')
    stadium(m,R,(0.,-.025,.476),.487,.473,.092,.103,'VSuede','536064')
    m.beam((0.,.116,.396),(0.,.237,.476),.113,'VInox','bdbbb4',.054)
    m.beam((0.,.237,.476),(0.,.313,.893),.094,'VInox','bdbbb4',.046)
    for s in (-1.,1.):
        m.beam((.217*s,0.,.375),(.271*s,.04,.687),.045,'VPlastic','262729',.039)
        stadium(m,R,(s*.269,-.029,.694),.071,.291,.038,.031,'VPlastic','383a3d',6)
    # A slung mesh back with sprung side members, curved in two directions.
    def mesh(x,z):
        return (x*.242*(.976+.109*z),.218+.076*z+.024*cos(z*2*pi)-.066*x*x,.523+.596*z-.025*x*x)
    for j in range(16):
        v0=j/16;v1=(j+1)/16
        for k in range(16):
            u0=k/8.-1.;u1=(k+1)/8.-1.
            a,b,c,d=mesh(u0,v0),mesh(u1,v0),mesh(u1,v1),mesh(u0,v1)
            m.quad(a,b,c,d,'VSuede','544c48')
            m.quad(add(a,(0,.007,0)),add(d,(0,.007,0)),add(c,(0,.007,0)),add(b,(0,.007,0)),'VSuede','493f3c')
        for side in (-1.,1.):m.tube(mesh(side,v0),mesh(side,v1),.017,'VPlastic','353332',8,caps=False)
        for u in (0.,1.):m.tube(mesh(v0*2-1.,u),mesh(v1*2-1.,u),.017,'VPlastic','353332',8,caps=False)
    w.freeze(m)
def taskseat(w,R,p,ang=0.,scale=1.):
    R.place(w,'Vanso_TaskSeat',p,scale,ang)
    solid(w,(p[0],p[1],p[2]+.44*scale),(.495*scale,.449*scale,.864*scale),here(R,delta=0.))
def sounddesk(w,m):
    # Nearfield studio on the western side. A short reach from the public aisle to the recorder.
    for j,(x,y,b,yaw) in enumerate([(-8.286,-5.352,4.31,180.),(-10.216,-.878,4.074,0.),(-10.216,.271,4.074,180.)]):
        R=here(F,(x,y,.014),yaw)
        table(m,R,b,1.047)
        if not j:
            display(m,R,(.034,.158,.766),1.371,0)
            display(m,here(R,(-1.225,.037,.766),-13.),(0,0,0),.941,4)
            for px in (-1.941,1.821):speaker(m,R,(px,.059,.763),1.138)
            item(w,'Tape',(1.371,.159,.767),-93,1.137,R=R)
            keys(m,R,(.241,-.228,.766))
            board=here(R,(-1.216,-.286,.767))
            board.box(m,(0.,0.,.027),(.699,.289,.054),'VPlastic','1f2228',bevel=.016)
            for k in range(13):
                u=(k-6.)*.048
                board.box(m,(u,.012,.056),(.006,.201,.005),'Metal','0b0d12')
                board.box(m,(u,.063*sin(k*2.887),.061),(.018,.029,.011),'Enamel','dec89e')
                for t in range(2+(k*13)%7):
                    board.box(m,(u-.013,.113-.018*t,.056),(.008,.012,.003),'VOpal',teal if t<6 else 'ff8f37')
            taskseat(w,R,(-.411,-.991,.0),174.)
            cup(m,R,(.713,.119,.765))
            item(w,'Notes',(1.354,-.218,.765),90.,.738,R=R)
            # The in-game field recorder waits on the open half of the desk.
            prop=w.mesh('Vanso_Deck','Inventory',origin=(0.,0.,0.),nanite=False,gi=False,auto=False,tag='Move_recorder',cull=32.)
            prop.box((0.,0.,.028),(.119,.198,.056),'VPlastic','202630',bevel=.013)
            prop.box((0.,-.009,.059),(.083,.079,.007),'VOpal','54b9b3',bevel=.003)
            for v in (-1.,1.):
                prop.tube((-.021*v,.077,.034),(.048*v,.152,.034),.027,'VInox','a0998a',16)
                prop.tube((.036*v,.138,.034),(.052*v,.157,.034),.028,'Metal','353638',16)
            prop.tube((.013,-.073,.055),(.013,-.073,.067),.013,'VLace','ed4629',22)
            R.place(w,prop,(.631,-.361,.779),1.,12.);w.freeze(prop)
        else:
            for i in (-1.,1.):
                P=here(R,(.969*i,0.,.763))
                display(m,P,(.0,.191,0.),.961,3*j-1 if i<0 else 0 if j==1 else 7)
                keys(m,P,(.063,-.287,0.))
                item(w,'Angle',(-.814,.192,0.),-98,.716,R=P)
                if i>0:item(w,'Flower',(.735,.174,0.),109,1.03,R=P)
                else:cup(m,P,(.622,-.156,.0))
                taskseat(w,R,(i*.989,-.894,.0),180.+17*i,.981)
        pendants(w,m,R,(0.,0.,2.292),5.233,.876,2,2.321)
        lit(w,(0.,-.328,3.081),(0.,-.3,.81),862,4.513,'ffecd6',[2.956,.286],True,R)
    lit(w,(-5.294,-4.067,3.86),(-6.71,-3.9,.5),791.,5.851,'c3e5fc',[1.661,.581],False)
    for x in [-13.51,-11.938,-7.819]:
        item(w,'Foliage',(x,-8.663,.015),-99+x*3,1.11,.591)
    # Listening banquette, sliding felt screens, side cabinets and a tape archive.
    R=here(F,(-13.783,-3.08,.009),90.)
    box(m,(0.,.39,.387),(5.017,.731,.774),'VShade','f0c28c',.016,True,R)
    for i in range(8):
        x=(i-3.5)*.62
        R.box(m,(x,.017,.41),(.608,.027,.657),'VOak','dabe9f',bevel=.009)
        R.box(m,(x+.159,-.007,.646),(.125,.027,.014),'VBrass',brass)
        for j in range(13):
            h=.192+.081*abs(sin(x*3.41+.8*j))
            u=x-.271+.0421*j
            R.box(m,(u,.225,.775+h*.5),(.039,.277,h),'Panel',('e1ceb7','5c7068','c2aa81','af7b50','262632')[(j+i*3)%5])
            R.box(m,(u,.084,.833),(.033,.011,.021),'VBrass','d6b184')
    for i in range(13):
        x=(i-6)*.372
        R.box(m,(x,.372,1.921),(.331,.113,1.528+.226*sin(i*2.317)),'VSuede','64645c' if i%3 else 'b89368',bevel=.043)
    logo(m,R,(0.,.252,2.038),.391,.081,'Filament','ffebc3')
    label(m,R,(0.,.226,1.531),'声 音 采 集 室',.173,'eeefe8',1.521,True)
    view(w,'Wave',(-5.811,-2.517,1.521),(-8.244,-5.307,1.043),66.)
    view(w,'Desk',(-5.518,-7.322,1.772),(-9.227,-.983,1.178),75.6)


def meeting(w,m):
    gm=w.mesh('Vanso_Partition','Vanso',origin=ORIGIN,nanite=False,shadow=False,gi=False,cull=61.)
    # Three etched-glass returns. Doorway is open and 2.29 m clear of the curator.
    for x,y,t,b in [(7.344,-7.229,90.,6.711),(7.344,-.504,90.,2.136),
           (10.831,2.879,180.,7.139),(10.886,-10.616,0.,7.199)]:
        R=here(F,(x,y,.0),t)
        n=round(b/1.211)
        for j in range(n+1):
            u=(j/n-.5)*b
            R.box(m,(u,0.,2.089),(.034,.141,4.156),'VBrass','ae987c',bevel=.007)
        for h in (.114,4.037):
            R.box(m,(0.,0.,h),(b+.052,.139,.137),'VShade','ad9888')
        R.quad(gm,-.5*b,.5*b,.084,4.105,0.,'Vitrine',tone('a4c2be',1.,24))
        for h in [1.057,1.126,1.467]:
            R.quad(gm,-.498*b,.498*b,h,h+.011,-.019,'Vitrine',tone('f4f1ed',1.,155))
        solid(w,(0.,0.,2.061),(b,.141,4.121),R)
    # Shared oak table and recessed conference loudspeaker.
    A=here(F,(10.823,-3.921,.015),90.)
    stadium(m,A,(0.,0.,.728),6.29,1.852,.091,.932,'VOak','d1b390')
    stadium(m,A,(0.,0.,.668),6.23,1.789,.037,.891,'VBrass','c2a27a')
    solid(w,(0.,0.,.387),(5.912,1.716,.771),A)
    for i in (-1.,1.):
        A.tube(m,(1.867*i,0.,.0),(1.867*i,0.,.697),.376,'VShade','a0938a',36,.251)
        A.tube(m,(1.867*i,0.,.0),(1.867*i,0.,.072),.394,'VBrass','b69571',36)
        for j in range(5):
            x=(j-2.)*1.052
            taskseat(w,A,(x,i*(1.338+.107*cos(j*3+i)),0.),(0. if i>0 else 180.)+10.*sin(j*3+i),.988)
            if j%2==0:cup(m,A,(x+.239,.591*i,.776),.116,'725745' if i<0 else '295252')
            if (i==1. and j==3) or (i==-1 and j==1):item(w,'Notes',(x-.125,.532*i,.777),78+9*i,.866,R=A)
    for x in [-1.81,0.,1.81]:
        A.tube(m,(x,0.,.777),(x,0.,.814),.139,'VInox','555554',32)
        A.tube(m,(x,0.,.819),(x,0.,.826),.123,'VPlastic','292b2b',32)
        A.tube(m,(x,0.,.827),(x,0.,.831),.029,'VLace',teal,18)
    for y in (-.593,.593):
        box(m,(0.,y,2.873),(5.98,.084,.124),'VBrass',brass,.019,False,A)
        box(m,(0.,y,2.801),(5.89,.067,.031),'VLace',cream,.009,False,A)
        for x in (-2.36,2.36):A.tube(m,(x,y,2.91),(x,y,4.15),.008,'Metal','685c49')
        lit(w,(0.,y,2.763),(0.,y,.74),755,4.44,'fff4e1',[3.821,.236],True,A)
    R=here(F,(10.927,2.547,.0))
    box(m,(0.,.098,2.014),(5.762,.279,4.039),'VShade','b3b1ac',.038,True,R)
    for j in range(53):
        R.box(m,((j-26)*.106,-.099,2.048),(.064,.103,4.091),'VOak','b89a76')
    box(m,(0.,-.186,2.082),(3.821,.135,2.213),'VPlastic','23242a',.059,False,R)
    screen(m,R,(0.,-.259,2.111),3.716,2.086,6)
    logo(m,R,(0.,-.155,3.653),.256,.04)
    label(m,R,(.0,-.189,.567),'嘉 陵  ·  会 议 室',.137,cream,1.886,True)
    item(w,'Clock',(-2.409,-.229,2.302),-90.,1.023,R=R)
    box(m,(7.331,-3.727,1.696),(.091,.811,.869),'VShade','bbb6af',.031)
    label(m,here(F,(7.274,-3.727,1.756),-90.),(0.,0.,0.),'嘉陵',.249,'efcca1',.539,True)
    # Photo wall is connected to PhotoStep in SCStory. The exhibition only changes on delivery.
    R=here(F,(8.073,3.977,0.),180.)
    box(m,(0.,0.,2.089),(6.905,.424,4.183),'VChalk','fff2dc',.051,True,R)
    for j in (-1,1):
        R.box(m,(j*3.219,-.241,2.05),(.081,.105,4.08),'VBrass',brass)
    box(m,(0.,-.262,2.092),(4.876,.114,2.849),'VBrass','ca9e6d',.018,False,R)
    box(m,(0.,-.325,2.092),(4.812,.039,2.793),'VPlastic','eeebe0',.019,False,R)
    picture=w.mesh('Vanso_Cover','Exhibition',origin=R.o,nanite=False,gi=False,tag='Move_GalleryPrint',cull=39.)
    w.mat(spec('VExhibit',poster,rough=.345,metal=.043,glow=.526,two=True,kind='album'))
    G=Frame(R.pt(0.,-.364,2.107),R.angle)
    l=.5*4.553;v=.5*2.561
    picture.quad(G.pt(l,0.,-v),G.pt(-l,0.,-v),G.pt(-l,0.,v),G.pt(l,0.,v),'VExhibit','ffffff',
                 uv=[(.001,.999),(.999,.999),(.999,.001),(.001,.001)],front=G.front())
    w.freeze(picture)
    label(m,R,(0.,-.243,3.791),'Vanso   ·   窗边的座位',.202,'493427',3.816,False)
    label(m,R,(0.,-.24,.421),'江与灶    /    当期展映',.148,'402a1d',2.457)
    for x in (-1.388,1.388):
        lit(w,(x,-1.836,3.93),(x,-.36,2.071),491.,3.996,'fff2d2',[1.112,.232],False,R)
    view(w,'Gallery',(7.174,9.629,1.615),(8.571,4.311,1.96),73.)
    view(w,'Board',(8.078,-8.693,1.59),(11.169,1.75,1.394),65.)
    view(w,'Glass',(4.827,-6.922,1.623),(10.521,-.892,1.438),81.)
    w.freeze(gm)
def lounge(w,m):
    # Panoramic desk at the clipped Cangbai frontage. Keep this cut-through and the aim ray clear.
    A=here(F,(.17,-13.835,.013),180.)
    table(m,A,7.825,1.192)
    for i,x in enumerate([-2.961,-1.022,.956,2.912]):
        if i!=1:taskseat(w,A,(x,-1.056,0.),184.+i*8.,.96)
        else:taskseat(w,A,(x-.964,-1.442,0.),139.,.915)
        B=here(A,(x,.0,.767))
        if i!=1:
            display(m,B,(0.,.171,0.),.891,1+i)
            keys(m,B,(0.,-.265,0.),'353333',.936)
            item(w,'Angle',(.643,.19,.0),-75,.614,R=B)
        else:
            item(w,'Notes',(.117,-.156,0.),105.,.856,R=B)
            cup(m,B,(-.306,-.124,.0))
            B.box(m,(.0,.443,.082),(.548,.097,.153),'VBrass','d6b17a',bevel=.016)
            label(m,B,(0.,.386,.079),'周岚',.087,'302319',.291)
        item(w,'Flower',(-.701,.357,.0),108*i,.794,R=B)
    pendants(w,m,A,(0.,-.166,2.581),6.964,.889,4,1.993)
    lit(w,(0.,-12.872,3.198),(0.,-13.614,.412),834.,4.731,'ffddba',[3.812,.276],True)
    view(w,'Window',(.612,-8.388,1.703),(.737,-13.868,1.339),75.)
    # Window bar and open lounge on the opposite side of the conference room.
    A=here(F,(11.128,-16.644,.021))
    table(m,A,5.31,.89)
    for i in range(5):
        x=(i-2.)*1.04
        item(w,'Bar',(x,.811+.126*cos(i*2),0.),i*68,.96,.806,A)
        if i in (0,2,3):cup(m,A,(x,-.018,.767))
    pendants(w,m,A,(0.,.09,2.489),5.16,1.07,3,1.613)
    lit(w,(11.031,-15.432,3.633),(10.73,-16.482,.748),827.,5.266,'ffcca1',[3.346,.633],True)
    # This wing has a river view and the east bay looks towards Qiansimen.
    for piece,p,rot,sz in [
        ('Bench',(10.739,10.469,.017),-90.,.911),('Soft',(13.031,8.711,.014),181.,.871),
        ('Soft',(12.78,6.668,.014),139.,.89),('Table',(10.512,8.293,.016),0.,1.036),
        ('Arm',(8.411,7.871,.017),19.,.962),('Foliage',(13.741,10.924,.018),-115.,1.391),
        ('Foliage',(6.07,8.817,.016),-42.,1.43),('Foliage',(14.088,-12.524,.016),44.,1.737),
        ('Arm',(-3.827,-5.018,.016),-171.,.831),('Seat',(-3.91,-6.391,.018),81.,.728),
        ('Arm',(-4.131,-7.684,.019),128.,.883),('Arm',(4.276,-6.861,.015),78.,.957),
        ('Arm',(4.043,-4.141,.016),-118.,.928),('Seat',(4.021,-5.546,.019),-71.,.798)]:
        item(w,piece,p,rot,sz,.621 if piece=='Foliage' else .833)
    item(w,'Notes',(10.629,8.369,.401),44.,.872)
    item(w,'Vase',(10.287,8.564,.399),-35,.916)
    cup(m,F,(10.306,7.991,.402))
    cup(m,F,(4.048,-5.587,.414))
    item(w,'Vase',(-3.917,-6.479,.376),0.,.988)
    for x,y in [(10.381,8.018),(-3.827,-6.418),(4.012,-5.383)]:
        lit(w,(x,y,3.489),(x,y,.813),473,4.432,'ffe1c6',[1.12,1.115])
    view(w,'Rest',(8.854,5.128,1.509),(10.78,10.61,1.263),68.)
    # East counter, built-in brewing area and a small staffed tea point.
    R=here(F,(13.631,-13.846,.01),-90.)
    box(m,(0.,0.,.47),(3.416,.887,.944),'VShade','e0d5b8',.019,True,R)
    box(m,(0.,0.,.956),(3.552,.938,.086),'VStone','d3cfc6',.022,False,R)
    for i in range(5):
        u=(i-2)*.661
        R.box(m,(u,-.464,.526),(.646,.051,.78),'VVein','a67254',bevel=.009)
        R.box(m,(u,-.498,.771),(.35,.043,.028),'VBrass',brass,bevel=.011)
        cup(m,R,(u,-.241,1.001),.139,'284649')
    A=here(R,(.74,.0,1.0))
    A.box(m,(0.,.149,.251),(.724,.316,.506),'Metal','3e3634',bevel=.034)
    A.box(m,(0.,-.088,.497),(.783,.526,.257),'VInox','9a9283',bevel=.041)
    A.box(m,(0.,-.04,.019),(.693,.506,.042),'Metal','373737',bevel=.014)
    for u in (-1.,1.):
        A.tube(m,(u*.183,-.182,.314),(u*.183,-.182,.383),.061,'VBrass',brass,16)
        A.tube(m,(u*.178,-.393,.546),(u*.178,-.34,.546),.037,'VPlastic','222222',16)
    item(w,'Flower',(-1.159,.092,.997),0.,1.672,R=R)
    lit(w,(0.,-1.,3.303),(0.,0.,.873),579,4.35,'ffe5c4',[2.001,.415],False,R)


def fieldkit(w,m):
    # The case handle shares the existing tracked 37.1 cm grip point with the hero.
    k=w.mesh('Vanso_FieldCase','Inventory',auto=False,tag='Move_camCase',nanite=False,gi=False,cull=43.)
    for y,d,ma,c in [(-.047,.091,'VPlastic','242b36'),(.047,.091,'VPlastic','29323b'),(.0,.021,'VInox','737d7c')]:
        k.box((.0,y,.151),(.394,d,.297),ma,c,bevel=.021)
    for x in (-.151,.151):
        k.box((x,0.,.15),(.033,.196,.301),'VInox','3e434c',bevel=.012)
        for s in (-1,1):
            for t in (.025,.268):k.tube((x,s*.093,t),(x,s*.102,t),.0063,'Metal','968777',14)
        k.box((x,0.,.293),(.062,.097,.041),'Metal','645f56',bevel=.013)
    for y,a in [(-.094,0.),(.094,180.)]:
        B=Frame((0.,y,.156),a)
        logo(k,B,(0.,0.,0.),.051,.004,'Enamel','eeefea','VBrass','b29362')
        B.box(k,(0.,-.002,-.053),(.19,.005,.007),'VOpal',teal)
    for x in (-.094,.094):k.tube((x,0.,.291),(x,0.,.37),.01,'VInox','645d51',12)
    k.tube((-.103,.0,.371),(.103,.0,.371),.012,'VHide','414448',20)
    F.place(w,k,(-.476,4.697,1.037),1.,5.);w.freeze(k)
    # Head frame local X points forward. Elastic webbing follows the animated head bone.
    k=w.mesh('Vanso_HeadCamera','Inventory',auto=False,tag='Move_headcam',nanite=False,gi=False,cull=38.)
    for j in range(96):
        t=j*pi/48;u=t+pi/48
        def band(a,z,dist):
            return (.016+(.0996+dist)*cos(a),(.092+dist)*sin(a),.016+.093+(z-.093)*.771+.009*cos(a))
        for h,d,ma,c,r in [(.093,.036,'VSuede','202023',.004),(.080,.002,'VInox','444448',.0045),(.105,.002,'VInox','505053',.0045)]:
            z=h-d*.5
            k.quad(band(t,z,r),band(u,z,r),band(u,z+d,r),band(t,z+d,r),ma,c)
            if d>.01:
                k.quad(band(t,z+d,r),band(u,z+d,r),band(u,z+d,-.003),band(t,z+d,-.003),ma,c)
                k.quad(band(t,z,-.003),band(u,z,-.003),band(u,z,r),band(t,z,r),ma,c)
    k.box((.117,.0,.119),(.025,.062,.041),'VPlastic','252629',bevel=.008)
    k.box((.138,.0,.118),(.026,.054,.038),'VPlastic','11151c',bevel=.006)
    k.box((.152,.0,.117),(.006,.048,.035),'VInox','4b534f',bevel=.0026)
    for x,r,ma,c in [(.153,.018,'VPlastic','191e23'),(.159,.016,'VInox','5d5b51'),(.162,.014,'VPane','244154'),(.165,.011,'VPane','173842')]:
        k.tube((x-.005,.007,.122-(x-.153)*.761),(x+.002,.007,.117-(x-.153)*.761),r*.809,ma,c,36)
    k.tube((.15,-.016,.12),(.157,-.016,.12),.0028,'VLace','ff4238',14)
    for s in (-1,1):
        k.box((.016,s*.096,.108),(.037,.008,.03),'VPlastic','303032',bevel=.0029)
        k.tube((.012,s*.099,.11),(.012,s*.103,.11),.009,'Enamel','48a498',18)
    w.place(k,(119.98,2.266,-45.),0.,.01);w.freeze(k)
    # V01 exhibition plinth and a freestanding title screen alongside the robot.
    R=here(F,(4.31,2.689,.012),-26.)
    for z,h,r,ma,c in [(0.,.066,.821,'VShade','b2a389'),(.064,.031,.806,'VLace',teal),(.092,.058,.827,'VBrass',brass),(.15,.027,.802,'VStone',stone)]:
        R.tube(m,(.0,.0,z),(.0,.0,z+h),r,ma,c,72)
    # The plinth is walkable after the prize has been collected.
    solid(w,(.0,.0,.084),(1.392,1.392,.174),R)
    R.box(m,(-.816,.176,.659),(.058,.082,1.318),'VInox','47464b')
    R.box(m,(-.816,-.006,1.114),(.46,.083,.623),'VShade','968569',bevel=.024)
    label(m,R,(-.815,-.057,1.206),'V 01',.158,'b6ffe9',.342,True)
    label(m,R,(-.815,-.057,1.074),'Vanso',.107,'ffd596',.311,True)
    label(m,R,(-.815,-.058,.954),'ROBOTICS',.057,'fff0c8',.312)
    lit(w,(4.985,1.681,3.674),(4.382,2.678,.866),761.,4.371,'c5edff',None,True,angle=27)
    lit(w,(3.126,4.292,2.661),(4.377,2.678,1.32),377.,3.94,'5ddde1',[.231,.741])
    view(w,'Model',(2.689,-.581,1.541),(4.317,2.687,1.156),55.)
    view(w,'Kit',(-.683,3.726,1.664),(-.435,4.71,1.246),39.)
def studio(w,t,g):
    materials(w)
    if not poster.exists():
        from vdesign import emit
        emit()
    w.mat(spec('VMedia',poster,rough=.186,metal=.079,glow=.87,two=True,kind='exhibit'))
    loadprops(w)
    m=floorplate(w,t,g)
    chairmesh(w)
    reception(w,m);sounddesk(w,m);meeting(w,m);lounge(w,m);fieldkit(w,m)
    # A double brass guide follows the central route from the lift to the river view.
    for s in (-1.,1.):
        for x0,y0,x1,y1 in [(-7.331,7.601,-5.814,4.28),(-5.814,4.28,-2.916,1.621),(-2.916,1.621,0.,-.926),(.0,-.926,.0,-11.442)]:
            a=(x0+s*.087,y0,.014);b=(x1+s*.087,y1,.014)
            F.beam(m,a,b,.017,'VBrass','cca271',.006)
    w.freeze(m)
    print('Vanso studio placed',len(w.colliders),'colliders',flush=True)
def review():
    from neighbour import tower,skyline,counter,plant_equipment
    from streets import detail_materials
    from lettering import letters
    w=World('VLab')
    counter(w)
    plant_equipment(w)
    detail_materials(w)
    w.mat(spec('Office',rough=.269,metal=.283,glow=.236))
    w.mat(pbr('WashedStone','concrete_tile_facade',3.186,strength=1.41,rough=.546,glow=.579))
    w.mat(pbr('RibStone','grey_plaster',2.791,strength=1.852,rough=.624,glow=1.01))
    t=next(a for a in skyline() if a['key']=='809713486')
    tower(w,t)
    atlas.save('Directory');w.save()
    import access,vstory
    env=access.Envelope(w.colliders)
    for p in liftpoints()+[r['p']for r in vstory.staff()]+[inside(-7.39,-3.394),inside(1.09,-12.68),inside(-.49,3.52),inside(1.90,3.59)]:
        print('Spacing',np.round(p,2),env.margin(p))
if __name__=='__main__':review()

