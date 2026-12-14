"""Hongyadong hotel and retail tiers. Street N04, D16, D14. Silhouette N16 and bridge N08.
The camera can approach the carving, paving, recessed shop fronts and fourth-floor galleries."""
from scgeom import *
from district import BLOCKS,survey_cameras,cang_z
from photofit import calibrated
from craft import *
from lettering import letters,shops

# Facade choices per measured bay: lower freestanding portal centre, width, projecting cornice rows,
# lantern strands, open galleries, patterned opaque panels, retail recess and shop index.
FEATURES={
 'F01':(None,0,[1,2],[1],[],False,1.2,8),
 'F02':(13.55,8.65,[1,3,4],[3,4],[3],False,3.95,0),
 'F03':(26.8,6.2,[1,2],[3,4],[2],True,2.3,1),
 'F04':(None,0,[],[],[],True,1.85,9),
 'F05':(47.9,6.7,[1,3],[1,3],[4],False,3.25,2),
 'F06':(None,0,[1,3],[1],[],False,1.3,14),
 'F07':(61.2,6.9,[1,2],[1],[2],True,1.9,3),
 'F08':(None,0,[2],[2,5],[],False,1.2,4),
 'F09':(78.8,6.1,[1,2],[2],[2],True,4.3,5),
 'F10':(None,0,[1,2,4],[1,4],[],False,2.2,6),
 'F11':(101.1,7.2,[3],[],[5],True,4.28,18),
 'F12':(None,0,[2,3,4],[2],[2],True,4.12,7),
 'F13':(None,0,[1,2,3,4],[1,3],[3,4],False,2.2,10),
 'F14':(150.5,5.3,[],[],[],True,3.45,11),
 'F15':(None,0,[4],[2,4],[2,3],True,1.2,12),
 'F16':(None,0,[1],[1],[],False,2.5,13),
 'F17':(None,0,[],[],[],False,1.48,15),
 'F18':(None,0,[1,2],[2],[],False,1.36,16)}
FSTORES={'F02','F03','F05','F09','F11','F12','F14','F16'}
ALABASTER=['f8e4c6','fbedd4','d2bb96','f1d4ae','e5c49d','dfc7a2','bba887']
MULLIONS=['f2bb84','d49b6f','c8a685','dcb889','dfb89b']
LIGHTS=['ffdaa0','ffeccc','e1be94','feaf52','f4ca97','dabaa1','dce6f1','bedbfd']
BACKDROP=['6a4235','514237','503931','5d4540','283039','786055','251b18','544036']
def detail_materials(w):
    for m in [spec('Guestroom',rough=.199,metal=.206,glow=1.748,kind='guestroom'),
            pbr('WarmRender','grey_plaster',2.2,rough=.751,strength=2.037,glow=3.88,kind='courtyard'),
            spec('NightSconce',glow=6.31,rough=.357,metal=.088),
            pbr('Emboss','grey_plaster',1.2,strength=1.34,rough=.74,glow=.49),
            pbr('Stucco','grey_plaster',3.3,strength=2.51,rough=.67),
            spec('BottleGlass',rough=.16,metal=.21,glow=.22),spec('ShopGlow',glow=1.55,rough=.34),
            spec('Acrylic',rough=.23,glow=1.14,metal=.52),spec('Uplight',rough=.48,glow=6.78),
            spec('Marquee',rough=.22,glow=3.8,metal=.28),
            pbr('Oiled','fine_grained_wood',1.4,rough=.31,strength=2.6),
            pbr('Wash','concrete_wall_004',2.3,rough=.66,strength=1.67,glow=1.8),
            spec('LED',glow=17.,rough=.39),spec('LetterRed',glow=8.973,base='Assets/Derived/Signs.png',two=True,kind='sign')]:
        w.mat(m)

def ascender(m,F,x,y,z,width,h,frequency=1.,mat='StuccoLight',soft=False,metal=False):
    # Small fixtures point upwards, lighting a decreasing part of the pier above them.
    # Vertex emission keeps the warm bounce on the carved stone present past the shadow-light budget.
    warm='ffae21' if not metal else 'ffcb64'
    z1=.083
    bounds=[(0,.521,109),(.075,.642,227),(.29,.777,115),(.621,.93,27),(.83,1.,10),(1.,1.,2)]
    for (p,wp,i),(q,wq,j) in zip(bounds,bounds[1:]):
        a,b=z1+p*(h-z1),z1+q*(h-z1)
        wa=wp*width*.49;wb=wq*width*.49
        ca=tone(warm,1.,clamp(round(i*frequency)));cb=tone('fd8f27' if q>.51 else warm,1.,clamp(round(j*frequency)))
        m.quad(F.pt(x-wa,y,z+a),F.pt(x+wa,y,z+a),F.pt(x+wb,y,z+b),F.pt(x-wb,y,z+b),mat,ca,
            uv=[(0,1-p),(width*.8,1-p),(width*.8,1-q),(0,1-q)],front=F.front(),colors=[ca,ca,cb,cb])
    if not soft:
        F.box(m,(x,y-.055,z+.068),(min(width*.64,.282),.142,.123),'Metal','443a37')
        F.box(m,(x,y-.071,z+.142),(min(width*.58,.216),.086,.019),'Strip','ffbf50')

def balcony(m,F,x,y,z,length,depth=1.04,h=1.06,pattern=0,rich=True,shadow=True):
    w=m.world
    n=max(1,round(length/1.71))
    step=length/n
    if depth>.02:
        F.box(m,(x,y+depth*.5,z-.10),(length+.21,depth+.12,.213),'Beam',OAK,bevel=.02 if rich else 0.)
        F.box(m,(x,y-.073,z-.17),(length+.26,.065,.106),'Lacquer',ROSY)
    for i in range(n+1):
        u=x-length*.5+i*step
        F.box(m,(u,y,z+h*.5),(.115,.125,h+.2),'Lacquer',VARNISH,bevel=.008 if rich else 0.)
        F.box(m,(u,y,z+h+.088),(.167,.165,.078),'Bronze','c38b3f')
        if rich:w.place('WarmBulb',F.pt(u,y,z+h+.15),scale=1.27)
        if i<n:
            F.place(w,'Carving_'+str(pattern), (u+step*.5,y,z+h*.475),(step-.094,1.,h*.707))
    for lift,th,mat in [(.105,.107,'Beam'),(.87,.083,'Beam'),(1.,.091,'Lacquer')]:
        F.box(m,(x,y-.006,z+h*lift),(length+.16,.164,th),mat,VARNISH,bevel=.012 if rich else 0.)
    if depth>.34:
        for side in (-1,1):
            px=x+side*length*.5
            F.box(m,(px,y+depth*.5,z+h),(.119,depth,.092),'Beam',OAK)
            F.place(w,'Carving_1',(px,y+depth*.5,z+h*.495),(depth-.02,1,h*.736),90)

