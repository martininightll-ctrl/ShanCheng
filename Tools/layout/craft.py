"""River-front joinery and tiled roofs, based on N04, D16, D14 and N08.
Panel modules use a left-handed frame: +X runs across the panel, -Y looks outwards."""
from scgeom import *
from lettering import text,plaque
WHITE='ffffff';OAK='d7bba1';ROSY='e59e72';BLACKWOOD='80634d'
VARNISH='e5bd94';PINE='a88461';GOLD='eead57';DULLGOLD='b88950'
UP=(0,0,1);OUT=(0,-1,0)
def bezier(a,b,c,t):return mix(mix(a,b,t),mix(b,c,t),t)

class Frame:
    def __init__(self,p,ang=0):
        self.o=p;self.angle=ang
        t=radians(ang)
        self.x=(cos(t),sin(t),0);self.y=(-sin(t),cos(t),0);self.z=UP
    def pt(self,x,y,z):
        return (self.o[0]+x*self.x[0]+y*self.y[0],self.o[1]+x*self.x[1]+y*self.y[1],self.o[2]+z)
    def at(self,p):return self.pt(*p)
    def box(self,m,p,dims,mat,tint,omit='',bevel=0):
        m.box(self.at(p),dims,mat,tint,rot=self.angle,omit=omit,bevel=bevel)
    def beam(self,m,a,b,w,mat,tint,h=None,bevel=0):
        m.beam(self.at(a),self.at(b),w,mat,tint,h,bevel=bevel)
    def tube(self,m,a,b,r,mat,tint,n=10,r2=None,caps=True):
        m.tube(self.at(a),self.at(b),r,mat,tint,n,r2,caps)
    def place(self,w,name,p,sz=1.,rot=0):
        w.place(name,self.at(p),yaw=self.angle+rot,scale=sz)
    def front(self):return mul(self.y,-1)
    def quad(self,m,x0,x1,z0,z1,y,mat,tint,colors=None):
        m.quad(self.pt(x0,y,z0),self.pt(x1,y,z0),self.pt(x1,y,z1),self.pt(x0,y,z1),mat,tint,front=self.front(),colors=colors)

def roller(m,p,r,h,levels,mat,tint,n=24):
    """Turned piece with an interpolated radial profile, smooth tangents along every ring."""
    data=[(r*q,h*z) for z,q in levels]
    start=m.count
    for i,(radius,z) in enumerate(data):
        lo=max(0,i-1);hi=min(len(data)-1,i+1)
        r0,z0=data[lo];r1,z1=data[hi]
        for j,(c,s) in enumerate(circle(n)):
            direction=norm((c*(z1-z0),s*(z1-z0),r0-r1))
            rgba=col(tint(i,c,s) if callable(tint) else tint)
            m._v(add(p,(radius*c,radius*s,z)),direction,j/n,1-z/h,rgba)
            if i and j:
                a=start+(i-1)*(n+1)+j-1;b=a+1;d=a+n+1
                m.faces[mat].extend((a,b,d+1,a,d+1,d))
    m.count+=len(data)*(n+1)
