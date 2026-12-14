"""Visible backdrop on the slope above Cangbai. OSM footprints in the site frame.
D10/N16 guide illuminated bands, the pale low building and the dark glazed tower.
Older tiled apartment bay details are set dressing, not a cadastral or store inventory."""
from streets import *
from district import skyline,tower_shell,doc_heights
from craft import Frame
def compressor(w):
    m=w.mesh('WallUnit','Furnishing',auto=False,cull=183.)
    m.box((0,0,0),(.798,.325,.564),'Enamel','c6bda9',bevel=.022)
    m.box((.266,-.171,0),(.231,.021,.511),'Metal','958d81',bevel=.01)
    for j in range(6):
        m.box((.258,-.185,.132-j*.024),(.181,.009,.013),'Enamel','3a3532',omit='BDT')
    m.box((.258,-.189,-.178),(.134,.006,.057),'Panel','915853')
    q=(-.109,-.187,.004)
    m.tube(q,add(q,(0,.042,0)),.244,'Matte','363635',32)
    for i in range(4):
        t=i*pi*.5+.491
        m.beam(add(q,(0,-.008,0)),add(q,(.209*cos(t),-.008,.209*sin(t))),.069,'Metal','73766c',.031,up=(0,1,0))
    for n in range(7):
        r=.069+n*.029
        def p(a):return add(q,(r*cos(a),-.029,r*sin(a)))
        for a,b in pairs(fseq(0,2*pi,.245)):m.tube(p(a),p(b),.0048,'Enamel','d3c9b9',5,caps=False)
    for a in [0.,pi*.5]:
        d=(cos(a)*.244,0.,sin(a)*.244)
        m.beam(add(sub(q,d),(0,-.029,0)),add(add(q,d),(0,-.029,0)),.011,'Metal','b5b6a8',up=(0,1,0))
    m.tube(add(q,(0,-.05,0)),q,.05,'Enamel','868878',16)
    for s in (-1,1):
        x=s*.282
        m.box((x,.005,-.303),(.04,.395,.043),'WeatherSteel','c7ad93')
        m.beam((x,-.134,-.307),(x,.167,-.571),.028,'WeatherSteel','baa384')
    for a,b in pairs([(.394,-.06,-.19),(.456,-.06,-.18),(.483,.039,-.16),(.481,.155,.04),(.475,.214,.15)]):
        m.tube(a,b,.018,'Panel','cdcdc1',9)
    w.freeze(m)
    m=w.mesh('WindowBasket','Furnishing',auto=False,cull=193.)
    m.box((0,0,.037),(1.87,.48,.067),'Concrete','cec4b4')
    for z in [.111,.34,.85,1.36,1.76]:
        m.box((0,-.23,z),(1.83,.024,.021),'Metal','adaca2')
        for s in (-1,1):m.box((s*.912,-.002,z),(.021,.48,.021),'Metal','9d9d92')
    for x in fseq(-.912,.912,.118):m.box((x,-.236,.943),(.013,.014,1.72),'Metal','949284')
    for s in (-1,1):
        for y in [.104,-.012,-.128]:m.box((s*.916,y,.943),(.015,.014,1.72),'Metal','999989')
    w.freeze(m)
    m=w.mesh('OpenRail','Furnishing',auto=False,cull=293)
    m.box((0,-.39,.027),(2.82,.849,.16),'Facing','d8cfbb')
    for x in fseq(-1.374,1.374,.146):
        m.box((x,-.771,.543),(.026,.028,.927),'Metal','626265')
    for z in [.243,.92,1.04]:
        m.box((0,-.771,z),(2.79,.05,.052),'Metal','858783')
        for s in (-1,1):m.box((s*1.38,-.386,z),(.045,.808,.043),'Metal','717678')
    w.freeze(m)
    m=w.mesh('Laundry','Furnishing',auto=False,cull=132)
    m.tube((-1.161,-.3,1.965),(1.15,-.3,1.965),.019,'Metal','a9a79a',7)
    for s in [-1,1]:
        m.tube((s*1.069,0.,1.947),(s*1.069,-.35,1.958),.02,'Metal','a9a69a',8)
    for j,c in enumerate(['dbc899','9f6250','5c7691','f3efe2']):
        x=-.811+j*.457
        def pt(u,v):
            return (x+u*.413,-.312-.034*sin(v*3.14)-.024*sin(12.*u+v*2),1.966-(.627+.084*j)*v+.026*sin(u*6.+j)*v)
        for u,v in pairs(fseq(0.,1.,.117)):
            for a,b in pairs([0.,.21,.61,1.]):m.quad(pt(u,a),pt(u,b),pt(v,b),pt(v,a),'Silk',c)
    w.freeze(m)