def room_window(m,F,x,y,z,width,h,seed,kind,quality=1):
    ra=random.Random(seed)
    w=m.world
    style=seed%6
    daycolor=ra.choice(BACKDROP)
    position=F.pt(x,y,z)
    western=(20.64<position[0]<36.383 and position[1]<7.611 and 4.67<position[2]<19.02)
    leftbay=(48.<position[0]<102. and position[1]<26.32 and 7.49<position[2]<26.44)
    occupied=ra.random()>(.19 if western else .54 if leftbay else .594 if kind=='F' and z<13 else .761 if kind=='F' else .874 if kind=='U' else .807)
    warm=ra.choice(LIGHTS) if occupied else daycolor
    glow=ra.randint(34,166) if occupied else ra.randint(3,31)
    if occupied and kind=='F' and (seed%4!=0 or z<12):
        warm=['a3cbe6','c4edff','82abc9','fff7e2','ff9b5e','ffa470','5f7995','ebb575'][seed%8]
        glow=ra.randint(86,226)
    if western and occupied:
        warm=['a1dced','fbdfa9','e0eaea','74b8de','fff8cd','df945c','f9cc85','eeb264'][seed%8]
        glow=179+(seed*61)%74
    elif leftbay and occupied:
        warm=['f4af4f','d5edf8','ffcf71','eab860','e7cea5','ffab60'][seed%6]
        glow=max(glow,108+(seed*41)%106)
    shine=ra.random()
    color=ra.choice(MULLIONS)
    # Dark recessed glass and a gradient suggesting the shade of the ceiling
    cb=tone(warm,.72 if occupied else .91,glow);ct=tone(warm,1.08 if occupied else 1.07,glow*.65)
    # Integer U/V labels are the bay seed. Fractional coordinates across each pane
    # preserve the parallax in the occupied rooms through oblique views.
    a=(seed*29)%24; b=(seed//7)%26
    lo=x-width*.5;hi=x+width*.5
    m.quad(F.pt(lo,y+.01,z),F.pt(hi,y+.01,z),F.pt(hi,y+.01,z+h),F.pt(lo,y+.01,z+h),
       'Guestroom',cb,front=F.front(),colors=[cb,cb,ct,ct],
       uv=[(a+.012,b+.012),(a+.988,b+.012),(a+.988,b+.988),(a+.012,b+.988)])
    if western and occupied and width>1.6:
        # Occupied corner dining rooms visible below the lantern rows in N04.
        # Roughly a third of each bay is occupied by warm and cool practicals.
        for side in (-1,1):
            xx=x+width*.219*side
            F.box(m,(xx,y-.021,z+.821*h),(.272*width,.034,.064),'CoolOpal',tone(warm,1.,166))
            F.box(m,(xx,y-.018,z+.285*h),(.368*width,.023,.043),'Metal','705c55')
            for jj in range(5):
                hh=h*(.06+.094*((seed*17+jj*11+side)%7)/7)
                F.box(m,(xx+width*.061*(jj-2),y-.018,z+.285*h+.5*hh),(.034*width,.024,hh),'Room',tone(warm,.815,143-jj*14))
    if occupied:
        left=x-width*.5;right=x+width*.5
        if style in (0,1,3):
            for i in range(6):
                u=left+(i+.5)*width/6
                F.box(m,(u,y-.005,z+.49*h),(.044,.022,h*.91),'Room',tone(warm,.84,glow*.36),omit='BLR')
        elif style in (2,5):
            for i in range(ra.randint(2,4)):
                hh=ra.uniform(.12,.61)*h
                xx=ra.uniform(left+width*.16,right-width*.16)
                F.box(m,(xx,y-.013,z+hh*.5),(ra.uniform(.07,.23)*width,.019,hh),'Glass',tone(daycolor,.96,glow*.42),omit='BLR')
            F.box(m,(x,y-.025,z+h*.78),(width*.73,.03,.051),'Lamps',tone(warm,1.,glow*.7),omit='B')
        else:
            for j in range(5):
                F.box(m,(x,y-.016,z+h*(.9-j*.08)),(width*.92,.023,.038),'Room',tone(warm,.55,glow*.39),omit='BLR')
    elif shine>.48:
        # Lacquered black panes and a narrow streak from the quay.
        F.box(m,(x,y-.017,z+.55*h),(width*.974,.012,.031),'Glass','767066',omit='B')
    for s in (-1.,1.):
        F.box(m,(x+s*width*.5,y-.037,z+h*.5),(.097,.112,h+.06),'Beam',color,omit='B')
        F.box(m,(x,y-.053,z+(.5+.5*s)*h),(width+.15,.149,.10),'Beam',color,omit='B')
    n=max(1,round(width/(.87 if kind=='F' else 1.08)))
    for i in range(1,n):
        F.box(m,(x-width*.5+width*i/n,y-.069,z+h*.5),(.061,.099,h-.06),'Lacquer',color,omit='B')
    if quality:
        for i in range(n):
            xc=x-width*.5+width*(i+.5)/n
            if style in (0,3,4) or not occupied:
                if style in (0,4):
                    F.place(w,'Carving_3',(xc,y-.111,z+h*.5),(width/n-.049,.73,h*.913))
                else:
                    F.place(w,'Carving_2',(xc,y-.122,z+h*.841),(width/n-.061,.85,h*.235))
                    if style==3:
                        F.place(w,'Carving_4',(xc,y-.108,z+h*.205),(width/n-.046,.73,h*.34))
            if occupied and i==0 and style==2:
                F.box(m,(xc,y-.14,z+h*.69),(width/n-.12,.025,.018),'Bronze','ba8d41')
    if h>1.55 and style not in (0,4):
        F.box(m,(x,y-.108,z+h*.709),(width+.08,.094,.063),'Lacquer',OAK,omit='B')

def screen(m,F,x,y,z,width,h,seed,alabaster=True,rich=True):
    # Rectangular relief panels between storeys, white ochre plaster and carved frames
    v=seed%5;h0=h*.76;w0=width*.896
    base=ALABASTER[seed%6] if alabaster else 'aa8963'
    F.box(m,(x,y,z),(width,.082,h),'Emboss',tone(base,1.,25),omit='B')
    F.box(m,(x,y-.047,z),(w0,.053,h0),'Lacquer',MULLIONS[v],omit='B')
    F.box(m,(x,y-.082,z),(w0-.082,.032,h0*.809),'Emboss',tone(base,.85,47),omit='B')
    if not rich:return
    if v in (0,2,4):
        F.place(m.world,'Carving_5',(x,y-.113,z),(w0*.90,1.,h0*.69))
    else:
        a=w0*.394;b=h0*.331
        pts=[(-.82*a,-b),(.82*a,-b),(a,-.54*b),(a,.54*b),(.82*a,b),(-.82*a,b),(-a,.54*b),(-a,-.54*b)]
        for p,q in zip(pts,pts[1:]+pts[:1]):
            F.beam(m,(p[0]+x,y-.12,p[1]+z),(q[0]+x,y-.12,q[1]+z),.041,'Beam',OAK,.041)
        if v==1:F.place(m.world,'Carving_2',(x,y-.127,z),(w0*.51,.63,h0*.55))
        if v==3:
            F.tube(m,(x,y-.104,z),(x,y-.151,z),min(b*.68,.223),'Bronze','976b3f',16)
    if seed%5==0:
        ascender(m,F,x,y-.175,z-h*.45,min(.6,width*.51),h*.81,.52,soft=True)

def tier(m,F,length,z0,z1,stories,seed,kind='F',terraces=(),sheds=(),strings=(),ornate=True,start=0,upper=False):
    w=m.world
    ra=random.Random(seed)
    baycount=max(1,round(length/(3.28 if kind=='F' else 3.73)))
    bay=length/baycount
    height=(z1-z0)/stories
    artisan=seed%4==0 or ornate
    for j in range(start,stories):
        bottom=z0+j*height
        top=bottom+height
        isbal=j in terraces
        eave=(j+1) in sheds
        chandelier=(j+1) in strings
        contrast=.939 if upper else 1.152
        # Aggregated illumination from eave fixtures on the plaster infill.
        brightspan=((seed*7+j*3)%9 in (1,5,6)) or (kind=='F' and seed in (4,5,6) and j in (1,2))
        for i in range(baycount):
            x=(i+.5)*bay-length*.5
            k=(seed*523+j*103+i*53)
            color=ra.choice(ALABASTER)
            lit=ra.uniform(.214,.572) if ra.random()<.219 else ra.uniform(.018,.097)
            # Stucco backs remain in shadow behind the wooden members
            luminous=1.22 if brightspan else .626
            scale=(.817 if upper else 1.)*(1.+.23*sin(seed*4.69+i*1.246+j*.40))
            if F.o[0]>118. and F.o[1]<38. and kind in ("F","M"):scale*=.44;lit*=.36
            light0=(43. if isbal else 13.4)*luminous*scale
            light1=(46. if eave else 24.6)*luminous*scale
            if kind=='F' and seed in (4,5) and j==1:light0*=2.76
            for u,v,w0,w1 in [(0.,.21,light0,light0*.47),(.21,.725,light0*.47,light1*.244),(.725,1.,light1*.244,light1)]:
                c0=tone(color,.934,w0+lit*22.)
                c1=tone(color,.973,w1+lit*19.)
                F.quad(m,x-bay*.5,x+bay*.5,bottom+height*u,bottom+height*v,.004,'WarmRender',c0,colors=[c0,c0,c1,c1])
            winwidth=min(bay-.62,bay*ra.uniform(.62,.82));winheight=height*(.51 if artisan else .626)
            sill=bottom+height*(.293 if artisan else .193)
            if isbal:sill=bottom+.47;winheight=height*.689;winwidth=bay*.8
            dim=ra.random()<(.045 if kind=='F' else .08)
            if not dim:
                room_window(m,F,x,-.071,sill,winwidth,winheight,k,kind,ornate)
            else:
                F.box(m,(x,-.059,sill+winheight*.5),(winwidth,.13,winheight),'Stucco','fbddae',omit='B')
                F.place(w,'Carving_2',(x,-.166,sill+winheight*.56),(winwidth*.84,1.2,winheight*.827))
            if artisan and not isbal:
                screen(m,F,x,-.058,bottom+height*.151,bay-.302,height*.238,k,True,ornate)
            elif not isbal:
                F.box(m,(x,-.053,bottom+height*.113),(bay-.08,.112,height*.151),'Lacquer','bb956d',omit='B')
                F.box(m,(x,-.107,bottom+height*.113),(bay-.379,.026,height*.093),'Emboss',tone('e7cdab',1.,19),omit='B')
            if ornate and not isbal and (k%3==0 or height>4.28):
                F.place(w,'Carving_1',(x,-.143,top-height*.107),(bay-.52,.97,max(.22,height*.098)))
            if chandelier and (j>0 or ra.random()>.33):
                count=max(2,round(bay/1.12))
                for l in range(count):
                    u=x+bay*((l+.5)/count-.5)
                    F.place(w,'Lantern_0' if seed%3 else 'Lantern_1',(u,-1.01 if eave else -.55,top-.381),ra.uniform(.841,1.039))
            if isbal and (k%5 in (1,4)) and ornate:
                plaque(m,F.pt(x,-1.379,bottom+.75),min(2.18,bay*.776),.595,shops[(seed+j+i)%len(shops)][1],angle=F.angle,font=k%3,board='6e1913',ink='ffd39b',edge=True)
        for i in range(baycount+1):
            x=-length*.5+i*bay
            # Post, plastered light well, steel cap and warm architectural lighting
            side=.504 if i in (0,baycount) else .412
            F.box(m,(x,-.129,bottom+height*.5),(side,.294,height+.035),'Beam',ra.choice(MULLIONS),omit='BDT')
            F.box(m,(x,-.286,bottom+height*.52),(.79*side,.049,height*.889),'Stucco','ba9165',omit='B')
            for s in (-1,1):
                F.box(m,(x+s*side*.437,-.325,bottom+height*.5),(.049,.108,height-.056),'Lacquer',ROSY,omit='BDT')
            if i>0 or seed%3 or upper:
                pool=.969 if (i+j*2+seed)%7<4 else .728 if i%3 else .469
                warm=ra.uniform(.49,1.49)*contrast*pool
                if ra.random()<.091:warm*=.221
                cut=bottom+(.22 if isbal else height*.292)
                ascender(m,F,x,-.331,cut,side*.847,top-cut-.155,warm,'Uplight',not ornate)
                if kind!='U' and warm>.69:
                    # Angled reflector, recess and glass window. Avoid floating glows.
                    F.box(m,(x,-.362,cut+.063),(.218,.182,.131),'Metal','8d6244',omit='B')
                    F.box(m,(x,-.365,cut+.133),(.174,.143,.012),'NightSconce',tone('ffda94',1.,231),omit='BDLRF')
            if j==stories-1:F.place(w,'Bracket',(x,-.259,top-.553),(.966,.93,1.))
            if i==0 and kind=='F' and j>1 and seed%3!=2:
                F.box(m,(x-.049,-.40,bottom+.25),(.307,.341,.135),'Lacquer','93673c')
        for d,t,ww in [(.0,.21,.304),(.937,.135,.358)]:
            F.box(m,(0,-.098,bottom+d*height),(length+.248,ww,t),'Beam','c99c79',omit='B')
        if isbal:
            balcony(m,F,0,-1.24,bottom,length-.01,1.205,1.035,(j+seed)%2,ornate)
        if eave and j+1!=stories:
            canopy(m,F.pt(0,-.12,top-.31),length+.428,depth=1.335 if kind=='F' else 1.059,angle=F.angle,seed=j+seed,light=.86,rich=ornate)
        elif eave or j+1==stories:
            if ornate:
                for i in range(max(4,int(length*1.8))):
                    if (i+seed)%31:
                        F.place(w,'WarmBulb',(-length*.5+(i+.5)*.56,-.50,top-.177),1.)
            if j+1==stories:
                F.box(m,(0,-.252,top-.113),(length+.352,.293,.218),'Lacquer',OAK,omit='B')
        if j>0 and j%2==1 and (seed%4==1 or seed%4==3):
            for x in (-length*.5,length*.5):
                lampstring(w,F.pt(x,-.618,top-.354),3,1,1.01)
    if not upper and stories>1:
        F.box(m,(0,-.112,z0+start*height),(length+.16,.38,.18),'Lacquer','fae5a8',omit='B')


def standing_lamp(m,F,x,y,z,gold=True,scale=1.):
    p=F.pt(x,y,z);w=m.world
    F.tube(m,(x,y,z),(x,y,z-.32*scale),.009,'Metal','352b25',6)
    m.orb(add(p,(0,0,-.37*scale)),(.139*scale,.139*scale,.12*scale),'Lamps','ffd591' if gold else 'f6f6ee',18,10)
    F.tube(m,(x,y,z-.12*scale),(x,y,z-.348*scale),.058*scale,'Metal','57432c',14,.254*scale)
    F.tube(m,(x,y,z-.348*scale),(x,y,z-.38*scale),.255*scale,'Bronze','996936',14,.253*scale)

def merchandise(m,F,x,y,z,l,seed,mode='tea'):
    """Small trays and turned tea jars. Local handcrafted product retail."""
    r=random.Random(seed)
    height=.87
    F.box(m,(x,y,z+.44),(l,.623,.834),'Lacquer',OAK,bevel=.022)
    F.box(m,(x,y,z+.901),(l+.138,.753,.082),'Oiled',WHITE,bevel=.018)
    for s in [-1,0,1]:
        u=x+s*l*.311
        F.box(m,(u,y-.319,z+.468),(l*.298,.042,.682),'Beam','dba47f',omit='B')
        F.box(m,(u,y-.354,z+.468),(l*.263,.052,.59),'Lacquer',VARNISH,omit='B')
        F.place(m.world,'Carving_5',(u,y-.384,z+.493),(l*.221,.61,.392))
        # Containers in a row
        q=r.choice(['19596c','833f1f','737e5b','a82718','dec994','b69a62','4b5457','75552a'])
        count=max(1,int(l*.311/.203))
        for j in range(count):
            pos=u+(j-(count-1)*.5)*(l*.273/count)
            H=r.uniform(.163,.279)
            if mode=='food':
                m.orb(F.pt(pos,y-.04,z+.998),(.092,.089,.079),'Enamel',q,12,8)
                m.orb(F.pt(pos,y-.039,z+1.044),(.075,.075,.041),'Matte',r.choice(['bf641d','ca8237','ebca8b']),9,6)
            else:
                rr=r.uniform(.056,.079)
                F.tube(m,(pos,y,z+.947),(pos,y,z+.94+H),rr,'Enamel',q,12,rr*1.08)
                F.tube(m,(pos,y,z+.94+H),(pos,y,z+.992+H),rr*1.08,'Bronze','c89648',12,rr*.71)
                F.tube(m,(pos,y,z+.94+H*.26),(pos,y,z+.94+H*.74),rr*1.044,'Silk','e6bd80',24,rr*1.091,caps=False)
                text(m,F.pt(pos,y-rr*1.104,z+.94+H*.5),'茶' if seed!=24 else '渝',.061,'6b1f18',0,F.angle,mat='Print')
    return F.pt(x,y-.887,z)

def shop(m,F,x,length,z,h,depth,index,walkin=False,main=False,entrance=False):
    w=m.world;r=random.Random(index*193+55)
    # Isolate the recessed shop, so both sides of its cavity receive dedicated Lumen surface cards.
    m=w.mesh('Shop_%03d'%len(w.play.setdefault('stores',[])),'Hongyadong',origin=F.pt(x,depth*.47,z+h*.5))
    w.play['stores'].append(dict(p=F.pt(x,0,z),length=length,depth=depth,h=h,id=index,entrance=entrance,angle=F.angle))
    word,special,font=shops[index%len(shops)]
    # The front row nearest the lower arch has three different commercial interiors.
    boutique=main and 106.31<F.pt(x,0,z)[0]<121.64 and z<.50
    if boutique:
        center=x+.12*length
        iy=depth-.98
        w.play.setdefault('counters',[]).append({'id':index,'name':word,'p':list(F.pt(center,iy-.91,z))})
    full=length>.1
    cool=index%6==1
    accent= 'cde7ff' if cool else ('ffd699' if index%4 else 'fff1d7')
    backw=length-.13
    # Recessed lighting and an actual public threshold
    F.box(m,(x,depth-.046,z+h*.5),(length-.025,.215,h),'StuccoLight',tone('e9cda2',1.,79 if walkin else 141),omit='BTD')
    # The street apron ends at 0.336 m. Inset the plinth under the wearing
    # course and give the public threshold a single exposed finish.
    F.box(m,(x,depth*.5,z-.063),(length,depth+.16,.14),'Pavement','c1ab92',omit='BD')
    F.box(m,(x,depth*.5-.24,z+h-.172),(length,depth+.565,.309),'Oiled',r.choice(MULLIONS),omit='B')
    for s in (-1,1):
        u=x+s*(length*.5-.054)
        F.box(m,(u,depth*.5,z+h*.5),(.111,depth,h),'Brick','dbbb91',omit='BTD')
        F.box(m,(u,-.074,z+h*.5),(.258,.342,h+.019),'Beam',OAK,bevel=.014)
        F.box(m,(u,-.075,z+.25),(.322,.412,.49),'Stone','ded2ba',bevel=.032)
        for lift in [h-.73,h-.56]:
            F.box(m,(u,-.103,z+lift),(.32,.381,.071),'Bronze',DULLGOLD,bevel=.008)
        if walkin:
            pp=F.pt(u,depth*.5,z+h*.5)
            w.collide(pp,(.255,depth+.18,h),F.angle)
        F.place(w,'Bracket',(u,-.115,z+h-.556),(.71,.53,.747))
    if entrance:
        # A recessed, lit, two-door lift lobby
        for u in (-1.51,1.51):
            xu=x+u
            F.box(m,(xu,depth-.327,z+1.503),(2.61,.294,3.024),'Stone','c7bfb3',bevel=.044)
            F.box(m,(xu,depth-.534,z+1.366),(2.26,.245,2.733),'Metal','957451',bevel=.023)
            for s in [-1,1]:
                F.box(m,(xu+s*.511,depth-.671,z+1.268),(1.007,.058,2.53),'Metal','a69c80',bevel=.009)
                F.box(m,(xu+s*.516,depth-.711,z+1.355),(.66,.014,1.81),'Film','4d4640',omit='B')
                F.box(m,(xu+s*.509,depth-.733,z+1.385),(.563,.026,1.708),'Glass','27211f',omit='B')
            F.box(m,(xu,depth-.701,z+2.644),(.662,.029,.14),'Metal','1c1918',omit='B')
            text(m,F.pt(xu,depth-.724,z+2.65),'1 ↑',.143,'ff4221',2,angle=F.angle)
            F.box(m,(xu+1.26,depth-.541,z+1.26),(.155,.127,.427),'Metal','9a8a66',bevel=.014)
            F.tube(m,(xu+1.26,depth-.603,z+1.35),(xu+1.26,depth-.625,z+1.35),.042,'Lamps','eb8840',12)
        word='观景电梯';special='一层  四层  十一层';font=2
        plaque(m,F.pt(x,depth-.561,z+3.31),5.6,.53,special,2,F.angle,board='293c41',ink='fbebcd')
        w.collide(F.pt(x,depth-.43,z+1.6),(length,.78,3.31),F.angle)
    else:
        # Narrow timber shelves, a menu strip and a worktop
        if length>2.2 and not boutique:
            center=x if (not walkin or length<4) else x+length*.12
            l=min(3.84,max(1.15,length*(.72 if not walkin else .57)))
            iy=max(.118,depth-(.98 if walkin else .57))
            pos=merchandise(m,F,center,iy,z,l,index,'food' if index%3!=0 else 'tea')
            if walkin:
                w.collide(F.pt(center,iy,z+.51),(l+.11,.72,1.02),F.angle)
                if main:w.play.setdefault('counters',[]).append({'id':index,'name':word,'p':list(pos)})
            for h1 in (1.49,2.045):
                F.box(m,(center,depth-.255,z+h1),(l+.22,.26,.042),'Beam',OAK)
                F.box(m,(center,depth-.376,z+h1+.012),(l*.99,.031,.026),'Trace',tone(accent,1.,126))
                n=max(3,min(11,round(l/.26)))
                for k in range(n):
                    xx=center-l*.5+(k+.5)*l/n
                    q=r.choice(['b88951','ae3316','842919','24716a','d6b46b','875337'])
                    F.box(m,(xx,depth-.241,z+h1+.144),(l/n*.78,.119,r.uniform(.189,.314)),'Enamel',q,omit='BD')
                    F.box(m,(xx,depth-.305,z+h1+.154),(l/n*.5,.014,.112),'Silk','e4cf96',omit='BD')
                    if walkin:
                        caption=(['花椒','麻油','豆豉','红油','香辣','海椒'] if index in (1,2,11,13,24,26,33) else ['青茶','花茶','桂花','陈皮','红茶','柚子'])[(k+index)%6]
                        text(m,F.pt(xx,depth-.316,z+h1+.159),caption,.061,'58201d',0,F.angle,width=min(.141,l/n*.436),mat='Print')
                        F.box(m,(xx,depth-.392,z+h1-.002),(.071,.006,.035),'Panel','f2e6ce')
                        text(m,F.pt(xx,depth-.396,z+h1-.002),str(5+k*2),.027,'301d14',2,F.angle,mat='Print')
            if h>3.01:
                plaque(m,F.pt(center,depth-.337,z+2.72),min(l+.336,3.69),.46,special,2,F.angle,'702219' if not cool else '246263','ffe7b3')
        if walkin:
            # Attendants and seats are positioned by the shared prop pass
            if length>4.6:
                w.play.setdefault('interiors',[]).append(dict(i=index,a=F.angle,p=list(F.pt(x-length*.284,depth*.437,z)),shop=word,width=length,back=depth))
            if index in (1,2,5,11,13,17,7) and not boutique:
                w.vfx.append(dict(type='steam',p=list(F.pt(center,iy-.04,z+1.10)),scale=.71))
    # Glazed frontage left and right of the main opening
    jamb=(length-.38)*.5
    if length>2.28 and not entrance and not boutique:
        n=max(2,round(length/1.37))
        for k in range(n+1):
            u=x-jamb+k*2*jamb/n
            if not walkin or abs(x-u)>max(.67,length*.17):
                F.box(m,(u,-.037,z+h*.421),(.061,.095,h*.847),'Metal','4c3323',omit='B')
                if k<n and (not walkin or abs(x-u-jamb/n)>length*.237):
                    ww=2*jamb/n-.07
                    F.box(m,(u+jamb/n,-.028,z+.347),(ww,.089,.641),'Lacquer','be9574',omit='BD')
                    F.place(w,'Carving_1',(u+jamb/n,-.087,z+.354),(ww*.926,.711,.502))
                    F.box(m,(u+jamb/n,-.036,z+2.645),(ww,.062,.312),'Lacquer',tone('cc9c6a',.86),omit='B')
                    F.place(w,'Carving_1',(u+jamb/n,-.089,z+2.646),(ww*.926,.791,.284))
    F.box(m,(x,-.033,z+h-.171),(length,.304,.352),'Lacquer',VARNISH,omit='B')
    # Store signage deliberately differs by tenancy and by frontage width
    sz=.82 if h>3.97 else .651
    bh=min(h-.503,3.434)
    if length>1.94:
        palette=[('68201a','ffe3a4'),('1d2a29','b2edff'),('7b1009','ffb670'),('351819','ff7a28'),('263730','ffdc74'),('441800','ffae42'),('223f46','f1ecd6')]
        board,ink=palette[index%len(palette)]
        if entrance:board='1a363d';ink='ffecbe'
        plaque(m,F.pt(x,-.306,z+bh),min(length*.876,sz*len(word)*1.36),sz,word,font,F.angle,board,ink,rim='ffab3b' if index%3==0 else 'd8a859',edge=index%3==0)
        if index%4==1 and length>3.:
            plaque(m,F.pt(x+length*.41,-.665,z+2.572),.48,1.525,special,2,F.angle+90,'772311','ffdb9d',vertical=True)
            F.box(m,(x+length*.41,-.348,z+3.29),(.081,.755,.081),'Metal','745634')
    count=max(1,round(length/2.55))
    for i in range(count):
        u=x+((i+.5)/count-.5)*length
        standing_lamp(m,F,u,max(depth*.29,.38),z+h-.295,not cool,.88)
        F.box(m,(u,.109,z+h-.453),(length/count*.82,.059,.071),'Strip',tone(accent,1.,176),omit='B')
    # Back bar lighting, with warm-cool variation, under a physical light tray.
    shade=['ffdfb9','fff0dc','fff0e2','ffd393','e4f1ff','e9f3ff','ffdbad','ffc194','ffdfb2'][index%9]
    if h>2.62:
        xg=x+(.076*length if walkin and not entrance else 0)
        lumy=max(.31,depth*.462)
        lumz=z+min(3.58,h-.589)
        F.box(m,(xg,lumy,lumz+.018),(length*.571,.282,.129),'Metal','78655b',bevel=.017)
        F.box(m,(xg,lumy,lumz-.046),(length*.55,.249,.029),'Lamps',tone(shade,1.,187))
        w.light(F.pt(xg,lumy,lumz-.112),shade,(710 if walkin else 381)*clamp(length/4.1,.66,1.6),
            min(6.4,2.81+.68*depth),F.pt(xg,depth*.91,z+1.26),source=.245,group='Kitchen',type='rect',
            shadow=walkin,size=[length*.52,.39])
        if not entrance and length>2.2 and h>3.01 and not boutique:
            F.box(m,(center,depth-.429,z+2.407),(l+.141,.163,.067),'Metal','957246',bevel=.01)
            F.box(m,(center,depth-.46,z+2.372),(l+.066,.098,.025),'Lamps',tone(shade,1.,227))
    if main or r.random()>.59:
        w.light(F.pt(x,.017,z+min(2.88,h*.72)),accent,552 if walkin else 281,5.35 if walkin else 3.88,
            F.pt(x,-.81,z+.1),outer=67,inner=21,source=.145,group='Retail')
    if not entrance and index%3!=0:
        for u in (x-length*.5+.446,x+length*.5-.446):
            F.place(w,'Lantern_1',(u,-.547,z+bh+.123),.77)
    if not walkin:
        w.collide(F.pt(x,depth*.5-.06,z+h*.48),(length-.07,depth+.29,h*.96),F.angle)
    else:
        w.collide(F.pt(x,depth-.05,z+h*.49),(length,.25,h*.98),F.angle)

def porch(m,x,y,z,width,top,seed,front=-1.54,height=1.83,retail=True):
    w=m.world;F=Frame((x,y,0))
    depth=abs(front)
    color='f0c990'
    for s in [-1,1]:
        u=s*(width*.5-.38)
        F.tube(m,(u,front,z),(u,front,top-.13),.171,'Beam',color,16)
        for level,r,r2,h in [(0,.338,.316,.148),(.148,.257,.214,.375),(.50,.234,.216,.117),(.636,.206,.199,.083)]:
            F.tube(m,(u,front,z+level),(u,front,z+level+h),r,'Stone' if level<.63 else 'Bronze','e0ceab',12,r2)
        w.collide(F.pt(u,front,(z+top)*.5),(.437,.427,top-z))
        F.place(w,'Bracket',(u,front,top-.457),(1.22,.66,.9))
        lampstring(w,F.pt(u+s*.333,front-.485,top-.079),2,1,1.11)
        ascender(m,F,u,front-.176,z+.723,.237,min(3.4,top-z-.891),.75,'TimberLight')
    for a in (0,.231):
        F.box(m,(0,front,top-.213+a),(width-.49,.331,.168),'Beam','f9cd96',bevel=.022)
    roof(m,F.pt(0,front*.48,top+.019),width+.36,depth+1.624,height,'gable',seed=seed,hero=True)
    if retail and top-z>5.95:
        balcony(m,F,0,front-.044,z+4.18,width-.35,depth+.05,1.062,1)
        F.box(m,(0,front+.445,z+5.771),(width-.948,.197,2.947),'StuccoLight',tone('e9ad66',1.,51))
        for i in range(3):
            a=(width-.97)/3
            room_window(m,F,(i-1)*a,front+.312,z+4.774,a-.146,2.26,seed+257*i,'F')
        plaque(m,F.pt(0,front-.157,z+6.57),min(3.035,width*.48),.763,shops[seed%len(shops)][1],0,board='8a100b',ink='ffbb80',edge=True)
    if retail and seed%3==1:
        plaque(m,F.pt(0,front-.27,top+.324),min(width*.453,1.94),.756,shops[seed%len(shops)][0],0,board='891714',ink='ffcc95',edge=True)
    w.light(F.pt(0,front+.24,top-.568),'ffc37c',865,7.24,F.pt(0,front+.02,z),outer=47,inner=21,source=.144,group='Lantern')


def block(w,b):
    code,x0,x1,y,d,z0,z1,n,style,rise,source=b
    kind=code[0];idx=int(code[1:]);seed=idx+{'F':2,'M':23,'U':48}[kind]
    ra=random.Random(seed)
    if kind=='F':d=min(d,(12.64 if code in ('F16','F17') else 14.392)-y)
    if kind=='M':y=max(y,17.70)
    # Two western end bays enclose the OSM 1446709315 stairs. Retain the
    # detailed outer faces and open the shell for the three internal runs.
    if code=='M01':d=12.17
    if code=='U01':y=31.485;d=16.115
    center=(x0+x1)*.5;mx=x1-x0;pitch=(z1-z0)/n
    F=Frame((center,y,0))
    m=w.mesh('HYC_'+code,'Hongyadong',origin=(center,y+d*.5,(z0+z1)*.5))
    # Keep the retail shell open through its recess. High volumes have no hidden window geometry.
    isbase=kind=='F'
    zshell=z0+pitch if isbase else z0
    if code in ('M01','U01'):
        def seamwall(a,b,v,t,zmin,zmax):
            ctr=((a+b)*.5,(v+t)*.5,(zmin+zmax)*.5)
            dim=(b-a,t-v,zmax-zmin)
            m.box(ctr,dim,'Stucco',ra.choice(ALABASTER))
            w.collide(ctr,dim)
        if code=='M01':
            seamwall(x0,x1,y+.072,y+.318,zshell,z1)
            seamwall(x0,x0+.237,y,y+d,zshell,z1)
            seamwall(x1-.217,x1,y,y+d,zshell,z1)
            seamwall(x0,x1,y,y+d,12.50,12.736)
            seamwall(x0,x1,y,y+d,z1-.149,z1)
        else:
            seamwall(x1-.358,x1,y,y+d,22.11,40.538)
            seamwall(x0,x1,y,y+d,42.724,42.86)
            seamwall(x0,x1,47.40,47.58,zshell,40.42)
    else:
        F.box(m,(0,.105+(d-.08)*.5,(zshell+z1)*.5),(mx-.124,d-.066,z1-zshell+.013),'Stucco',ra.choice(ALABASTER))
        w.collide(F.pt(0,d*.5,(zshell+z1)*.5),(mx-.083,d,z1-zshell))
    if isbase:
        xp,wp,sheds,strings,terraces,ornate,depth,recipe=FEATURES[code]
        F.box(m,(0,(d+depth)*.5,z0+pitch*.5),(mx-.07,d-depth,pitch),'Brick',ra.choice(ALABASTER),omit='T')
        w.collide(F.pt(0,(d+depth)*.5,z0+pitch*.5),(mx-.05,d-depth,pitch))
        F.box(m,(0,d*.5,z0-.366),(mx-.01,d+.096,.652),'Stone','ecddc2')
        if code=='F11':
            shop(m,F,0,mx-.06,z0,pitch,depth,recipe,True,True,True)
        else:
            nshop=1 if code in ('F06','F08','F13') else max(1,round(mx/5.4))
            for j in range(nshop):
                xx=(j-(nshop-1)*.5)*mx/nshop
                k=(recipe+([0,17,26][j] if j<3 else j*7))%len(shops)
                shop(m,F,xx,mx/nshop-.06,z0,pitch,depth,k,code in FSTORES,True)
        tier(m,F,mx-.24,z0,z1,n,seed,kind,terraces,sheds,strings,ornate,1)
        if xp is not None:
            tall=code in ('F02','F05','F09','F11')
            top=8.374 if tall else (pitch+.48)
            porch(m,xp,y,z0,wp,top,recipe,-1.78 if code!='F11' else -1.57,
                min(2.05,wp*.233),code!='F11')
        elif code in ['F04','F08','F10','F13','F15','F16','F18']:
            canopy(m,F.pt(0,-.22,pitch+.2),mx-.13,1.65,.74,seed=seed,rich=True)
        if code in ['F01','F03','F05','F09','F10','F12','F13','F18']:
            # Distinct wall blades above the bustle. Project from the corners.
            sign=shops[recipe][1]
            s=-1 if idx%2 else 1
            x=mx*.5*s-s*.314
            F.box(m,(x,-.766,z0+pitch+2.491),(.12,1.45,.112),'Bronze',DULLGOLD)
            F.box(m,(x,-.766,z0+pitch+6.666),(.12,1.45,.112),'Bronze',DULLGOLD)
            plaque(m,F.pt(x,-1.512,z0+pitch+4.584),.834,4.644,sign,(seed%4),board='7c1a0b' if idx%2 else '242329',ink='ffd768' if idx%2 else 'ff1d14',rim='ff8c16',vertical=True,edge=True)
        # Timber gallery on the fourth floor, facing towards the interior lane
        rear=Frame((center,y+d+.13,0),180)
        if z1>15.27:
            nr=max(1,round(mx/3.18))
            for k in range(nr):
                x=(k-(nr-1)*.5)*mx/nr
                room_window(m,rear,x,-.085,13.23,mx/nr-.395,min(2.23,z1-13.366),k+seed*71,kind,1)
                rear.box(m,(x-mx/nr*.5,-.159,14.29),(.187,.227,3.67),'Beam',OAK)
                if k%2==1:rear.place(w,'Lantern_1',(x,-.365,15.51),.706)
            rear.box(m,(0,-.082,12.774),(mx-.063,.194,.54),'Stone',WHITE)
            rear.box(m,(0,-.101,15.59),(mx-.051,.376,.153),'Lacquer',VARNISH)
    else:
        # Middle and upper masses have a visibly different cadence from the street.
        string=[n] if seed%3==2 else []
        terraces=[max(1,n-1)] if seed%5 in (0,3) else []
        sheds=[j for j in range(1,n+1) if (j+seed)%3!=0]
        if code!='U01':tier(m,F,mx-.236,z0,z1,n,seed,kind,terraces,sheds,string,seed%3!=2,0,kind=='U')
        if kind=='M':
            if idx%3 or idx in (3,6):
                plaque(m,F.pt(0,-.47,z0+3.19),min(mx*.74,4.79),.727,shops[16+idx][0],seed%5,board='4d230d' if idx%2 else '15312f',ink='ffdc9a')
            for j in range(max(1,int(mx/3))):
                F.place(w,'Lantern_1',(-mx*.5+1.55+3.03*j,-.71,z0+3.666),.95)
            w.light(F.pt(0,-.645,15.65),'ffbe72',365,4.58,F.pt(0,-1.512,12.5),inner=24,outer=65,source=.14,group='Retail')
    # Returns are individually fitted to each gap between adjacent volumes.
    for s in (-1,1):
        side=Frame((x1 if s>0 else x0,y+d*.5,0),s*90)
        if s==1 and code=='U02':
            from westhotel import along
            along(m,side)
            continue
        near=[e for e in BLOCKS if e[0][0]==kind and abs((e[1] if s>0 else e[2])-(x1 if s>0 else x0))<.06]
        nextbuilding=near[0] if near else None
        for j in range(n):
            z=z0+j*pitch
            width=d if not nextbuilding or nextbuilding[6]<z+1.3 else min(d,max(0.,nextbuilding[3]-y+.20))
            if width<.38 or (code=='U01' and s<0):continue
            cen=-s*(d-width)*.5
            bays=max(1,round(width/3.703));bw=width/bays
            side.box(m,(cen,-.054,z+.075),(width,.146,.194),'Beam',OAK,omit='B')
            for i in range(bays):
                u=cen+bw*(i-(bays-1)*.5)
                if bw>1.5:
                    room_window(m,side,u,-.067,z+pitch*.286,bw*.645,pitch*.53,seed*829+11*i+17*j,kind,isbase and (not nextbuilding or s==1))
                    if (i+j)%2==1:screen(m,side,u,-.054,z+.55,bw*.78,.724,seed+j,True,j<3 and isbase)
                side.box(m,(u-bw*.5,-.067,z+pitch*.5),(.213,.191,pitch),'Lacquer',VARNISH)
                if (i+seed)%2:
                    ascender(m,side,u-bw*.5,-.168,z+.396,.188,pitch-.512,.68,'TimberLight',True)
        if not nextbuilding and isbase:
            w.collide(side.pt(0,.115,z0+pitch*.47),(.15+d,.21,pitch),side.angle)
            side.box(m,(0,.094,z0+pitch*.5),(d,.24,pitch),'Stone','c8b495')
        if not nextbuilding and kind!='U' and code!='M01':
            for j in range(1,n,2):
                if j>1:canopy(m,side.pt(0,0,z0+j*pitch-.186),d*.879,1.053,.51,side.angle,seed=seed+j,rich=False)
    roof(m,(center,y+d*.5,z1+.022),mx+1.014,d+1.42,rise,style,seed=seed,hero=(code in ('F11','F15','F12','F04','M08','U02')),detail=1 if kind!='U' else 0,accent=.144 if code=='U02' else .95 if kind!='U' else .76)
    if kind=='F' and code in ('F02','F14','F15','F10'):
        # Small ridge dormers seen particularly clearly in N08
        count=max(2,round(mx/4.3))
        for k in range(count):
            cx=center+mx*.71*((k+.5)/count-.5)
            h=z1+rise*.344
            m.box((cx,y+d*.257,h-.23),(1.141,1.727,.883),'Beam',VARNISH)
            m.box((cx,y+d*.257-.869,h-.197),(.845,.046,.654),'FacadeGlass',tone('f8cc89',1.,93))
            w.place('Carving_3',(cx,y+d*.257-.914,h-.19),scale=(.862,.84,.653))
            roof(m,(cx,y+d*.248,h+.195),1.71,2.153,.503,'gable',seed=seed+k,detail=0,accent=.68)
    from frontage import nightwork
    nightwork(w,m,F,code,seed,mx,z0,pitch,n,d)
    w.freeze(m)

def make_blocks(w,which=None):
    for b in BLOCKS:
        if not which or b[0] in which:
            block(w,b)
            print('built',b[0],w.frozen['HYC_'+b[0]]['tris'],flush=True)
def cameras():
    return calibrated()+[
        dict(id='Street',loc=[119.,-5.14,1.87],aim=[101.6,.18,2.78],hfov=74),
        dict(id='Courtyard',loc=[122.14,15.97,14.09],aim=[149.,17.91,14.51],hfov=78),
        dict(id='Turn',loc=[143.3,-14.3,4.51],aim=[124.8,3.0,8.56],hfov=69),
        dict(id='Porch',loc=[11.32,-8.07,1.97],aim=[14.19,1.41,5.11],hfov=86.2),
        dict(id='Side',loc=[202.1,-37.7,3.3],aim=[112.,14.2,19.2],hfov=77.),
        dict(id='Shops',loc=[83.7,-2.84,2.11],aim=[77.36,1.21,2.8],hfov=80.)]
if __name__=='__main__':
    w=World('timber')
    detail_materials(w)
    make_joinery(w)
    w.cams=cameras()
    make_blocks(w,sys.argv[1:] or None)
    m=w.mesh('TestPad','Survey',origin=(95,5,0),nanite=False,collision=True)
    m.box((100,6,.144),(221,67,.388),'Pavement','e5dfce')
    m.box((95,45,6.02),(189.4,62.5,12.946),'Stone','c1b798')
    letters.save()
    w.save()

