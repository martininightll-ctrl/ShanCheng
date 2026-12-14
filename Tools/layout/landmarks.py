"""Public openings, hillside circulation and distinctive photo anchors in Hongyadong."""
from facades import *
from district import topo,road_xy,road_z
from shapely.geometry import Polygon
from district import horizontal_poly

def terrace(m,x0,x1,y0,y1,z,t=.255,tint='dfcaaa',mat='Pavement',block=True):
    ctr=((x0+x1)*.5,(y0+y1)*.5,z-t*.5)
    dims=(x1-x0,y1-y0,t)
    m.box(ctr,dims,mat,tint,omit='D')
    if block:m.world.collide(ctr,dims)

def handrail(m,a,b,h=1.12,spacing=1.43,kind='iron',collision=True,lamps=0):
    w=m.world
    dx,dy,dz=sub(b,a);L=hypot(dx,dy)
    if L<.048:return
    yaw=degrees(atan2(dy,dx))
    n=max(1,round(L/spacing))
    stone=kind=='stone'
    metal=kind in ('iron','road','quay')
    mat='Stone' if stone else 'Metal' if metal else 'Beam'
    tint='ddcfb9' if stone else '463e38' if kind=='iron' else 'c1c4c0' if kind=='road' else 'beb6a0' if kind=='quay' else 'e4a46b'
    thick=.13 if stone else .049 if metal else .098
    if collision:
        length=hypot(L,dz);slope=degrees(atan2(dz,L))
        w.collide(add(mix(a,b,.5),(0,0,h*.474)),(length+.084,thick*1.32,h*max(.65,L/length)),yaw,slope)
    for k in range(n+1):
        p=mix(a,b,k/n)
        if stone:
            m.box(add(p,(0,0,h*.547)),(.204,.204,h*1.108),'Stone',tint,rot=yaw,bevel=.018)
            for z,d,bh in [(.124,.264,.241),(h+.036,.246,.112),(h+.137,.231,.089)]:
                m.box(add(p,(0,0,z)),(d,d,bh),'Concrete','cbbba2',rot=yaw,bevel=.021)
            m.orb(add(p,(0,0,h+.257)),(.088,.088,.115),'Stone',tint,12,8)
        else:
            m.tube(p,add(p,(0,0,h+.058)),thick*.72,mat,tint,10)
            m.tube(p,add(p,(0,0,.094)),thick*1.25,'Metal' if metal else 'Bronze',tint,10,thick)
            if kind=='iron' or not metal:m.orb(add(p,(0,0,h+.061)),thick*1.02,'Bronze','cfa457',10,6)
        if lamps>0 and k%lamps==0:
            m.tube(add(p,(0,0,h+.034)),add(p,(0,0,h+.477)),.048,'Lamps','ffe299',10)
            m.tube(add(p,(0,0,h+.477)),add(p,(0,0,h+.543)),.079,'Bronze','996d35',10)
        if k<n:
            q=mix(a,b,(k+1)/n)
            if stone:
                length=mathdist(p,q)
                m.beam(add(p,(0,0,h*.492)),add(q,(0,0,h*.492)),.133,mat,tint,h*.681)
                m.beam(add(p,(0,0,h*.501)),add(q,(0,0,h*.501)),.155,'Concrete','918272',h*.475)
                if abs(dz)<.02:
                    t=mix(p,q,.5)
                    for v in [-1,1]:
                        s=t[0]-v*dy/L*.089,t[1]+v*dx/L*.089,t[2]+h*.51
                        w.place('Carving_2',s,yaw=yaw+(180 if v>0 else 0),scale=(max(.22,length-.29),.67,h*.365))
            elif kind=='iron':
                count=max(3,round(L/n/.172))
                for j in range(1,count):
                    u=mix(p,q,j/count)
                    m.beam(add(u,(0,0,.186)),add(u,(0,0,h-.166)),.019,mat,tint)
                    if j%2==0:m.orb(add(u,(0,0,h-.327)),.033,'Bronze','8c724a',7,4)
            elif not metal and abs(dz)<.05:
                w.place('Carving_1',add(mix(p,q,.5),(0,0,h*.48)),yaw=yaw,scale=(L/n-.108,.96,h*.746))
    for height in ([h*.09,h*.858,h] if stone else [.168,h-.152,h] if kind=='iron' or not metal else [.21,.46,.705,h]):
        lo=add(a,(0,0,height));hi=add(b,(0,0,height))
        if stone:m.beam(lo,hi,.171,mat,tint,.13)
        else:m.tube(lo,hi,thick*(.721 if height==h else .41),mat,tint,10,caps=False)
def mathdist(p,q):return sqrt(dot(sub(p,q),sub(p,q)))