WINDOW=['a68b66','f1a358','c2ac73','958364','acb2aa','c2d1dd','d9c4aa','ffce83','c4cccd','b0d5db']
OFF=['29333a','343c40','28282b','353736','283439','334445','434338','352d2b','454234']
def aged(w,t,m,F,L,seed,c,hi):
    r=random.Random(seed);levels=t['n'];pitch=t['pitch'];kind=t['kind']
    count=max(1,round(L/(3.277 if kind=='old' else 3.54)))
    dx=L/count;amb=kind=='cream'
    if dx<1.16:return
    isclose=t['y']<181 or t['x']<0
    front=F.front()[1]<.42 or t['x']<0.
    balcony=(kind in ('residential','old','round','cliffhouse') and dx>2.65 and front)
    accents=[r.choice([0,1,2,3,2,4]) for j in range(count)]
    from gradefront import extend_house
    extend_house(w,t,m,F,L,seed,dx,count,accents,front)
    for i in range(levels):
        z=i*pitch
        if not (t['key']=='809713509' and i==0 and L>20 and front) and (kind=='cream' or (i%3==0 and isclose) or kind=='round'):
            F.box(m,(L*.5,-.058,z+.174),(L+.069,.213,.218),'Stucco',hi,omit='BLR')
        if i<1 and kind in ('cliffhouse','old','cream') and front and isclose and L>8:
            continue
        for j in range(count):
            style=accents[j];x=dx*(j+.5)
            sill=.337 if style==0 else .841
            height=pitch-sill-(.592 if kind=='old' else .489)
            width=dx*(.739 if style in (0,2) else .591)
            ww=width*.5
            on=r.random()<(.247 if kind in ('old','residential','round') else .482)
            C=tone(r.choice(WINDOW),r.uniform(.57,.996),r.randrange(59,220)) if on else r.choice(OFF)
            F.quad(m,x-ww-.083,x+ww+.083,z+sill-.11,z+sill+height+.11,-.024,'Metal','4c4b4a')
            detail=random.Random(seed*379+i*41+j*2351)
            gain=detail.randint(71,219) if on else detail.randint(5,31)
            tint=detail.choice(['ebd6b3','fff3e2','a1bdcd','fed79e','ffc884','dcceaa','889aad','baced3'])
            inside(m,F,x-ww,x+ww,z+sill,z+sill+height,-.044,detail.randrange(16,32),tone(tint,1.,gain))
            if isclose and front and not amb:
                moulding='a49b8e' if kind in ('old','cliffhouse') else '989d9b'
                for a in (x-ww-.019,x+ww+.019):
                    F.box(m,(a,-.082,z+sill+height*.5),(.074,.188,height+.114),'Anodised',moulding,omit='BTD')
                F.box(m,(x,-.087,z+sill+height+.047),(width+.153,.219,.124),'Facing',tone(hi,.952),omit='B')
                if style in (0,1,3) and detail.random()<.419:
                    qx=detail.choice([-1.,1.])
                    thick=detail.uniform(.19,.28)*width
                    a=x-ww if qx<0 else x+ww-thick
                    light=tone(tint,.756 if on else .457,max(11,int(.691*gain)))
                    F.quad(m,a,a+thick,z+sill,z+sill+height,-.051,'BacklitCloth',light)
                    for d in (.143,.421,.623,.835):
                        u=a+d*thick
                        F.quad(m,u,u+.026,z+sill,z+sill+height,-.061,'InnerWall',tone(light,.698))
            F.quad(m,x-.035,x+.035,z+sill,z+sill+height,-.058,'Metal','7c7770')
            if isclose and front or amb:
                F.quad(m,x-ww,x+ww,z+sill+height*.737,z+sill+height*.737+.052,-.07,'Enamel','9a988d')
                F.box(m,(x,-.135,z+sill-.035),(width+.297,.284,.103),'Facing',hi,omit='B')
                if r.random()<.29:
                    a=r.choice([-1,1]);split=r.uniform(.12,.71)
                    x0=x-ww if a<0 else x+ww-width*split
                    F.quad(m,x0,x0+width*split,z+sill+.014,z+sill+height-.014,-.053,'BacklitCloth',tone(tint,.64,max(9,int(gain*.474))))
                if style in (3,4) and dx>2.44 and r.random()<.547:
                    F.place(w,'WallUnit',(x+max(.38*dx,ww+.329),-.172,z+sill+.397),.878)
                if balcony and r.random()<.095 and kind in ('old','cliffhouse'):
                    F.place(w,'Laundry',(x,-.053,z+.51),r.uniform(.8,.97))
            if balcony and style==0:
                F.place(w,'OpenRail',(x,-.047,z+.251),(dx*.349,1.,1.))
            elif balcony and style==2 and isclose and r.random()<.314 and i<11:
                F.place(w,'WindowBasket',(x,-.255,z+sill-.085),((width+.223)/1.87,1.,height*.614))
            if amb:
                F.box(m,(j*dx+.084,-.081,z+.5*pitch),(.228,.351,pitch),'Stucco',hi,omit='BDT')
                # N04, N08 and N16. Rounded openings with a pale incandescent lintel.
                rx=min(.373*dx,ww+.031);rz=min(rx,1.028);center=z+pitch-.587-rz
                for a in range(9):
                    th=pi*a/9;nx=pi*(a+1)/9
                    u=x+rx*cos(th);v=x+rx*cos(nx)
                    off=center+rz*sin(th);top=center+rz*sin(nx)
                    m.quad(F.pt(v,-.11,top),F.pt(u,-.11,off),F.pt(u,-.11,z+pitch-.34),F.pt(v,-.11,z+pitch-.34),'Stucco',hi,front=F.front())
                    F.beam(m,(u,-.192,off),(v,-.192,top),.119,'Emboss',tone('f4cc97',1,55),.178)
                    if front:glow_line(m,F.pt(u,-.292,off),F.pt(v,-.292,top),.026,104 if i%4 else 68,'ffce83','Trace')
                for d in (-1,1):
                    F.box(m,(x+d*rx,-.142,(z+sill+center)*.5),(.128,.16,max(.081,center-z-sill)),'Stucco',hi,omit='B')
                    if front:ascender(m,F,x+d*rx,-.241,z+sill,.122,max(.238,center-z-sill),.759,'Uplight',soft=True)
                if i in (levels-1,2):
                    F.quad(m,x-.419*dx,x+.419*dx,z+pitch-.305,z+pitch-.211,-.289,'Trace',tone('bee3ff',1.,66))
    if L>6 and front:
        for x in [L-.309]+([.336] if L>11 else []):
            F.tube(m,(x,-.191,0.),(x,-.191,levels*pitch),.074,'Enamel',c,8)
        if amb:
            F.box(m,(L*.5,-.19,levels*pitch-.264),(L,.574,.617),'Stucco','ecdebe',omit='B')
            F.quad(m,0,L,levels*pitch-.526,levels*pitch-.414,-.505,'Lamps','e1efc3')