def lantern(w,variant):
    name='Lantern_'+str(variant)
    m=w.mesh(name,'Joinery',auto=False,nanite=True,gi=False,cull=215.)
    round_lamp=variant in (1,3)
    a=.276 if round_lamp else .196
    h=.436 if round_lamp else .583
    mid=-h*.5-.072
    pts=[]
    for i in range(25):
        k=i/24
        x=(k-.5)*2
        q=(1.-.90*x*x)**(.55 if round_lamp else .28)
        if i%2==0:q*=.979
        pts.append((.5*x,q))
    def fn(i,c,s):
        p=(i/24-.5)*2
        intensity=(.57,.42,.94,.36)[variant]
        light=.52+.45*(1.-abs(p)**1.7)
        return tone(('ff2a0e','ec1711','ff9c30','ee2306')[variant],light,round(246*light*intensity))
    roller(m,(0,0,mid),a,h,pts,'Paper',fn,32)
    # Black lacquer hoops, turned brass caps and thread loop
    for s in (-1,1):
        top=mid+s*h*.5
        hp=a*pts[-1][-1]
        roller(m,(0,0,top),hp,.083,[(-.54,.85),(-.39,1.13),(-.25,1.16),(-.17,1.),(.14,1.),(.22,1.14),(.32,1.15),(.48,.77)],'Bronze','976036',22)
        m.tube((0,0,top-.016),(0,0,top+.016),hp*1.025,'Trace','dc9034',18)
        m.tube((0,0,top+s*.026),(0,0,top+s*.055),hp*.96,'Metal','552512',18,hp*.75)
    m.tube((0,0,-.028),(0,0,.115),.009,'Silk','bf5523',8)
    for j,(c,s) in enumerate(circle(16)[:-1]):
        prev=None
        for k,q in pts[::4]:
            pos=(a*q*c*1.012,a*q*s*1.012,mid+k*h)
            if prev:m.tube(prev,pos,.0029,'Bounce','a44618',4,caps=False)
            prev=pos
    tail=mid-h*.5-.055
    m.orb((0,0,tail-.032),.029,'Bronze','e69933',10,6)
    m.tube((0,0,tail-.05),(.021,0,tail-.171),.013,'Silk','951900',9,.041)
    for j,(c,s) in enumerate(circle(13)[:-1]):
        m.tube((0,0,tail-.05),(.023+.031*c,s*.034,tail-.169+.012*s),.004,'Diffuse','d93c06',4,.002,caps=False)
    w.freeze(m)

def lattice(w,variant):
    """One removable timber screen. Centre is (0,0,0), nominal width and height 1."""
    m=w.mesh('Carving_'+str(variant),'Joinery',auto=False,gi=False,cull=108 if variant!=4 else 150)
    dark='af7149' if variant<3 else '85502c'
    species='Beam' if variant in (0,1,3) else 'Lacquer'
    def seg(a,b,th=.015,dy=.033,y=0,c=dark,mat=species):
        x,z=a;u,v=b
        if abs(x-u)<.0001:
            if abs(v-z)>.0001:m.box((x,y,(z+v)*.5),(th,dy,abs(v-z)+th*.5),mat,c,omit='B')
        elif abs(v-z)<.0001:
            if abs(x-u)>.0001:m.box(((x+u)*.5,y,z),(abs(x-u)+th*.5,dy,th),mat,c,omit='B')
        else:m.beam((x,y,z),(u,y,v),th,mat,c,dy,up=(0,1,0))
    def path(pts,*args):
        for p,q in zip(pts,pts[1:]):seg(p,q,*args)
    def rect(x,z,a,b,t=.029,depth=.052,y=-.002):
        path([(x-a,z-b),(x+a,z-b),(x+a,z+b),(x-a,z+b),(x-a,z-b)],t,depth,y)
    rect(0,0,.488,.48,.023,.069)
    if variant in (0,1):
        # Key-fret pattern, repeating alternating square spirals
        n=5 if variant==0 else 3
        for i in range(n):
            a=-.454+(i+.5)*.908/n
            for s in [-1,1]:
                if variant==0:
                    pts=[(-.098,.38),(.062,.38),(.062,.09),(-.026,.09),(-.026,.236),(.019,.236)]
                    path([(a+s*u,s*v) for u,v in pts],.013,.041,-.002)
                else:
                    pts=[(-.15,.38),(.105,.38),(.105,.065),(-.042,.065),(-.042,.23),(.036,.23)]
                    path([(a+s*u,s*v) for u,v in pts],.018,.045,0)
        for u in (-.46,.46):seg((u,-.435),(u,.435),.011,.041,.001)
    elif variant==2:
        for s in [-1,1]:
            rect(0,0,.427,.425,.012,.029,.005)
            for z in (-.26,0,.26):
                seg((.29*s,z),(.45*s,z),.019)
            path([(.36*s,.42),(.36*s,.35),(.27*s,.35),(.27*s,.18),(.205*s,.18),(.205*s,-.18),(.27*s,-.18),(.27*s,-.35),(.36*s,-.35),(.36*s,-.42)])
            for x in (-.115,0,.115): seg((x,.41*s),(x,.25*s),.019)
        path([(-.21,0),(0,-.25),(.21,0),(0,.25),(-.21,0)],.026,.046,-.021)
        path([(-.15,0),(0,-.17),(.15,0),(0,.17),(-.15,0)],.016,.03,-.004)
    elif variant==3:
        # Tall door with fine orthogonal mullions and a cloud border
        for x in [-.425,-.32,-.24,-.12,0,.12,.24,.32,.425]:seg((x,-.46),(x,.46),.021,.042,.008)
        for z in [-.39,-.32,-.18,0,.18,.32,.39]:seg((-.46,z),(.46,z),.011,.039,.007)
        rect(0,0,.412,.382,.017,.054,-.011)
        for s in (-1,1):
            for q in (-1,1):
                rect(.356*s,.325*q,.094,.074,.015,.041,-.016)
    elif variant==4:
        for i in range(8):
            x=(i-3.5)*.115
            seg((x,-.46),(x,.46),.009,.029,.008)
        for z in (-.31,0,.31):seg((-.46,z),(.46,z),.03,.034,-.005)
    elif variant==5:
        for s in (-1,1):
            path([(-.47,s*.28),(-.24,s*.28),(-.24,s*.18),(-.09,s*.18),(-.09,s*.31),(.09,s*.31),(.09,s*.18),(.24,s*.18),(.24,s*.28),(.47,s*.28)],.024,.045,.01)
            for side in (-1,1):
                seg((.355*side,s*.28),(.355*side,0.),.023,.052,0.)
                seg((.17*side,s*.14),(.17*side,0.),.024,.044,0.)
        seg((-.17,0),(.17,0),.038,.054,0.)
        m.orb((0,-.019,0),(.041,.011,.077),'Bronze',GOLD,12,7)
    w.freeze(m)
