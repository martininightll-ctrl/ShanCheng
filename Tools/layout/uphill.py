"""The strata behind Cangbai Road as visible from the bridge and the windows.
Uses OSM rings, not extra lanes for player movement. Compound footprints
are subdivided within the ring using architectural elevations and photos.
All subdivisions are estimates. Reference IDs and corrections in Logs."""
from scgeom import *
from district import horizontal_poly,topo
from craft import Frame
from curtainwall import inside
from shapely.geometry import Polygon,Point,LineString,box
from shapely import affinity,STRtree
import shapely
from site_frame import W
from bankscreen import groundreader
ground=groundreader()
def pavers(x,y):return max(ground(x,y),topo(x,y)) if (-360<x<390 and y>53 and y<308) else ground(x,y)
extra={
# OSM footprints accidentally rejected by the former focus-radius threshold
 '809713447':(6,'HU01 HD01 D10'),'809713487':(6,'HD01 N16'),
 '412612156':(7,'GBA01 HU01 HU02 HU03'),'439938686':(27,'HU01 N16'),
 '809713456':(18,'N16 D10'),'809713457':(20,'N16 D10'),'809713458':(24,'N16 D10'),
 '809713460':(13,'N16 D10'),'809713461':(10,'N16 D10'),'809713462':(7,'N16 D10'),'809713463':(12,'N16 D10'),
 '809713494':(12,'D10 GBD28'),'809713497':(8,'D10 GBD28'),
 '809713441':(11,'D10 GBD28'),'809713449':(15,'D10 GBD28'),'809713452':(11,'D10 GBD28'),
 '809713453':(16,'D10 GBD28'),'809713518':(5,'D10 D21'),'809713519':(6,'D10 D21'),
 '809713520':(9,'D10 D21'),'809713521':(7,'D10 D21'),'809713522':(7,'D10 D21'),
 '809713523':(5,'D10 D21'),'809713524':(6,'D10 D21'),'809713534':(6,'D10 GBD28'),'809713535':(7,'D10 GBD28')}
def amend(rows,shapes,elev):
    earlier={r['key'] for r in rows}
    for key,(n,ref) in extra.items():
        if key in earlier:continue
        geo,t=shapes[key]
        g=shapely.orient_polygons(geo.simplify(.338))
        p=g.centroid;x=p.x;y=p.y
        at=topo(x,y)
        if key in ('809713521','809713522'):at=max(15.93,at)
        elif key in ('809713523','809713524','809713534'):at=max(27.16,at)
        elif key=='809713487':at=68.75
        elif key=='809713447':at=77.41
        elif key=='412612156':at=64.45
        elif key=='439938686':at=86.08
        if t.get('building:levels'):n=int(t['building:levels'])
        h=float(t.get('height',51. if key=='412612156' else n*(4.65 if key in ('809713487','809713447') else 3.104)))
        rows.append(dict(key=key,at=at,n=n,levels=t.get('building:levels'),height=t.get('height'),h=h,ground=0,foot=g,
                         x=x,y=y,near=False,glass=False,ref=ref))
    for r in rows:
        key=r['key']
        if key=='412612144':
            r.update(n=43,h=195.,ref='HK05 HK06 HK07 HK08')
        if key=='1314075403':r['ref']='GBA12 N16'
        if key=='1423606094' and not r['height'] and not r['levels']:r.update(n=7,h=31.26,ref='GBA12')
        if key=='412612147' and not r['height'] and not r['levels']:r.update(n=8,h=36.71,ref='GBC11 GBB48')
        if key in ('809713490','809713517','809713518','809713519','809713520','809713521','809713522','809713523','809713524'):
            r['ref']+=' GBD28'

def ring(g):
    q=list(g.exterior.coords)
    for a,b in zip(q,q[1:]):
        L=hypot(b[0]-a[0],b[1]-a[1])
        if L<.073:continue
        yield a,b,L,degrees(atan2(b[1]-a[1],b[0]-a[0]))
def wall(m,g,z,h,mat,c):
    if h<=.01:return
    for a,b,L,y in ring(g):Frame((*a,z),y).quad(m,0.,L,0.,h,.0,mat,c)
    horizontal_poly(m,g,z+h,'Concrete',c)