from curtainwall import curtain,inside,counter,shell,plant_roof,plant_equipment
def retail(w,t,m,F,L,seed):
    r=random.Random(seed)
    g=t['kind'];p=t['pitch']
    n=max(1,round(L/5.7));dx=L/n
    for j in range(n):
        cx=dx*(j+.5)
        x,y,z=F.pt(cx,0,0)
        location=abs(cb(x)-y)<16.8 and -67<x<242
        zz=clamp(up_kerb(x)-z,-.793,.824) if location else 0.
        u0=j*dx;u1=u0+dx
        F.box(m,(cx,-.229,zz+1.716),(dx-.056,.522,3.54),'Metal','302f33',omit='BD')
        for k in range(4):
            a=u0+.184+k*(dx-.368)*.25;b=a+(dx-.368)*.25-.077
            F.quad(m,a,b,zz+.259,zz+2.43,-.504,'Room',tone(r.choice(['f9da95','e9d5a6','d4dfeb','c4d5ed','977552']),r.uniform(.68,.973),r.randint(111,238)))
            if k in (0,3):
                for l in range(4):
                    F.quad(m,a,b,zz+.387+l*.384,zz+.423+l*.384,-.52,'Metal','574539')
                    for q in range(5):
                        a1=a+.024+q*(b-a)*.199;b1=a1+(b-a)*.118
                        F.quad(m,a1,b1,zz+.433+l*.384,zz+r.uniform(.541,.743)+l*.384,-.526,'Enamel',r.choice(WINDOW+['b33327','74301d','971d18','527773']))
            for a1 in (a,b):F.quad(m,a1-.021,a1+.021,zz+.181,zz+2.443,-.552,'Metal','abaea7')
        F.box(m,(cx,-.541,zz+.173),(dx-.119,.252,.267),'Facing','b3987e')
        for x0 in [cx-.157,cx+.157]:F.tube(m,(x0,-.601,zz+.962),(x0,-.601,zz+1.541),.014,'Metal','e1d7ac',9)
        F.box(m,(u0,-.39,zz+1.833),(.272,.641,3.843),'Facing','d1c7b9',omit='BD')
        name,sub,idx=shops[(seed+j*5)%len(shops)]
        bg,txt=r.choice([('402e2a','f7c161'),('43252a','ff2913'),('253443','cdedff'),('792317','ffe59f'),('f4e1c6','bb1b16'),('1c425a','81e7ff')])
        plaque(m,F.pt(cx,-.607,zz+2.971),dx-.35,.851,name,idx,F.angle,bg,txt,trim=bool(j%2))
        F.box(m,(cx,-.767,zz+2.482),(dx-.12,.871,.136),'Metal','a8a299')
        F.box(m,(cx,-.971,zz+2.395),(dx-.462,.139,.045),'Strip','fbedd3')
        if location and j%2==0:
            w.light(F.pt(cx,-.96,zz+2.31),'ffd9ae' if j%3 else 'edf4ff',464,4.619,F.pt(cx,-1.58,zz+.419),outer=63.,source=.129,group='Retail')
        if j==0 or j%5==1:
            plaque(m,F.pt(cx+.919,-.28,zz+4.322),.57,2.485,sub,2,F.angle,'242936',txt,vertical=True,trim=False)