def bracket(w):
    m=w.mesh('Bracket','Joinery',auto=False,gi=False,cull=170)
    for i in range(4):
        h=i*.101;d=.28+i*.197
        m.box((0,-d*.5,h),(.186,d,.103),'Beam',OAK,bevel=.013)
        m.box((0,-d+.051,h+.027),(.215,.05,.071),'Bronze','9f5a21',bevel=.009)
        m.box((0,-d*.84,h+.039),(.32+i*.184,.16,.10),'Lacquer','c89f7c',bevel=.013)
        for s in (-1,1):
            m.box((s*(.11+i*.095),-d*.84,h+.115),(.12,.167,.095),'Beam','be8d66',bevel=.01)
    m.beam((0,-.02,-.43),(0,-.58,.10),.134,'Lacquer',OAK,.18,bevel=.019)
    for s in (-1,1):
        for i in range(4):
            m.tube((s*.097,-.243-i*.168,.101*i+.04),(s*.11,-.243-i*.168,.101*i+.04),.027,'Bronze','c18a3a',9)
    w.freeze(m)
def lampstring(w,p,count=3,variant=1,scale=1.,step=.64):
    for i in range(count):
        w.place('Lantern_'+str(variant),add(p,(0,0,-step*scale*i)),yaw=26*i,scale=scale*(1.-i*.035))
def make_joinery(w):
    for i in range(4):lantern(w,i)
    for i in range(6):lattice(w,i)
    bracket(w)
    m=w.mesh('WarmBulb','Joinery',auto=False,nanite=False,gi=False,cull=115,shadow=False)
    m.orb((0,0,0),(.036,.036,.045),'Pearl','ffbd51',10,6)
    m.tube((0,0,.019),(0,0,.078),.025,'Bronze','745331',8)
    w.freeze(m)
    m=w.mesh('LampTip','Joinery',auto=False,gi=False,cull=175)
    for i,(z,z1,r,r2) in enumerate([(.0,.088,.119,.133),(.088,.13,.15,.18),(.13,.175,.173,.117),(.175,.24,.08,.051),(.24,.32,.06,.072),(.32,.59,.046,.005)]):
        m.tube((0,0,z),(0,0,z1),r,'Bronze' if i%2 else 'Trace','ac6335',14,r2)
    m.orb((0,0,.315),.072,'Lamps','ffb026',16,10)
    w.freeze(m)


def glow_line(m,a,b,r=.03,alpha=210,c='ffb531',mat='Strip',tube=False):
    rgba=tone(c,1.,alpha)
    if tube:m.tube(a,b,r,mat,rgba,7,caps=False)
    else:m.beam(a,b,r*1.82,mat,rgba,r*1.40,omit='LR')