def public_base(m,g,z,h,key,rounding=False):
    """Opaque stone concourse, double mullions set around warm arcade bays."""
    if rounding:
        g=shapely.orient_polygons(g.buffer(-5.104).buffer(5.104,quad_segs=5))
    wall(m,g,z,h,'Facing','a99982')
    r=random.Random(int(key))
    white=key=='809713487'
    n=max(1,round(h/4.424))
    for a,b,L,y in ring(g):
        F=Frame((*a,z),y);count=max(1,round(L/2.176));dx=L/count
        if L<.473:continue
        for j in range(n):
            u=h*j/n;v=h*(j+1)/n
            F.box(m,(L*.5,-.222,u+.16),(L+.156,.611,.45),'Anodised','827568',omit='BLR')
            if n-j<3 or j==1 or white:
                F.quad(m,-.052,L+.052,u+.136,u+.366,-.543,'ColdTube',tone('ffe3a9' if white else 'f0c183',1.,161 if white else 67))
            if white and (j==1 or j==2) and L>6.5:
                # Colour fields by the curved shop windows; no real company
                # marks or photographic ads on the game materials.
                if j==1:
                    for i in range(0,count,3):
                        q1=(j+2)*h/n
                        u0=dx*i+.196;u1=min(L,dx*(i+3))-.196
                        tint=r.choice(['eee4c5','488897','9f382e','8f7299','85c3c6'])
                        F.quad(m,u0,u1,u+.471,q1-.403,-.572,'BacklitCloth',tint)
                        c=r.choice(['ededde','ffab78','198193','955641'])
                        for k in range(7):
                            x=u0+(k+1)*.125*(u1-u0)
                            F.quad(m,x-.089,x+.089,u+1.017,u+2.392+2.311*sin(.5*k),-.592,'Soffit',c)
                continue
            for i in range(0,count,3):
                w0=dx*i;w1=min(L,dx*(i+3))
                inside(m,F,w0,w1,u+.478,v-.372,-.13,r.choice([3,5,6,9,10,12]),tone(r.choice(['deb091','c8c0a8','c7d8d3','ebc9a4']),1.,r.randint(62,148)))
        for i in range(0,count+1):
            F.box(m,(i*dx,-.23,h*.5),(.128 if i%3 else .312,.405,h),'Anodised','86766a',omit='BDT')
        F.box(m,(L*.5,-.29,h),(L+.06,1.227,.719),'Anodised','a69172',omit='BLR')
        F.quad(m,-.024,L+.024,h-.307,h+.017,-.912,'ColdTube',tone('ffdab1' if white else 'd2cbb3',1.,137))