def steps(m,base,top,width,count=0,kind='iron',side=(-1,1),support=False,lights=0,material='Pavement'):
    """Going and rise are tied to the surveyed landing positions. The continuous collision plane
    follows the stair noses. Landings use flat box collision so the camera never bumps every step."""
    w=m.world
    dx,dy,dz=sub(top,base);L=hypot(dx,dy)
    if dz<0:return steps(m,top,base,width,count,kind,tuple(-v for v in side),support,lights,material)
    yaw=degrees(atan2(dy,dx));F=Frame(base,yaw)
    slope=degrees(atan2(dz,L))
    count=count or max(1,round(dz/.162))
    going=L/count;rise=dz/count
    if slope>43 or going<.196 or rise>.21:raise ValueError((base,top,count,'unwalkable flight'))
    for i in range(count):
        x=(i+.5)*going;z=(i+1)*rise
        c=['c8b596','dccdb2','d5c2a7','ccb799','cdb699','dfcdac','c8beaf'][i%7]
        F.box(m,(x+.019,0,z-rise*.53-.025),(going+.044,width,rise*1.09+.06),material,c,omit='BD')
        F.box(m,(x-.014,0,z-.032),(going+.052,width+.03,.065),material,'e9dbc1',bevel=.009)
        if i%3==0:
            for s in (-1,1):
                F.box(m,(x-going*.5-.018,s*(width*.5-.22),z-.125),(.026,.234,.054),'Trace',tone('ffc26b',1,154))
        for k in range(1,max(1,int(width/1.3))):
            F.box(m,(x,width*(k/int(width/1.3)-.5),z+.001),(going-.005,.009,.002),'Matte','665743')
    rl=hypot(L,dz)
    c=add(mix(base,top,.5),(0,0,-.185))
    w.collide(c,(rl+.065,width,.356*cos(radians(slope))),yaw,slope)
    m.beam(add(base,(0,0,-.183)),add(top,(0,0,-.183)),width,'Concrete','af9d81',.283)
    if support:
        m.quad(F.pt(0,-width*.48,-.27),F.pt(L,-width*.48,-.27),F.pt(L,-width*.48,dz-.11),F.pt(0,-width*.48,-.11),'Stone','a58b69',front=F.front())
        m.quad(F.pt(0,width*.48,-.27),F.pt(L,width*.48,-.27),F.pt(L,width*.48,dz-.11),F.pt(0,width*.48,-.11),'Stone','a58b69',front=F.y)
    for s in side:
        p=F.pt(0,s*(width*.5-.035),.068);q=F.pt(L,s*(width*.5-.035),dz+.068)
        m.beam(add(p,(0,0,-.041)),add(q,(0,0,-.041)),.172,'Stone','bda688',.199)
        handrail(m,p,q,h=1.03,spacing=1.59,kind=kind,lamps=lights)
    # The movement surface is deliberately kept free of obstacles.
    # Wall washers are fitted to the posts, alternating along both sides.
    public=base[0]>128. and top[0]>128. and width<2.07
    hairpin=-155.<base[0]<-132. and -12.<base[1]<6. and width<1.367
    if hairpin or public or top[1]>8. or base[1]<-24.:
        gaps=max(2,round(rl/(2.22 if public else 3.664 if hairpin else 4.61)))
        for i in range(gaps):
            n=(i+.37)/gaps
            s=side[i%len(side)]
            x,y,z=n*L,s*(.5*width-.074),n*dz
            h=.92 if hairpin else .936 if public else 1.461
            T=Frame(F.pt(x,y,z+h),yaw)
            T.box(m,(0.,0.,.026),(.27,.079,.192),'WeatherSteel','695949',bevel=.019)
            T.box(m,(0.,-.044*s,.013),(.202,.019,.106),'Lamps','ffe4b1',bevel=.0081)
            T.box(m,(0.,-.036*s,.111),(.308,.155,.026),'Bronze','9d7757',bevel=.007)
            if not public and not hairpin:T.tube(m,(0.,0.,-.569),(0.,0.,.024),.027,'Metal','594431',9)
            w.light(T.pt(0.,-.108*s,.024),'ffdb9d' if i%3!=2 else 'ffedcc',215 if hairpin else 357 if public else 624,
                    3.784 if hairpin else 4.13 if public else 5.613,T.pt(-.18,-s*width*.593,-.41),outer=79,inner=38,source=.083,
                    shadow=True,group='Steps',type='rect',size=[.214,.115])
    w.play.setdefault('stairs',[]).append({'a':list(base),'b':list(top),'width':width,'n':count})
    return count