def gable_fill(m,F,end,x,r,z0,top,flared=False,seed=0):
    # Outside wall under the gable. F.x points down the ridge.
    X=x*end; normal=mul(F.x,end)
    front=X+.02*end
    rgba=tone('e9b764',1.,76)
    ab=(F.pt(X,-r,z0),F.pt(X,r,z0))
    c=F.pt(X,0,z0+top)
    m.tri(*ab,c,'StuccoLight',rgba,[(0,1),(2*r/2.6,1),(r/2.6,0)],front=normal)
    F.beam(m,(front,-r,z0+.043),(front,r,z0+.043),.12,'Beam',VARNISH,.166)
    for u in (0.,-.365,.365,-.70,.70):
        h=top*(1-abs(u))
        if h<=.08:continue
        F.box(m,(front,u*r,z0+h*.5),(.116,.134 if u else .19,h),'Beam',OAK)
    for sign in (-1,1):
        F.beam(m,(front,sign*r,z0),(front,0,z0+top),.134,'Beam',OAK,.18)
    if top>1.32:
        F.box(m,(front,0,z0+top*.44),(.128,r*1.15,.091),'Lacquer',ROSY)
        if seed%3!=1:
            for sign in (-1,1):
                F.beam(m,(front,sign*.36*r,z0+.035),(front,sign*.20*r,z0+top*.435),.075,'Lacquer',VARNISH,.069)
    if flared:
        F.box(m,(front,0,z0+.064),(.211,2*r+.24,.145),'Lacquer','cfa47c')