def cathay(m,r):
    """GBA01/HU01. Red rectangular tubular lattice of the arts centre.
    Overall height comes from the architect's 51 m data sheet. The stack
    projects wider at higher levels. OSM ring stays the building envelope."""
    key=r['key'];g=r['foot'];z=r['at'];p=g.centroid
    wall(m,g,z,4.29,'Facing','73665e')
    glass_lobby(m,g,z)
    def at(sc):
        return shapely.orient_polygons(affinity.scale(g,xfact=sc,yfact=sc,origin=p))
    rng=random.Random(19719)
    for j,h in enumerate([4.15,9.81,15.37,21.46,27.71,33.92,40.39,46.03]):
        hh=5.84 if j<2 else 6.913 if j<6 else 5.96 if j<7 else 4.016
        frame=at(.721+j*.0348)
        wall(m,frame,z+h,hh,'HeatPane','382833')
        for a,b,L,ang in ring(frame):
            F=Frame((*a,z+h),ang)
            if L<3.87:continue
            count=max(1,round(L/6.782));dx=L/count
            if L>9.8:
                for k in range(count):
                    xx=k*dx
                    inside(m,F,xx,xx+dx,.41,hh-.414,-.067,5 if k%2 else 10,tone('e7d5b8',1.,rng.randint(31,115)))
                    F.box(m,(xx+.48,-.229,.5*hh),(.211,.421,hh),'Metal','463636',omit='BDT')
            reddish='921f21' if j%3 else '7b1518'
            if F.front()[0]>.36 and j>3:
                # The deep, square museum windows have an open centre.
                for k in range(count):
                    v=k*dx+.5*dx
                    d=1.89+.77*(k%2)
                    for side in [-1,1]:
                        F.box(m,(v+side*(dx-.347)*.5,-d*.5,hh*.5),(.454,d,hh),'Anodised',reddish,omit='BD')
                        F.box(m,(v,-d*.5,hh*.5+side*(hh-.39)*.5),(dx+.017,d,.446),'InnerWall',tone(reddish,1.,157),omit='LRB')
            else:
                for lane in range(3):
                    zz=.811+lane*(hh-.688)/3.0
                    dx0=rng.uniform(.48,3.36);dx1=rng.uniform(.0,2.906)
                    dark=(lane+j)%3==2
                    col='302324' if dark else rng.choice([reddish,'812527','9e1f22','802121'])
                    dep=rng.uniform(1.61,2.83)
                    F.box(m,(.5*(L+dx1-dx0),-dep*.5,zz),(L+dx0+dx1,dep,1.031),'Anodised',col)
                    if not dark:
                        F.quad(m,-dx0,L+dx1,zz-.418,zz+.395,-dep-.031,'Soffit',tone(col,1.013,rng.randrange(60,125)))
                    for k in range((lane+j)%2,count,2):
                        x0=(k+.51)*dx;reach=dep+rng.uniform(.644,1.809)
                        F.box(m,(x0,-reach*.5,zz),(1.646,reach,1.289),'Anodised',col)
                        F.quad(m,x0-.597,x0+.597,zz-.443,zz+.443,-reach-.012,'Enamel','311d1c')
                        F.quad(m,x0-.471,x0+.471,zz-.298,zz-.175,-reach-.022,'Soffit','ca3923')
    # Upper shade screen and open walkways.
    g=at(.93)
    gallery_roof(m.world,m,g,z+50.052,key,True)
    for a,b,L,y in ring(g):
        if L>3.1:
            F=Frame((*a,z+50.04),y)
            F.box(m,(L*.5,-.396,.219),(L+.622,1.893,.541),'Soffit',tone('ad2817',1.,59),omit='D')
            for u in np.arange(1.5,L,2.78):
                F.box(m,(u,1.916,.488),(.361,5.776,.76),'Anodised','6a241d',omit='D')

def inside_ring(coords,ang,centre):
    x,y=centre
    return shapely.orient_polygons(affinity.translate(affinity.rotate(Polygon(coords),ang,origin=(0,0)),x,y))
def octagon(x,y,w,d,cham):
    p=w*.5;q=.5*d;t=cham
    return [(x+i,y+j)for i,j in [(-p,-q+t),(-p+t,-q),(p-t,-q),(p,-q+t),(p,q-t),(p-t,q),(-p+t,q),(-p,q-t)]]
def checkfoot(g,k):
    f=g.intersection(k)
    assert f.geom_type=='Polygon' and f.area>g.area*.716,(g.area,f.area)
    return shapely.orient_polygons(f)