def arch(m,p,opening,spring,rise,wall,top,depth,angle=0,lit=True,recess=False,style='Stone',carved=True):
    """Elliptical voussoirs, intrados and two piers. p is the centre at the front foot."""
    r=opening*.5;H=top;F=Frame(p,angle)
    w=m.world;ring=.298 if opening>4 else .162
    tonewall='e2d5bb';count=31 if carved else 15
    def pos(i,dr=0):
        u=pi*i/count
        return ((r+dr)*cos(u),spring+(rise+dr)*sin(u))
    for s in (-1,1):
        x=s*(r+wall*.5)
        F.box(m,(x,depth*.5,H*.5),(wall,depth,H),style,tonewall,bevel=.014 if carved else 0.)
        F.box(m,(s*(r+ring*.464),-.052,spring*.5),(ring,.128,spring),'Concrete','e9d5af')
        for z,b,t in [(.19,.27,.348),(.52,.12,.139),(spring-.33,.11,.137),(spring-.106,.28,.12),(spring+.046,.116,.077)]:
            F.box(m,(x,depth*.496,z),(wall+b,depth+.183,t),style,'f1dabe',bevel=.019 if carved else 0)
        if lit:
            ascender(m,F,x,-.078,.62,min(wall*.67,.62),spring+rise-.61,1.11,'Wash')
        w.collide(F.pt(x,depth*.5,H*.5),(wall,depth,H),angle)
    for i in range(count):
        a,b=pos(i),pos(i+1)
        p0=F.pt(a[0],0,a[1]);p1=F.pt(b[0],0,b[1])
        q0=F.pt(a[0],depth,a[1]);q1=F.pt(b[0],depth,b[1])
        m.quad(p0,p1,q1,q0,'Brick','cdb89b',front=sub(F.pt(0,0,spring),mix(p0,p1,.5)))
        for d in [0,depth]:
            m.quad(F.pt(a[0],d,a[1]),F.pt(b[0],d,b[1]),F.pt(b[0],d,H),F.pt(a[0],d,H),style,tonewall,
                uv=[(a[0]/3.5,-a[1]/3.5),(b[0]/3.5,-b[1]/3.5),(b[0]/3.5,-H/3.5),(a[0]/3.5,-H/3.5)],front=F.front() if not d else F.y)
        if not carved:continue
        thick=ring*(1.43 if i==count//2 else 1)
        a0=pos(i+.021);b0=pos(i+.979);a1=pos(i+.021,thick);b1=pos(i+.979,thick)
        ringtone=['d8c6a5','f0d9ae','deccab','f9dec3','dbbe98'][i%5]
        m.quad(F.pt(a0[0],-.113,a0[1]),F.pt(b0[0],-.113,b0[1]),F.pt(b1[0],-.113,b1[1]),F.pt(a1[0],-.113,a1[1]),'Concrete',ringtone,front=F.front())
        for j,k in [(a0,b0),(b1,a1)]:
            m.quad(F.pt(j[0],-.113,j[1]),F.pt(k[0],-.113,k[1]),F.pt(k[0],.008,k[1]),F.pt(j[0],.008,j[1]),'Concrete','beab91')
        if lit:glow_line(m,F.pt(a0[0],-.117,a0[1]),F.pt(b0[0],-.117,b0[1]),.021,73,'ffc04d','Trace')
    if recess:
        F.box(m,(0,depth-.038,H*.5),(opening,.121,H),'Brick','826547')
        w.collide(F.pt(0,depth-.051,H*.5),(opening,.12,H),angle)
    F.box(m,(0,depth*.5,H-.153),(opening+wall*2+.185,depth+.374,.29),style,'f8e6b9',bevel=.037 if carved else 0)
    w.collide(F.pt(0,depth*.5,(spring+rise+H)*.5),(opening,depth,H-spring-rise),angle)

def arch_and_lanes(w):
    m=w.mesh('Arch_and_switchbacks','Public',origin=(129.,6.31,6.))
    # The masonry arch and adjacent exterior stair seen front-on in D14.
    arch(m,(126.69,.39,.34),7.61,3.187,3.993,1.24,12.035,5.76,style='Concrete')
    # Coursed ashlar with subtle mortar gaps
    for iz in range(10):
        z=7.75+.422*iz
        for j in range(13):
            x=121.674+(.442 if iz%2 else .025)+.862*j
            if x+.41>131.76:continue
            m.box((x,.384,z),(.851,.033,.413),'Wash',tone(['bca987','bfac92','bea58d','b1a593','b7a693'][(j+iz)%5],1,19),omit='BD')
    plaque(m,(126.69,.335,9.698),4.376,1.204,'洪崖洞',0,board='8e795d',ink='e1b674',emit=False)
    for j in range(14):
        x=121.97+j*.721
        m.box((x,.336,11.918),(.709,.354,.357),'Wash','aa9973',bevel=.012)
        m.box((x,.322,12.129),(.721,.392,.079),'Wash','b4a182',bevel=.014)
    # Cavity leads to a recessed evening food lane, with a right-hand passage under the complex.
    terrace(m,121.61,140.34,-.081,14.65,.34,.422,'eadaba')
    for s in (-1,1):
        m.box((126.7+s*4.64,10.143,6.235),(.85,8.21,12.32),'Brick','cead89')
        w.collide((126.7+s*4.64,10.143,6.235),(.85,8.21,12.32))
        for i in range(3):
            y=6.861+2.57*i
            F=Frame((126.69+s*4.09,y,0),-s*90)
            F.box(m,(0,-.217,2.62),(2.53,.62,4.66),'Beam',VARNISH)
            room_window(m,F,0,-.62,1.16,2.16,1.733,s*741+i,'F')
            plaque(m,F.pt(0,-.686,3.492),2.08,.481,shops[(11+i+7*s)%36][1],i,F.angle,'721d19')
            F.place(w,'Lantern_1',(.7,-.816,3.482),.78)
    F=Frame((126.723,10.875,0))
    shop(m,F,0,7.874,.34,4.45,3.494,13,True,True)
    F.box(m,(0,1.61,8.547),(8.65,3.17,7.671),'Brick','ddccb2')
    m.box((126.7,8.57,8.781),(9.97,5.175,6.926),'Brick','cba77e')
    for y in (1.092,3.116,5.138,7.266,9.77):
        for s in (-1.,1.):
            w.place('Lantern_1',(126.68+2.852*s,y,5.456 if y<6 else 4.577),scale=1.21)
            w.light((126.68+2.819*s,y,4.1),'ff8a35',314,4.38,(126.7+2.876*s,y,.422),outer=55,source=.146,group='Arch')
    for x in (123.41,129.981):
        w.light((x,-.31,.634),'ffc873',1388,7.43,(x,.38,6.8),outer=31,inner=11,source=.111,group='Arch')
    # Switchbacks, river / return / top, each connected to a landing
    z0=.34;rise=(12.5-z0)/3;L=132.996;R=138.973
    for j in range(3):
        y=1.504+j*1.945;s=1 if j%2==0 else -1
        a,b=(L,R) if s>0 else (R,L)
        z=z0+j*rise
        steps(m,(a,y,z),(b,y,z+rise),1.914,24,'iron',support=False)
        if j<2:
            lo,hi=(R,140.36) if s>0 else (131.607,L)
            terrace(m,lo,hi,y-.958,y+2.909,z+rise,.352,'b6ae95')
            x=hi-.065 if s>0 else lo+.065
            handrail(m,(x,y-.92,z+rise),(x,y+2.896,z+rise))
            handrail(m,(lo,y-.924,z+rise),(hi,y-.924,z+rise))
            handrail(m,(lo,y+2.885,z+rise),(hi,y+2.885,z+rise))
            m.box(((lo+hi)*.5,y+.95,z*.5+rise*.5),(.434,2.946,z+rise-.357),'Concrete','887c67')
            w.collide(((lo+hi)*.5,y+.95,z*.5+rise*.5),(.434,2.946,z+rise-.357))
            w.light(((lo+hi)*.5,y+.79,z+rise+1.17),'ffb468',322,3.64,source=.07,group='Steps')
    # Closure behind staircase, rail edges and the lit fourth-floor overlook
    for x,y,z,dx in [(131.766,.511,.34,1.),(132.194,6.218,8.445,1.),(139.996,6.203,12.5,-1.)]:
        F=Frame((x,y,z),0)
        F.tube(m,(0,0,.043),(0,0,1.773),.046,'Metal','594b40',14)
        F.tube(m,(0,0,1.771),(0,0,2.112),.101,'Lamps','ffe5aa',16)
        for h in [1.739,2.135]:F.tube(m,(0,0,h-.027),(0,0,h+.031),.118,'Bronze','946340',16)
        w.light(F.pt(.17*dx,.01 if y<1 else -.114,1.925),'ffdb9d',537,5.66,source=.156,shadow=True,group='Steps')
    terrace(m,138.967,140.332,4.429,6.513,12.5)
    handrail(m,(139.01,4.516,12.5),(140.24,4.516,12.5))
    handrail(m,(140.24,4.516,12.5),(140.24,6.574,12.5))
    m.box((135.97,6.576,6.315),(8.825,.342,11.976),'Brick','c3ad90')
    w.collide((135.97,6.576,6.315),(8.825,.342,11.976))
    m.box((135.98,10.64,6.32),(8.28,7.89,11.969),'Stone','a49b78')
    w.collide((135.98,10.64,6.32),(8.28,7.89,11.969))
    terrace(m,121.63,131.61,.27,14.50,12.5,.26,'e0d8c9')
    terrace(m,131.61,140.34,6.513,14.50,12.5,.26,'e0d8c9')
    handrail(m,(121.7,.282,12.5),(131.625,.282,12.5),kind='iron',lamps=1)
    handrail(m,(131.625,.282,12.5),(131.625,6.587,12.5),kind='iron',lamps=2)
    handrail(m,(131.65,6.567,12.5),(138.9,6.567,12.5),kind='iron',lamps=2)
    w.freeze(m)
    m=w.mesh('Fourth_floor_lane','Public',origin=(96,16,11))
    # Continuous rear arcade. Shorter retail buildings have a low parapet instead of a rear wall.
    for i in range(19):
        x0=.24+i*9.85
        terrace(m,x0,min(x0+9.85,187.54),13.73,23.49,12.5,.369,'dbc3a4')
        centerY,deep=(16.984,4.852) if x0<131 and x0+9.85>122 else (16.67,5.48)
        m.box((x0+4.924,centerY,6.07),(9.854,deep,12.07),'Brick','b6ac96')
        w.collide((x0+4.924,centerY,6.07),(9.854,deep,12.07))
        x=x0+5.12
        # A cable running between the two sides of the lane
        m.tube((x,13.58,16.123),(x,22.39,16.405),.014,'Metal','23272a',6)
        for y in [15.368,17.317]:
            w.place('Lantern_1',(x,y,16.115+(y-14)*.032),scale=.788)
        if i%2==1:w.light((x,16.44,15.21),'ffe0b3',144,4.263,source=.133,group='Lane')
    handrail(m,(.43,13.74,12.5),(.43,14.489,12.5),kind='stone')
    handrail(m,(.43,17.491,12.5),(.43,18.278,12.5),kind='stone')
    handrail(m,(187.316,13.748,12.5),(187.316,23.446,12.5),kind='stone')
    handrail(m,(184.573,23.446,12.5),(187.316,23.446,12.5),kind='stone')
    handrail(m,(168.25,14.022,12.5),(182.67,14.022,12.5),kind='timber')
    w.freeze(m)


def sign_tower(w):
    # Landmark on the western hotel. N04 provides the close motif, N16 the skyline.
    m=w.mesh('West_lantern_tower','Hongyadong',origin=(23.67,22.61,47.31))
    def studs(x0,x1,y,z0,z1,n,nh,sz=.046,c='ffb954'):
        for side in [0,1]:
            for i in range(n):
                m.orb((x0+(x1-x0)*(i+.5)/n,y,[z0,z1][side]),sz,'Lamps',c,7,5)
            for i in range(nh):
                m.orb(([x0,x1][side],y,z0+(z1-z0)*(i+.5)/nh),sz,'Lamps',c,7,5)
    # Behind the off-axis signboard, two distinct hotel bays step towards the road.
    m.box((23.62,22.378,50.564),(12.863,.98,5.995),'Beam','b27242',bevel=.12)
    plaque(m,(24.484,21.795,50.73),10.89,4.214,'洪崖洞',0,board='551215',ink='ff240d',rim='ff5110',edge=True)
    text(m,(24.484,21.667,50.73),'洪崖洞',3.675,'ff0e04',0,width=10.043,mat='LetterRed')
    studs(19.187,29.637,21.607,48.921,52.535,29,10,.041,'ff5d31')
    for z in (48.447,53.061):
        glow_line(m,(19.013,21.57,z),(29.851,21.57,z),.047,194,'ff3313')
    for x in (19.322,23.81,28.467):
        w.light((x,21.07,48.536),'ff2c17',946,6.0,(x,22.62,50.569),inner=36,outer=67,source=.28,group='Tower')
    for z in [48.074,53.25]:
        m.box((23.93,21.886,z),(12.64,.765,.374),'Lacquer',OAK,bevel=.076)
        glow_line(m,(17.642,21.482,z+.16),(30.264,21.482,z+.16),.047,165,'ff9140')
    # Octagonal crown and small bronze finial, not a pasted orthographic texture
    xc=17.331
    m.box((xc,21.815,46.07),(3.312,3.63,22.168),'Beam',OAK,bevel=.256)
    m.box((xc,20.01,47.408),(3.056,.291,19.69),'Enamel','541b13',bevel=.073)
    for y in [19.813,22.04]:
        for x in [xc-1.436,xc+1.436]:
            m.tube((x,y,37.5),(x,y,57.375),.081,'Bronze','dd9037',12)
            glow_line(m,(x,y-.083,37.652),(x,y-.083,57.334),.039,152,'ffb651')
    studs(xc-1.285,xc+1.285,19.764,37.974,57.016,8,52,.055,'ffb837')
    text(m,(xc,19.759,46.402),'山城不夜灯',2.243,'ff811b',0,vertical=True,width=15.102)
    # Hand-drawn mountain silhouette in a ring
    for j in range(30):
        p=2*pi*j/30;q=2*pi*(j+1)/30
        glow_line(m,(xc+.949*cos(p),19.675,55.438+.946*sin(p)),(xc+.949*cos(q),19.675,55.438+.946*sin(q)),.038,237,'ff8324')
    ridge=[(-.749,-.256),(-.464,.351),(-.248,.075),(.071,.621),(.542,-.193),(.75,-.172)]
    for a,b in zip(ridge,ridge[1:]):
        glow_line(m,(xc+a[0],19.645,55.438+a[1]),(xc+b[0],19.645,55.438+b[1]),.055,226,'ff8a26')
    for ang in (90,-90):
        f=Frame((xc+1.678*(1 if ang==90 else -1),21.816,0),ang)
        plaque(m,f.pt(0,0,47.46),2.72,18.309,'山城不夜灯',0,ang,'451117','ff863b','ffac42',True,edge=True)
        for side in (-1,1):
            for z in [39,44,49,54]:
                lampstring(w,f.pt(side*1.507,-.34,z),3,1,.976)
    for k in (0,1):
        y=21.628
        m.box((xc,y,57.031+.375*k),(3.847+.479*k,4.16+.482*k,.279),'Lacquer',VARNISH,bevel=.047)
        glow_line(m,(xc-1.911-.23*k,19.493-.222*k,57.124+.375*k),(xc+1.911+.23*k,19.493-.222*k,57.124+.375*k),.046,206,'ffac31')
    roof(m,(xc,21.61,57.57),5.72,5.917,1.87,'pavilion',seed=33,hero=True,accent=1.18)
    # A sequence of short balconies below the tower, seen behind the F02 tier in N04
    for k in range(3):
        z=35.28+k*3.854
        balcony(m,Frame((24.883,21.39,0)),0,-1.842,z,10.84,2.19,h=1.051,pattern=0,rich=True)
        for x in (19.548,24.914,30.289):
            m.tube((x,19.673,z),(x,19.673,z+3.758),.133,'Beam','d3a579',12)
            lampstring(w,(x+.309,19.495,z+3.466),2,1,1.055)
            w.light((x,19.012,z+.414),'ff8b35',325,4.413,(x,20.412,z+3.45),outer=31,source=.118,group='Tower')
        if k==2:canopy(m,(24.946,22.868,z+3.656),11.975,3.572,.621,seed=27,light=1.)
    w.light((23.745,20.389,49.124),'ff5521',2062,8.2,(22.815,21.968,51.2),outer=65,source=.22,group='Tower')
    w.freeze(m)

def lifts(w):
    # Public call buttons serve the riverside, the food alley and Cangbai Road.
    m=w.mesh('Panoramic_lifts','Hongyadong',origin=(100.35,28.,24.))
    xc=100.38;y=24.91
    # The luminous part rises beyond the roof of M08. Take it just to the skyline of the loft.
    for side in (-1,1):
        x=xc+side*3.424
        m.box((x,y+3.06,33.347),(.816,6.184,15.745),'Wash',tone('cab8a3',1,47),bevel=.102)
        m.box((x,y-.091,33.21),(.562,.163,15.41),'Metal','a2987a',bevel=.041)
        glow_line(m,(x,y-.183,26.29),(x,y-.183,40.487),.021,86,'ffc879','Trace')
        w.light((x,y-.467,28.193),'ffc066',846,9.93,(x,y,36.1),outer=19,inner=9,source=.093,group='Tower')
    for i in range(3):
        x=xc+(i-1)*2.01
        m.box((x,y+.133,33.733),(1.975,.171,13.28),'Glass','2c2722',bevel=.025)
        m.box((x+1.,y-.049,33.931),(.14,.246,13.665),'Bronze','af8c63')
        for j in range(7):
            z=27.36+j*1.734
            m.box((x,y-.041,z),(1.99,.091,.078),'Metal','746352')
            m.box((x,y+.019,z+.847),(1.694,.081,1.477),'Acrylic',tone('bcad84' if j==i+1 else '52636a',1,105 if j==i+1 else 14))
            m.box((x-.746,y-.036,z+.85),(.031,.037,1.62),'Trace',tone('ee4737',1,42+i*14))
    m.box((xc,y+2.74,40.43),(8.115,6.106,2.458),'Stucco','c9b696')
    plaque(m,(xc,y-.52,40.573),8.94,2.074,'重庆洪崖洞',0,board='392723',ink='fa2912',trim=False)
    text(m,(xc,y-.632,40.565),'重庆洪崖洞',1.692,'ff3923',0,width=8.21,mat='LetterRed')
    m.box((xc,y+2.67,41.752),(8.811,6.686,.235),'Metal','9c8976',bevel=.078)
    for side in (-1,1):
        lampstring(w,(xc+side*4.319,y-.715,39.877),4,1,1.008)
        m.box((xc+side*3.70,y+10.11,40.55),(.262,14.21,1.288),'Stone','dccbb0')
        m.tube((xc+side*3.66,y+2.976,41.268),(xc+side*3.66,y+17.237,41.268),.046,'Trace','fac677',9)
    terrace(m,xc-3.824,xc+3.824,29.223,40.,40.533,.85)
    m.box((xc,33.8,33.197),(7.425,10.365,13.241),'Stucco','b2997e')
    m.box((xc,39.,28.654),(8.8,7.52,23.64),'Brick','443836')
    # Street level and gallery lobbies
    def landing(x,yy,z,angle,floor):
        F=Frame((x,yy,z),angle)
        F.box(m,(0,.18,1.85),(7.167,.413,3.72),'Stucco','dbccb5')
        for u in [-1.391,1.391]:
            F.box(m,(u,-.069,1.388),(2.414,.15,2.766),'Metal','a58960',bevel=.051)
            for s in (-1,1):
                F.box(m,(u+s*.51,-.188,1.248),(.998,.105,2.479),'Metal','766b5d',bevel=.027)
                F.box(m,(u+s*.506,-.248,1.37),(.718,.042,1.717),'Glass','2f302e')
            F.box(m,(u,-.219,2.627),(.862,.064,.173),'Enamel','251f20')
            text(m,F.pt(u,-.263,2.628),str(floor)+' ↕',.163,'ff4312',2,angle)
            F.box(m,(u+1.247,-.148,1.28),(.174,.182,.466),'Bronze','9d8764',bevel=.02)
            F.tube(m,(u+1.247,-.244,1.332),(u+1.247,-.266,1.332),.045,'Lamps','ffd366',12)
        plaque(m,F.pt(0,-.133,3.224),5.784,.651,'观景电梯',2,F.angle,'21383d','fff0bf',rim='cda255')
        w.collide(F.pt(0,.036,1.762),(7.172,.517,3.521),angle)
        w.light(F.pt(0,-.596,3.33),'fff2d1',371,4.271,F.pt(0,-.959,.2),outer=62,source=.094,group='Retail')
    landing(100.25,18.62,12.5,0,4)
    landing(100.408,43.126,40.56,180,11)
    upper=Frame((100.408,43.41,0),180)
    canopy(m,upper.pt(0,0,44.713),8.74,1.863,.773,180,seed=18,light=1.12)
    for x in (96.68,104.186):
        m.box((x,43.718,42.707),(.44,.41,4.363),'Lacquer',WHITE,bevel=.038)
    # Lift arrival marker uses the same feet plane as the collision surface
    w.play['lifts']=[
        {'id':1,'title':'嘉滨路','p':[101.42,2.24,.34],'yaw':-90},
        {'id':4,'title':'风味街','p':[100.25,16.303,12.5],'yaw':-90},
        {'id':11,'title':'沧白路','p':[100.408,45.85,40.56],'yaw':90}]
    w.freeze(m)
def battlements(w):
    m=w.mesh('Eastern_gate','Hongyadong',origin=(151.74,46.23,40.66))
    # Black arched arcade with a gate tower. The bridge image shows the illuminated outline
    # of each arch, not a second row of identical timber shopfronts.
    F=Frame((148.19,45.444,34.539))
    y=45.444
    for s in (-1,1):
        for k in range(4 if s==1 else 3):
            x=148.19+s*(7.32+k*5.112)
            arch(m,(x,y,34.25),4.406,2.454,2.155,.354,6.291,6.982,lit=False,recess=True,style='Brick',carved=True)
            for j in range(17):
                a=pi*j/17;b=pi*(j+1)/17
                glow_line(m,(x+2.252*cos(a),y-.149,36.704+2.182*sin(a)),(x+2.252*cos(b),y-.149,36.704+2.182*sin(b)),.031,157,'ffc86d')
            for edge in [-1,1]:
                xx=x+2.142*edge
                glow_line(m,(xx,y-.188,34.298),(xx,y-.188,36.635),.039,112,'ffd874')
            w.light((x,y-.61,34.987),'ffae47',273,4.608,(x,y,38.11),outer=42,source=.091,group='Tower')
    arch(m,(148.19,y-.662,34.01),5.12,2.571,2.968,2.412,6.826,8.55,lit=True,recess=True,style='Stone')
    terrace(m,142.867,153.554,44.195,53.51,40.834,.282,'e8d6b7')
    for x in (143.612,145.871,150.539,152.756):
        for yy in [44.739,52.132]:
            m.tube((x,yy,40.833),(x,yy,46.051),.239,'Beam',OAK,16)
            m.tube((x,yy,40.817),(x,yy,41.621),.381,'Stone','d4bd94',12,.31)
            m.tube((x,yy,45.418),(x,yy,45.917),.302,'Bronze',DULLGOLD,12,.404)
            w.place('Bracket',(x,yy,45.567),scale=(1.59,1.129,1.257))
            w.collide((x,yy,43.25),(.51,.51,4.94))
            if yy<46:
                w.light((x,yy-.492,41.048),'ffc35a',823,5.397,(x,yy,45.389),outer=22,source=.126,group='Tower')
    for side in (-1,1):
        lampstring(w,(148.19+side*5.128,43.761,45.871),3,1,1.154)
    for yy in (44.59,48.65,52.335):
        m.box((148.19,yy,45.775),(10.741,.44,.46),'Lacquer','e4b87c')
    for j,yy in enumerate([44.59,48.65,52.335]):
        for side in [-1,1]:
            x=148.19+side*2.534
            m.box((x,yy,45.521),(2.676,.289,.115),'Bronze','735c37',bevel=.027)
            m.box((x,yy,45.458),(2.517,.194,.049),'Lamps',tone('ffe1a1',1.,182))
            w.light((x,yy,45.398),'ffdc9e',788,7.49,(x-side*.932,yy+.25,41.217),
                    type='rect',group='Terrace',size=[2.231,.193],shadow=True)
    roof(m,(148.19,48.365,46.228),13.21,11.82,2.847,'hip',seed=63,hero=True,accent=.832)
    handrail(m,(142.984,44.45,40.834),(153.371,44.45,40.834),kind='timber')
    w.freeze(m)
    m=w.mesh('Chaotian_corner','Hongyadong',origin=(179.718,47.81,40))
    # Octagonal corner belvedere above the end of the arcade
    x=178.99;y=46.67
    roller(m,(x,y,34.248),4.583,6.13,[(0,.969),(.033,1.),(.061,.96),(.914,.96),(.957,1.),(1,1.082)],'Brick','ead2b9',8)
    m.tube((x,y,40.252),(x,y,40.64),4.893,'Stone','e0ceae',8)
    w.collide((x,y,37.517),(7.855,7.855,6.201))
    for i in range(8):
        a=2*pi*i/8
        u=x+cos(a)*3.544;v=y+sin(a)*3.544
        m.tube((u,v,40.623),(u,v,45.211),.191,'Beam',OAK,14)
        m.tube((u,v,40.623),(u,v,41.108),.29,'Stone','d1bd9d',12,.259)
        w.collide((u,v,42.842),(.42,.42,4.66))
        lampstring(w,(u,v,44.937),2,1,1.088)
        if i%2==1:w.light((u,v,41.305),'ffae42',662,4.78,(u,v,45.211),outer=32,group='Tower')
    m.tube((x,y,45.23),(x,y,44.804),.031,'Metal','a38755',9)
    m.orb((x,y,44.726),(.216,.216,.127),'Lamps','ffe4ad',22,13)
    w.light((x,y,44.514),'ffd69a',2022,7.91,source=.304,shadow=True,group='Terrace')
    roof(m,(x,y,45.27),9.233,9.233,2.342,'pavilion',rot=32,seed=70,hero=True,accent=1.)
    w.freeze(m)


def upper(w):
    # Upper plaza perimeter set from 939578294. The curb beyond follows the Cangbai polyline.
    m=w.mesh('Sky_plaza','Public',origin=(96,56.21,39.2))
    heights=40.56
    for a,b,front in [(4.28,34.,47.62),(34.,58.,42.645),(58.,96.402,42.102),(96.402,104.707,42.15),(104.707,129.797,41.048),(129.797,143.,45.362),(143.,153.324,44.68),(153.324,173.845,45.376),(173.845,186.944,43.515)]:
        terrace(m,a,b,front,68.448,heights,.534,'f3e9d5')
        # N08 and N09 show the lift aprons, shops and the recessed vaulted
        # gallery here. Recess the retaining mass behind the visible returns.
        rear=front+(8.121 if a>129.7 else 5.21 if a>104.5 else 1.872)
        m.box(((a+b)*.5,(rear+68.41)*.5,32.28),(b-a,68.41-rear,15.515),'Concrete','796555')
        w.collide(((a+b)*.5,(rear+68.41)*.5,32.28),(b-a,68.41-rear,15.515))
        if b<=96.405 and a>33.5 or (104.68<=a and b<143.1) or (a>153.3):
            if a>173.8:continue
            handrail(m,(a+.04,front+.21,heights),(b-.04,front+.21,heights),h=1.21,spacing=1.63,kind='stone',lamps=2)
            # N08: short luminous cylinders on the balustrade. Project the
            # light inwards from alternating posts, leaving gaps for shadow.
            count=max(1,round((b-a-.08)/1.63))
            for slot in range(0,count+1,4):
                x=a+.04+(b-a-.08)*slot/count
                tint='fff0bd' if slot%8==0 else 'ffd280'
                w.light((x,front+.392,42.067),tint,548 if x<110. else 432,6.884,
                        (x+.58,front+2.92,41.235),outer=69,inner=27,source=.201,shadow=True,group='Terrace')
            glow_line(m,(a,front-.09,heights),(b,front-.09,heights),.031,139,'ffba42')
    for x,y0,y1 in [(34.,42.645,47.6),(129.8,41.13,45.494),(173.846,43.55,45.39)]:
        handrail(m,(x,y0,heights),(x,y1,heights),kind='stone')
    for x in (4.498,186.797):
        handrail(m,(x,47.72 if x<6 else 43.51,heights),(x,68.338,heights),kind='stone',lamps=2)
    handrail(m,(173.846,43.622,heights),(186.891,43.622,heights),kind='stone')
    # The long, dark commercial cornice under the upper pavement
    for a,b,y in [(33.81,58.,41.507),(58.,96.337,41.009),(104.69,129.816,40.048)]:
        n=max(1,round((b-a)/6.146))
        for k in range(n):
            x=a+(b-a)*(k+.5)/n;span=(b-a)/n
            F=Frame((x,y,0.))
            F.box(m,(0,0,38.598),(span,.317,3.918),'Lacquer','d4bf9a')
            F.box(m,(0,-.216,38.212),(span-.34,.222,2.167),'FacadeGlass',tone(LIGHTS[k%7],1.,67 if a<97 else 133),omit='B')
            for j in range(6):
                F.box(m,((j-2.5)*(span-.518)/6.,-.373,38.292),(.048,.116,2.27),'Metal','73797a')
            i=int(k+3*a)%len(shops)
            plaque(m,F.pt(0,-.244,39.848),span*.832,.84,shops[i][0],(k+2)%5,board='35191b',ink=['ff2919','ffa35e','ffede6','d7ebff'][i%4],trim=False)
            F.box(m,(span*.5-.124,-.191,39.911),(.068,.07,.937),'Trace','ffe1af')
            if k%2==1:glow_line(m,F.pt(-span*.5,-.244,40.38),F.pt(span*.5,-.244,40.38),.026,136,'ffcc7e')
    from cornice import commercial_edge
    commercial_edge(w)
    # Fine paving inlay and expansion joints
    for x in range(9,186,6):
        lowest=48.263 if x<34 else 46.26 if x>129 else 42.935
        for v in [-.14,.14]:
            m.box((x+v,(lowest+68.442)*.5,40.561),(0.058,68.442-lowest,.002),'Stone','817868',omit='BD')
    for y in (49.,55.91,63.66):
        m.box((96.013,y,40.562),(183.036,.142,.003),'Stone','b0a080',omit='BD')
    # Seal visible side above the revetment at both ends
    for x in (4.237,186.944):
        m.box((x,58.228,20.148),(.452,20.371,40.671),'Cliff','988b69')
        w.collide((x,58.228,20.148),(.504,20.371,40.671))
    w.freeze(m)

def landmark_pass(w):
    arch_and_lanes(w)
    sign_tower(w)
    lifts(w)
    battlements(w)
    upper(w)

if __name__=='__main__':
    from district import doc_heights
    doc_heights()
    w=World('landmark')
    detail_materials(w);make_joinery(w);w.cams=cameras()
    w.cams.extend([dict(id='Above',loc=[117,63,42.4],aim=[98.4,43.,42.7],hfov=79),dict(id='Arch',loc=[130.8,-13.4,2.17],aim=[129.,3.78,8.2],hfov=73.)])
    landmark_pass(w)
    if 'only' not in sys.argv:make_blocks(w)
    m=w.mesh('TestPad','Survey',origin=(95,5,0),nanite=False,collision=True)
    m.box((100,6,.139),(221,67,.39),'Pavement','e5dfce')
    letters.save()
    w.save()