def roof(m,p,L,D,H,style='long',rot=0,seed=1,hero=False,detail=1,accent=1.,gable=True):
    """A pair of concave tiled slopes, a rolled ridge, stepped bargeboards and upswept tips."""
    w=m.world;ra=random.Random(int(seed)*73+113)
    if style=='gable': L,D,rot=D,L,rot+90
    hip=style in ('hip','pavilion')
    F=Frame(p,rot)
    A=L*.5;B=D*.5
    k=min(.95,max(.25,H/2.43))
    over=min(.85,D*.109,L*.084)
    pull=min(.71*B,.54*A) if hip else 0.
    if style=='pavilion':pull=min(.964*A,.99*B)
    tip=(.71 if style=='pavilion' else .53 if hip else .23)*k
    sag=.19 if style!='pavilion' else .26
    def roofpos(s,u,v,z=0.):
        q=1.-v
        e=abs(u)**5.3
        return F.pt(u*(A-pull*v),s*(B+e*.24*k)*q,H*v*(1.-.50*q)+tip*e*q**2.35+max(0.,abs(u)-.84)**2*3.3*k*v+z)
    def crosspos(s,u,v,z=0.):
        return F.pt(s*(A-pull*v),u*(B+abs(u)**5.3*.24*k)*(1.-v),H*v*(1.-.50*(1.-v))+tip*(1.-v)**2.35+max(0.,v-.84)**2*3.3*k+z)
    def cinch(a,b,rad=.134,brown='ac8563',l=.86):
        m.beam(a,b,rad*2,'Lacquer',brown,rad*1.3,omit='LR')
        if accent>0:glow_line(m,add(a,(0,0,rad*.568)),add(b,(0,0,rad*.568)),rad*.254,clamp(int(228*l*accent)),'ffb82c')
    # Broad tile fields with consistent tangent alignment and raised tile courses
    for s in (-1,1):
        n=max(8,round(L/.76));layers=7 if detail>=1 else 5
        for j in range(layers):
            for i in range(n):
                u0=i*2/n-1;u1=(i+1)*2/n-1;v0=j/layers;v1=(j+1)/layers
                coords=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
                corners=[roofpos(s,u,v) for u,v in coords]
                uv=[(u*(A-pull*v)/2.1,v*B/2.1) for u,v in coords]
                m.quad(*corners,'Tiles','716861' if F.o[0]>117. and F.o[1]<42. else '948d85',uv,front=UP)
        # The dark fascia gives the amber contour a visible thickness.
        for i in range(n):
            a=roofpos(s,i*2/n-1,0.);b=roofpos(s,(i+1)*2/n-1,0.)
            m.beam(add(a,(0,0,-.109)),add(b,(0,0,-.109)),.255,'Beam',PINE,.217,omit='LR')
            m.beam(add(a,(0,0,-.215)),add(b,(0,0,-.215)),.262,'Lacquer','bc9066',.046,omit='LR')
            if accent>0:
                off=add(mul(F.y,s*.156),(0,0,-.046))
                glow_line(m,add(a,off),add(b,off),.041,clamp(round(215*accent)),'ffb747')
            # Rafter underside
            c,d=[add(roofpos(s,u,min(.98,(over+.53)/B)),(0,0,-.19)) for u in ((i+1)*2/n-1,i*2/n-1)]
            m.quad(add(a,(0,0,-.172)),add(b,(0,0,-.172)),c,d,'Lacquer','cfa875',front=(0,0,-1))
        n=max(8,round(L/(.20 if hero else .255 if detail else .39)))
        for i in range(n+1):
            u=2*i/n-1;a=roofpos(s,u,0.)
            direction=mul(F.y,s)
            streng=(.45+.55*ra.random())*accent
            if i%9!=0 and seed%5==2:streng*=.57
            if i%4==1:streng*=.58
            if i%9 in (3,4,5) and seed%4==1:streng*=.243
            if ra.random()<.097:streng*=.327
            # The practical runs in N08 and N09 form irregular banks. Many
            # ridges are almost black between the hot rows at the eaves.
            group=(seed*11+13*(i//9)+5*s+int(3.0*sin(.176*i+seed)))%19
            attic=.078 if seed in (63,70) else .22 if seed in (4,6,50,53) else .433 if seed in (13,31,28,7,11,30) else .792
            v2only=seed in (57,58,59,55,12,15,18)
            if v2only:attic=1.036
            circuit=1. if group<12 else .42 if group<15 else .17 if group<18 else .05
            disorder=.92+.353*sin(i*71.14+seed*2.611)*cos(i*1.428+2.*s)
            circuit*=max(.09,disorder)
            amber=('ff6510','ff7814','ff9e20','ffb826','ffad21','ffaf28','ffca43','ffa319')[(i+seed*13+int(6.74*sin(i+seed)))%8]
            if seed in (14,15,17,31,32,36,34,35) and i%5<2:amber='ff7317'
            # The prominent tiled fields alternate dark runs with warm sodium strips.
            if seed in (4,5,13,15,22,36,38,54,57,58,59,63,70):circuit*=.48
            if seed in (16,17,18,20,25,28,31,32,33,34) and (i%7 not in [0,4]):circuit*=1.254
            if seed in (27,29,35,37,52,54,56) and i%11<8:circuit*=.18
            if seed in (14,16,18,19,20,30,31,32,33,34,35,36,37,49,51,52,54):
                circuit*=.21 if (i+seed*5)%11 in (0,3,4,5,6,7,10) else .676
            elif seed in (7,8,9,10,11,12,13,23,24,25,26,27,28,29):
                circuit*=.537 if (i+seed)%13<9 else 1.03
            if F.o[0]>115. and F.o[1]<43. and F.o[2]<40.:
                if (seed*9+i//7+2*s)%6 in (0,4):circuit*=.027
                elif seed%3==0 or F.o[0]>151.:circuit*=.314
                else:circuit*=.638
                if not (i+seed)%5:amber='ffcd4a'
            strip=streng*attic*circuit*(.413 if s>0 and seed%3==0 else 1.)
            # Photo N08 shows banks of bright amber tubes with large black gaps.
            # Keep texture and displacement visible on the unlit portions.
            if 119.08<F.o[0]<176.4 and F.o[1]<42.866 and F.o[2]<39.49:
                pattern=(i//5+seed*7+4*s)%11
                if seed in (32,33,34,35,36,37,38,58):
                    strip*=.034 if pattern in [0,1,2,7] else .392
                    if pattern in [4,5,9] and s==-1:
                        strip=max(strip,(.627 if i%4!=2 else .418)*accent)
                elif seed in (14,15,16,17,18):
                    strip*=.14 if pattern not in (2,3,8) else .48
                    if seed==17 and i%17<8:strip=max(strip,.49*accent)
            elif 12.3<F.o[0]<95.2 and 11.927<F.o[1]<40.281 and F.o[2]<39.94:
                if (seed+i//7+3*s)%9 in [0,2,5] and s<0:strip=max(.291*accent,strip*1.163)
            if seed==253:strip*=.154
            # Tile ends and roll ridges. Place LEDs in alternating channels.
            if detail:
                m.tube(add(a,mul(direction,-.086)),add(a,mul(direction,.132)),.068,'Tiles','c4ac8d',8,.079,True)
                end=add(add(a,mul(direction,.137)),(0,0,.006))
                m.tube(end,add(end,mul(direction,.012)),.042,'Trace',tone('ffb63b',1,clamp(int(217*streng))),8,caps=False)
            if 126.<F.o[0]<179.1 and F.o[1]<42.866 and F.o[2]<39.49:
                # Leave larger dark tile areas between edge lights in the bridge view.
                strip*=.09 if (seed*13+i//6)%8 in (0,2,4,5,6) else .86
            steps=6 if hero else 4
            v=0.
            for k2 in range(steps):
                v2=(k2+1)/steps
                p1=roofpos(s,u,v,.018);p2=roofpos(s,u,v2,.018)
                if detail:
                    m.tube(p1,p2,.066,'Tiles','71685c' if F.o[0]>117. and F.o[1]<42. else '928778',6,r2=.066*(1.-.3*pull/A*v),caps=False)
                if accent and (i%2==0 or hero or s<0 or seed%3!=1) and strip>.007:
                    lift=(0,0,.087 if detail else .052)
                    var=(.61+.39*sin(i*13.121+k2*2.669))*(1.56 if k2==0 else .92 if k2<3 else .756)
                    watts=clamp(round(222*strip*var))
                    glow_line(m,add(p1,lift),add(p2,lift),.024 if hero else .021,watts,amber,'TileLED')
                v=v2
        for end in (-1,1):
            # Bargeboards and swept corner fins
            for i in range(7):
                a=roofpos(s,end,i/7,.103);b=roofpos(s,end,(i+1)/7,.103)
                cinch(a,b,.127,'d0b28e',.92)
                if not hip:
                    off=add(mul(F.x,end*.125),(0,0,-.171))
                    m.beam(add(a,off),add(b,off),.087,'Beam',OAK,.199,omit='LR')
                    if accent>0:
                        off=add(off,mul(F.x,end*.048))
                        glow_line(m,add(a,off),add(b,off),.026,clamp(round(184*accent)),'ffb335')
            if hip:
                base=roofpos(s,end,0.,.111)
                vector=norm(add(mul(F.x,end),mul(F.y,s)))
                bend=add(base,mul(vector,.411*k));high=add(bend,add(mul(vector,.225*k),(0,0,.57*k)))
                last=base
                for i in range(5):
                    b=bezier(base,bend,high,(i+1)/5)
                    cinch(last,b,.114-i*.019,'a89b6d',1.07)
                    last=b
    if hip:
        for end in (-1,1):
            # Hip triangles close off the ends and carry their own rounded soffits.
            spans=max(8,round(D/.74))
            for j in range(6):
                v=j/6;r=(j+1)/6
                for i in range(spans):
                    a=i*2/spans-1;b=(i+1)*2/spans-1
                    q=[(a,v),(b,v),(b,r),(a,r)]
                    if j==5:
                        m.tri(*[crosspos(end,x,y) for x,y in q[:3]],'Tiles','c4b292',[(x*B*(1-y)/2.1,y*pull/2.1) for x,y in q[:3]],front=UP)
                    else:
                        m.quad(*[crosspos(end,x,y) for x,y in q],'Tiles','dfc896',uv=[(x*B*(1-y)/2.1,y*pull/2.1) for x,y in q],front=UP)
            for i in range(spans):
                a=crosspos(end,i*2/spans-1,0.,-.099);b=crosspos(end,(i+1)*2/spans-1,0.,-.099)
                cinch(a,b,.147,'a96e42')
                off=mul(F.x,end*.148)
                if accent:glow_line(m,add(a,off),add(b,off),.03,clamp(int(198*accent)),'ffb637')
            n=max(6,round(D/.285))
            for i in range(n):
                u=i*2/n-1
                for j in range(5):
                    a=crosspos(end,u,j/5,.019);b=crosspos(end,u,(j+1)/5,.019)
                    if detail:m.tube(a,b,.059*(1.-j/5),'Tiles','caba96',6,r2=.059*(1.-(j+1)/5)*.97+.002,caps=False)
                    if accent and i%2==0:glow_line(m,add(a,(0,0,.063)),add(b,(0,0,.063)),.021,96,'ff941a','TileLED')
    elif gable:
        for end in (-1,1):
            gable_fill(m,F,end,A-over,B-over,-.18,H+.07,True,seed)
    # Ridge and ornaments
    a=F.pt(-A+pull,0,H+.095);b=F.pt(A-pull,0,H+.095)
    if L-2*pull>.1:
        m.tube(a,b,.162,'Tiles','c0b18a',14)
        if accent:glow_line(m,add(a,(0,0,.14)),add(b,(0,0,.14)),.042,clamp(round(232*accent)),'ffc754')
    if style=='pavilion':
        w.place('LampTip',F.pt(0,0,H+.16),scale=1.83)
    else:
        for end in (-1,1):
            base=F.pt(end*(A-pull-.048),0,H+.06)
            fwd=mul(F.x,end)
            for i in range(4):
                x0=add(base,add(mul(fwd,.105*i),(0,0,.035*i*i)))
                x1=add(base,add(mul(fwd,.105*(i+1)),(0,0,.035*(i+1)**2)))
                cinch(x0,x1,.135-.023*i,'a9783d')
            if hero or (hip and seed%3==0):
                w.place('LampTip',add(base,(0,0,.081)),scale=.79)
    # Fill gaps under concave edges
    F.box(m,(0,0,-.10),(max(.1,L-1.45*over),max(.1,D-1.45*over),.31),'Beam','98734a',omit='D')

def canopy(m,p,width,depth=1.3,rise=.51,angle=0,seed=1,light=1.,rich=True):
    # A shallow lean-to between storeys with sparse golden tile rolls
    F=Frame(p,angle);w=m.world
    n=max(4,round(width/.22));r=random.Random(seed)
    def at(u,v,z=0.):
        return F.pt(width*.5*u,-depth*(1-v),v*rise*(.52+.48*v)+.17*abs(u)**5*(1.-v)+z)
    for i in range(n):
        a=i*2/n-1;b=(i+1)*2/n-1
        for j in range(3):
            v=j/3;q=(j+1)/3
            pts=[(a,v),(b,v),(b,q),(a,q)]
            m.quad(*[at(u,k) for u,k in pts],'Tiles','d3c6a5',uv=[(u*width*.5/2.1,k*depth/2.1) for u,k in pts],front=UP)
            if rich:m.tube(at(a,v,.009),at(a,q,.009),.059,'Tiles','d8c5a5',6,caps=False)
            if light and (i%2==0 or rich):
                dim=(.042 if (seed+i//6)%7==0 else .557 if i%5==1 else .969)
                glow_line(m,at(a,v,.071),at(a,q,.071),.019,int((.46+r.random()*.54)*light*174*dim),'ff971a' if i%4 else 'ffb72b','Lamps')
        pa=at(a,0,-.079);pb=at(b,0,-.079)
        m.beam(pa,pb,.158,'Lacquer',VARNISH,.177,omit='LR')
        m.quad(at(a,0,-.128),at(b,0,-.128),at(b,1,-.16),at(a,1,-.16),'Lacquer','bf9167',front=(0,0,-1))
        if light and i%2==0:w.place('WarmBulb',add(pa,(0,0,-.103)),scale=.83)
        if light:
            v=mul(F.y,-.087)
            glow_line(m,add(pa,v),add(pb,v),.018,clamp(round(136*light)),'ffba42','Lamps')
    for side in (-1,1):
        for j in range(3):
            p0=at(side,j/3,.062);p1=at(side,(j+1)/3,.062)
            m.beam(p0,p1,.14,'Lacquer',OAK,.171,omit='LR')
            if light:glow_line(m,add(p0,(0,0,.092)),add(p1,(0,0,.092)),.03,183,'ffc454')
    for i in range(max(2,round(width/2.35))):
        x=width*(i/(max(2,round(width/2.35))-1)-.5)*.905
        F.place(w,'Bracket',(x,-.044,-.463),(1,depth*.95,.92))