def financial(m,g,z,h,n,k,design='buff',top=True):
    """Large read-at-a-distance storey modules. Window lights, including
    off-state reflections, remain view-dependent. No city billboard textures."""
    R=random.Random(k);floor=h/max(1,n)
    buff=design in ('buff','bronze','residence')
    bronze=design=='bronze'
    silver=design in ('needle','silver')
    skinpal=random.Random(k+'-skin')
    stone='b69c87' if bronze else skinpal.choice(['a89984','9a9f9d','948b7c','b6aca1','a79a91','bec0b5','a39f9a']) if buff else '788893' if silver else '7e8581'
    trim=tone(stone,1.246) if buff else '9ab2b9' if silver else '838d88'
    tint='546870' if buff else '435e72' if silver else '445461'
    for edge,(a,b,l,theta) in enumerate(ring(g)):
        F=Frame((*a,z),theta)
        face=(32.-a[0])*F.front()[0]+(96.-a[1])*F.front()[1]>-25.
        if l<1.67 or not face:
            if l>=2.887:
                from vista import skin
                r0=random.Random(k+'-return-'+str(edge))
                count=max(1,round(l/(3.38 if buff else 2.631)))
                skin(m,F,0.,l,0.,h,0.,tone(stone if buff else tint,1.,r0.randint(16,95) if buff else r0.randint(152,229)),
                    r0.randint(0,63),r0.randint(0,63),count,n)
                for d in range(1,n,4):
                    F.box(m,(.5*l,-.164,d*floor),(l+.024,.417,.211),'Anodised',trim,omit='LRB')
                F.box(m,(.5*l,-.251,h-.076),(l+.155,.771,.577),'Anodised',trim,omit='LRB')
            else:
                F.quad(m,0.,l,0.,h,0.,'HeatPane' if not buff else 'Facing',stone if buff else tint)
            continue
        glint=.21+.62*R.random()
        count=max(1,round(l/(3.404 if buff else 4.992)))
        dx=l/count
        stripe=R.randint(1,4)
        F.box(m,(.5*l,.619,h*.5),(l+.016,1.251,h),'Facing' if buff else 'HeatPane',stone if buff else tint,omit='LRDT')
        for j in range(count+1):
            x=j*dx
            if buff:
                F.box(m,(x,-.194,h*.5),(.441 if j in (0,count) else .36,.573,h),'Facing',tone(stone,1.169),omit='BDT')
            else:
                F.box(m,(x,-.163,h*.5),(.228,.555,h),'Anodised',trim,omit='BDT')
                if silver:
                    for frac in [.25,.75]:
                        if j==count:break
                        F.box(m,(x+dx*frac,-.114,h*.5),(.094,.24,h),'Metal','82969f',omit='BDT')
            if j==count:break
            if design=='residence' and (j+stripe)%4 in (0,1):
                P=random.Random(k+'-return-'+str(edge)+str(j))
                for k0 in range(1,n):
                    start=k0*floor
                    F.box(m,(x+dx*.5,-.477,start),(dx+.056,1.152,.251),'Facing',tone(trim,.95),omit='B')
                    F.box(m,(x+dx*.5,-.91,start+.463),(dx,.211,.608),'HeatPane' if k0%3 else 'Anodised',P.choice(['86857b','666c70','9e9991','58636b']),omit='B')
                    F.box(m,(x+dx*.5,-.986,start+.976),(dx,.073,.094),'Metal','aca798',omit='B')
                    for s in (.018,.51,.971):F.box(m,(x+s*dx,-.934,start+.674),(.073,.141,.549),'Metal','8c877f',omit='BDT')
                    if P.random()<.381:F.box(m,(x+.31*dx,-.599,start+.539),(.834,.37,.617),'Enamel','b6b2a3',omit='B')
            F.quad(m,x+dx*.5-.057,x+dx*.5+.057,0.,h,-.202,'Anodised','788586')
            if buff and j%4==stripe:
                F.box(m,(x+dx*.38,-.134,h*.5),(.642,.644,h),'Anodised',tone(stone,1.12),omit='BDT')
        for i in range(n):
            start=floor*i;topz=start+floor
            # Storeys set a common light temperature, local occupants and
            # meeting rooms still vary by three to five panes.
            off=R.random();act=(.14 if buff else .208)+(.174 if off>.79 else -.136 if off<.237 else .0)
            T=R.choice(['d6b587','d7d8ca','b1c6d1','d4c9b5','e2c599','b4cccf'])
            sill=.161*floor if buff else .103*floor
            head=.19*floor if buff else .132*floor
            for j in range(count):
                u=j*dx+.162 if buff else j*dx;v=(j+1)*dx-(.162 if buff else 0.)
                on=R.random()<act
                c=T if R.random()<.7 else R.choice(('e8ad68','afb9ad','92adc1'))
                tile=R.randrange(16 if not buff else 32)
                gain=R.randint(96,241) if on else R.randint(9,43)
                inside(m,F,u,v,start+sill,topz-head,-.074,tile,tone(c,1.,gain))
                if on and R.random()<.55:
                    F.quad(m,u+.141,v-.128,topz-head-.294,topz-head-.177,-.13,'Soffit',tone(c,1.,R.randrange(62,164)))
                if R.random()<.219:
                    width=(v-u)*R.uniform(.21,.58)
                    F.quad(m,u,u+width,start+sill,topz-head,-.102,'BacklitCloth',tone(c,.689,max(13,gain//2)))
            F.quad(m,0.,l,topz-head-.546,topz-head-.432,-.144,'Anodised',tint)
            if buff or i%4==0:
                F.box(m,(.5*l,-.121,start+.217),(l+.072,.421,.226),'Anodised' if not buff else 'Facing',trim,omit='BLR')
            if silver and i>0 and i%9==0:
                for off0 in (-.423,-.012,.398):
                    F.box(m,(.5*l,-.212,start+off0),(l+.197,.551,.261),'Anodised',trim,omit='BLR')
                    if design=='needle':F.quad(m,.051,l-.051,start+off0-.094,start+off0+.029,-.514,'Soffit',tone('c3cfde',1.,128))
        if top and n>10:
            F.box(m,(.5*l,-.184,h-.232),(l+.229,.972,.627),'Anodised',trim,omit='BLR')
            F.quad(m,-.11,l+.11,h-.426,h-.266,-.69,'Soffit',tone('ffe0ae' if buff else 'b3e4ee',1.,int(glint*178)))
            if design in ('buff','needle','bronze'):
                for x0 in np.arange(.537,l-.12,1.799):
                    F.box(m,(x0,-.318,h-.963),(.172,.344,2.48),'Anodised',trim,omit='BD')
                    F.quad(m,x0-.083,x0+.083,h-2.171,h+.112,-.51,'Soffit',tone('ffdeb5' if buff else 'a4bad3',1.,R.randrange(100,219)))
            if design=='needle':
                for x in (.094,l-.168):
                    F.box(m,(x,-.252,h*.543),(.349,.826,h*.917),'Anodised','879699',omit='BTD')
                    F.quad(m,x-.104,x+.104,h*.337,h-.37,-.682,'Soffit',tone('dfc398',1.,128))
    horizontal_poly(m,g,z+h,'Concrete','a09e90')
def cornice(m,g,z,seed,plant=True):
    R=random.Random(seed)
    q=shapely.maximum_inscribed_circle(g,tolerance=.21);x,y=q.coords[0]
    w=min(19.,q.length*1.281);a,b,L,ang=max(ring(g),key=lambda v:v[2])
    f=Frame((x,y,z),ang)
    if w<1.61:return
    if plant:
        height=R.uniform(2.31,5.17)
        f.box(m,(0.,0.,height*.5),(w,w*.921,height),'Facing','9c9c90',omit='D')
        f.box(m,(0.,0.,height),(w*1.073,w*.989,.495),'Anodised','868686',omit='D')
        for x0 in np.arange(-.43*w,.5*w,3.5):
            f.box(m,(x0,.041,height+.629),(1.688,2.36,1.114),'Anodised','7b7c7c',omit='D')
            f.tube(m,(x0,.041,height+1.149),(x0,.041,height+1.529),.632,'Anodised','a7a29b',8,.493)
        if R.random()<.71:
            f.tube(m,(0.,0.,height),(0.,0.,height+6.92),.116,'Anodised','958e84',7,.04)
            m.orb(f.pt(0.,0.,height+6.86),.113,'ColdTube','f43a23',6,4)


def special(w,m,r):
    g=r['foot'];z=r['at'];h=r['h'];key=r['key'];n=r['n']
    if key=='412612156':
        cathay(m,r)
    elif key in ('809713447','809713487','412612147','1423606094'):
        public_base(m,g,z,h,key,key=='809713487')
        gallery_roof(w,m,g if key!='809713487' else shapely.orient_polygons(g.buffer(-5.109).buffer(5.09,quad_segs=5)),z+h,key)

    elif key=='412612144':
        public_base(m,g,z,31.21,key)
        # Shared six-storey podium. HK05..08 constrain the angular return of D
        # and separate shafts. Footprint division and parapet profiles estimated.
        for j,(x,y,w0,d0,roof) in enumerate([(-41.,-18.,27.4,25.9,145.),(-6.,-16.,31.,27.6,153.),(-3.,19.,32.,28.,168.),(34.,2.,32.,43.,195.)]):
            f=inside_ring(octagon(x,y,w0,d0,3.5),-36.87,(-241.,388.))
            f=checkfoot(f,g)
            cap=roof-5.289
            financial(m,f,z+31.21,cap-31.21,37 if j==3 else 32,key+str(j),'bronze' if j==3 else 'buff')
            cornice(m,f,z+cap,key+str(j))
            if j==3:
                u=affinity.scale(f,.716,.716)
                wall(m,shapely.orient_polygons(u),z+cap,4.41,'Anodised','7d7467')
    elif key=='1314075403':
        public_base(m,g,z,31.26,key)
        financial(m,g,z+31.26,h-34.91,65,key,'needle')
        # Bright metal blades and vertical corner crown as seen in GBA12.
        for a,b,l,angle in ring(g):
            F=Frame((*a,z+h-3.65),angle)
            F.box(m,(.5*l,-.142,1.197),(l+.178,.513,2.62),'Anodised','989f99')
            for x in np.arange(.134,l,.713):
                height=2.668+.922*abs(2*x/l-1.)
                F.box(m,(x,-.412,height*.5),(.224,.277,height),'Anodised','a1b5bf')
    elif key in ('412612151','1309512033'):
        hh=27.43 if key=='1309512033' else 31.54
        public_base(m,g,z,hh,key)
        if key=='1309512033':
            shape=inside_ring(octagon(0.,0.,34.,40.,5.4),-41.,(167.,355.))
            shape=checkfoot(shape,g)
        else:shape=checkfoot(inside_ring(octagon(0.,0.,46.31,47.49,6.65),-42.,(-14.,613.)),g)
        financial(m,shape,z+hh,h-hh-5.,n-7,key,'silver')
        cornice(m,shape,z+h-5.,key)
    elif key=='439938686':
        financial(m,g,z,h-7.,n-2,key,'bronze')
        f=affinity.scale(g,.78,.78)
        financial(m,f,z+h-7.,5.81,2,key+'-crown','buff')
        # HU01. Turquoise ridged roof of the smaller classical block.
        p=g.centroid;peak=(p.x,p.y,z+h+8.3)
        for a,b,l,ang in ring(f):
            m.tri((*a,z+h-1.2),(*b,z+h-1.2),peak,'Anodised','397e82',front=(0.,0.,1.))
            m.beam((*a,z+h-1.2),peak,.256,'Metal','9f885f',.241)
    elif key in extra or (not r['near'] and hypot(r['x']-35.,r['y']-110.)<490. and (r['h']>91. or n>=10) and key not in ('809713490','1504446988') and g.area<4280):
        style='residence' if not r['glass'] else ('silver' if int(key)%2 else 'smoke')
        financial(m,g,z,h,n,key,style)
        cornice(m,g,z+h,key)
    else:return False
    return True
def test():
    from vista import shapes,selection
    rows=list(selection(lambda x,y:71.))
    amend(rows,shapes,ground)
    w=World('CityLab')
    from curtainwall import bay_materials
    bay_materials(w)
    count=0
    for t in rows:
        m=w.mesh('Block_'+t['key'],'Vista',origin=(t['x'],t['y'],t['at']))
        if special(w,m,t):
            count+=1;w.freeze(m)
        else:
            del w.meshes[m.name];del w.groups[m.name]
    print('bespoke',count)
    w.save()



def gallery_roof(w,m,foot,z,seed,red=False):
    """Overrun, ventilation drums, glass roof lights and servicing corridors
    inferred on hidden podium roofs. Only place elements inside the OSM ring."""
    rng=random.Random(int(seed)+7951)
    p=foot.centroid
    theta=max(ring(foot),key=lambda seg:seg[2])[3]
    local=affinity.rotate(affinity.translate(foot,-p.x,-p.y),-theta,origin=(0.,0.))
    f=Frame((p.x,p.y,z+.023),theta)
    inset=local.buffer(-5.284 if red else -1.404)
    if inset.is_empty:return
    a,b,c,d=inset.bounds
    pitch=6.061
    ink='514341' if red else '8e8d83'
    roof='463937' if red else 'a29c94'
    trim='594040' if red else 'a7a398'
    for u,v,l,ang in ring(foot):
        e=Frame((*u,z+.016),ang)
        e.box(m,(l*.5,.159,.454),(l+.359,.393,.944),'Facing',ink,omit='D')
        e.box(m,(l*.5,.16,.908),(l+.444,.444,.162),'Anodised',trim,omit='D')
        if not red and l>1.11:
            e.box(m,(l*.5,.17,1.29),(l+.036,.084,.102),'Metal','a59b8c',omit='D')
            for x in np.arange(.201,l,1.448):
                e.box(m,(x,.17,1.062),(.056,.053,.436),'Anodised',trim,omit='DT')
    horizontal_poly(m,foot,z+.017,'Concrete',roof)
    for row,v in enumerate(np.arange(b+pitch*.5,d-pitch*.29,pitch)):
        for col,u in enumerate(np.arange(a+pitch*.5,c-pitch*.29,pitch)):
            if not inset.contains(box(u-2.883,v-2.86,u+2.883,v+2.86)):continue
            f.box(m,(u,v,.047),(6.021,6.022,.089),'Concrete',tone(roof,rng.uniform(.839,1.023)),omit='D')
            centred=abs(u-.5*(c+a))<min(12.633,(c-a)*.201) and abs(v-.5*(b+d))<min(16.621,(d-b)*.217)
            if centred:
                # Gently raised roof monitor with glazed clerestories and
                # narrow steel mullions. Red screens remain the high silhouette.
                h=.701 if red else 1.261
                f.box(m,(u,v,h*.478),(6.06,6.057,h),'HeatPane','495056' if red else '52636c',omit='D')
                for i in range(3):
                    x=u+(i-1.)*2.018
                    f.box(m,(x,v,h+.025),(1.938,5.994,.145),'HeatPane',rng.choice(['2a363d','49525a','3a4650']),omit='D')
                    f.box(m,(x-.989,v,h+.148),(.092,6.041,.199),'Anodised',trim,omit='D')
                for y in [v-3.015,v-.024]:
                    f.box(m,(u,y,h+.146),(6.07,.105,.215),'Anodised',trim,omit='D')
            elif row%3==1 and col%3!=0:
                for s in (-1.,1.):
                    x=u+1.213*s
                    f.box(m,(x,v,.363),(1.934,4.139,.552),'Anodised',ink,omit='D')
                    f.box(m,(x,v,.663),(2.003,4.22,.159),'Metal','888780',omit='D')
                    for y in [v-1.038,v+1.038]:
                        f.tube(m,(x,y,.664),(x,y,.82),.798,'Metal',ink,12)
                        f.tube(m,(x,y,.811),(x,y,.827),.663,'Anodised','343538',12)
                        for j in range(4):
                            f.box(m,(x,y-.442+.281*j,.842),(1.07,.039,.066),'Anodised',trim,omit='D')
                f.box(m,(u,v,.415),(.325,5.889,.618),'Anodised',trim,omit='D')
            elif row%3==2:
                for x in (-1.812,1.811):
                    f.box(m,(u+x,v,.125),(.479,6.019,.082),'Facing',tone(roof,1.41),omit='D')
                f.box(m,(u,v+.883,.256),(5.998,.482,.289),'Anodised',trim,omit='D')
                for x in [-1.944,1.91]:
                    f.box(m,(u+x,v+.89,.253),(.211,.713,.379),'Metal',ink,omit='D')
            elif rng.random()<.438:
                f.box(m,(u,v,.524),(3.671,1.774,.879),'Facing',tone(ink,1.04),omit='D')
                f.box(m,(u,v,.969),(3.914,2.033,.113),'Anodised',trim,omit='D')
                for j in range(5):f.box(m,(u,v-.933,.315+j*.134),(3.482,.111,.093),'Anodised','464545',omit='BD')
def glass_lobby(m,g,z):
    """Link the low red stack to the plaza. Greenery, clerestories and
    stair flanks echo GBA01. The platform follows the mapped footprint."""
    r=random.Random(9011)
    for a,b,L,y in ring(g):
        F=Frame((*a,z),y)
        if L<.6:continue
        F.box(m,(L*.5,-.389,4.164),(L+.064,1.339,.35),'Facing','afa595',omit='BLR')
        count=max(1,round(L/4.069))
        for i in range(count):
            A=i*L/count;B=A+L/count
            inside(m,F,A,B,.098,3.799,-.09,r.choice([4,6,9,10]),tone('c8c2b0',1.,r.randrange(47,141)))
            F.box(m,(A,-.306,2.004),(.345,.724,4.152),'Anodised','473233',omit='BTD')
            F.quad(m,A,B,2.883,3.009,-.203,'Anodised','847a72')
            F.quad(m,A,B,3.871,3.953,-.774,'Soffit',tone('ffb471',1.,114))
            F.box(m,(.5*(A+B),-.123,1.933),(.092,.15,3.754),'Metal','838686',omit='BTD')
        for z1 in [4.875,5.446]:F.box(m,(L*.5,-.403,z1),(L,.065,.083),'Metal','837976')
        for u in np.arange(.117,L,2.917):
            F.box(m,(u,-.403,4.842),(.098,.092,1.22),'Metal','6d6d6d')


if __name__=='__main__':test()