def tower(w,t):
    key=t['key'];seed=int(key)
    r=random.Random(seed)
    x,y,z,h=t['x'],t['y'],t['z'],t['h']
    kind=t['kind'];origin=(x,y,z+.5*h)
    g=shapely.orient_polygons(t['foot'])
    m=w.mesh('Hillside_'+key,'Skyline',origin=origin,gi=True)
    walls=['d1c9b6','adaba3','b69679','aa9b87','9f9d93','c4a993','dbcab1','baa58f','cac1b2']
    C={'white':'d0d1c9','podium':'d7cda8','old':'afa898','cream':'dbcabd','black':'35434a','glass':'434851','crown':'b2977f','cliffhouse':'ae895f'}.get(kind,r.choice(walls))
    hi=tone(C,1.271)
    mat='Glass' if kind in ('black','glass') else 'Moss' if kind=='old' else 'Facing'
    vanso=key=='809713486'
    ground=dict(t,n=27,h=27*t['pitch']) if vanso else dict(t,n=10,h=10*t['pitch'],roof_cap=False) if key=='809713472' else t
    if kind in ('black','glass','white'):shell(m,ground,g,mat,C)
    else:tower_shell(m,ground,mat,C)
    if vanso:
        from vstudio import studio
        studio(w,t,g)
    from gradefront import ribbon
    from district import topo
    ribbon(w,m,g,z,key,topo,C,True)
    edges=list(g.exterior.coords)
    for i,(a,b) in enumerate(pairs(edges)):
        angle=degrees(atan2(b[1]-a[1],b[0]-a[0]))
        F=Frame((a[0],a[1],z),angle)
        L=hypot(b[0]-a[0],b[1]-a[1])
        if L<.112:continue
        visible=F.front()[1]<.36
        close=18<x<230 and t['y']<143
        if kind=='podium' and visible:
            from abutment import terrace_bays
            terrace_bays(w,t,m,F,L,seed+i*28,C,hi)
        elif kind=='cream' and visible and L>4.2:
            from abutment import lantern_bays
            lantern_bays(w,t,m,F,L,seed+i*28,C,hi)
        elif kind in ('white','black','glass','podium'):
            curtain(w,ground,m,F,L,seed+i*28,C,hi)
        else:
            aged(w,ground,m,F,L,seed+i*28,C,hi)
        if not (key=='809713509' and L>20. and F.o[1]<6. and F.front()[1]<-.93) and L>9.0 and visible and ((t['y']<124 and kind in ('black','white')) or
                                  (kind in ('cliffhouse','cream','old') and (kind=='cliffhouse' or t['x']>-68))):
            if vanso and i==10:
                from vsign import entrance
                entrance(w,t,F,L)
            else:retail(w,t,m,F,L,seed+i)
        F.box(m,(L*.5,.037,h+.265),(L+.074,.369,.671),mat,hi,omit='DLR')
        if visible and (kind in ('black','cream','round','white','podium') or seed%4==0 and kind!='glass'):
            F.box(m,(L*.5,-.174,h+.431),(L,.116,.133),'Lamps' if kind in ('white','black','cream') else 'Soffit',tone('fedfae' if kind not in ('glass','white') else 'b1d9f7',1,r.randint(82,188)),omit='BD')
        if vanso and i in (1,7,10):
            from vsign import crown
            if i==10:crown(w,t,Frame(F.pt(-2.463,.029,0.),F.angle),L+5.036,i)
            else:crown(w,t,F,L,i)
        elif visible and L>13 and kind=='black' and i%2==0:
            plaque(m,F.pt(.491*L,-.459,h+1.946),min(.7*L,15.35),2.196,'江雾大厦' if kind=='black' else '行舟客舍',2,F.angle,'2f393f','8ce3fb' if kind=='black' else 'ffdc96',trim=False)
        if L>1.4 and ((close and y<120) or kind in ('podium','cliffhouse') or -66<x<5 and z>30):
            # Keep doors and shop windows physically backed by their actual footprint.
            depth=.268 if vanso or key=='809713472' else 1.306
            w.collide(F.pt(L*.5,.036,h*.5-1.),(L+.012,depth,h+2.),angle)
    horizontal_poly(m,g,z+h+.033,'Concrete','9a9991')
    plant_roof(w,m,g,t)
    w.freeze(m)
def neighbourhood(w):
    compressor(w)
    counter(w)
    plant_equipment(w)
    from gradefront import house_modules
    house_modules(w)
    w.mat(spec('Office',rough=.269,metal=.283,glow=.236))
    w.mat(pbr('WashedStone','concrete_tile_facade',3.186,strength=1.41,rough=.546,glow=.579))
    w.mat(pbr('RibStone','grey_plaster',2.791,strength=1.852,rough=.624,glow=1.01))
    total=0
    for t in skyline():
        tower(w,t);total+=1
    print('mapped context',total,'OSM footprints',flush=True)
    w.cams.extend([dict(id='Plaza',loc=[139.,64.7,42.16],aim=[65.4,87.56,47.04],hfov=77.),
        dict(id='Towers',loc=[195.57,-44.2,42.86],aim=[51.,71.9,46.2],hfov=76.),
        dict(id='Courts',loc=[-56.85,-18.52,2.22],aim=[-92.86,7.82,13.04],hfov=81.)])
if __name__=='__main__':
    w=World('context')
    detail_materials(w)
    w.cams=cameras()
    neighbourhood(w)
    w.save()

