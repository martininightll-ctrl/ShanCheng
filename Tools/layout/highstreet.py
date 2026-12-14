"""Non-playable visible continuation of the road grid on the hillside.
Use existing ways in the original metric local frame. Keeps clear of the
motor route, portico, tunnel bores, playable terraces and Cangbai deck."""
from uphill import *
from district import skyline
from scipy.ndimage import gaussian_filter1d
from shapely.ops import substring
def elevated_paths():
    limits=shapely.union_all([box(-466.,139.,404.,538.),box(-354.,77.1,-90.,140.),box(-312.,45.,-79.,98.),box(-109.,111.,-34.,151.),box(236.,124.,414.,217.)])
    seen=set()
    for k,(line,t) in W.items():
        road=t.get('highway')
        if road not in ('primary','secondary','tertiary','residential','unclassified','pedestrian','service','footway','steps','path'):continue
        if t.get('tunnel') in ('yes','building_passage') or t.get('indoor') in ('yes','room') or int(t.get('layer','0').split(';')[0])<0:continue
        if t.get('bridge')=='yes' and t.get('name')!='临江路':continue
        g=LineString(line).intersection(limits)
        if g.length<=4.:continue
        lanes=t.get('lanes','')
        n=int(lanes) if lanes.isnumeric() else (3 if road in ('primary','secondary') else 2)
        w=3.05*min(5,n)+1.47
        width=t.get('width','')
        if width.replace('.','',1).isnumeric():w=min(21.,float(width))
        if road in ('footway','path','steps'):w=2.4
        if road=='pedestrian':w=6.61
        if road=='service':w=4.98
        for j,s in enumerate(shapely.get_parts(g)):
            if s.length<4.4 or s.geom_type!='LineString':continue
            yield str(k),s,w,t
def cluster_car(w):
    for k in range(4):
        m=w.mesh('ParkedFar_'+str(k),'Vista',auto=False,shadow=True,gi=False,cull=672.)
        col0=('767c82','e8e3d4','a5914d','343a40')[k]
        m.box((0.,0.,.675),(4.401,1.758,.744),'Enamel',col0,bevel=.156)
        m.box((-.223,0.,1.15),(2.588,1.591,.723),'HeatPane','354355',bevel=.192)
        m.box((-.276,0.,1.478),(2.089,1.451,.136),'Enamel',col0,bevel=.061)
        for sign in [-1.,1.]:
            for x in [-1.386,1.406]:
                m.tube((x,.685*sign,.352),(x,.933*sign,.352),.35,'Matte','20201f',10)
                m.tube((x,.932*sign,.352),(x,.939*sign,.352),.208,'Metal','97948d',8)
            m.box((-2.193,.59*sign,.861),(.121,.476,.16),'Soffit',tone('c53524',1.,111),omit='D')
            m.box((2.178,.59*sign,.781),(.161,.466,.18),'Anodised','b3bfc0',omit='D')
        w.freeze(m)
    m=w.mesh('HillLamp','Vista',auto=False,gi=False,cull=737.)
    m.tube((0.,0.,-.316),(0.,0.,7.825),.118,'Anodised','777f79',8,.065)
    m.tube((0.,0.,-.421),(0.,0.,.867),.229,'Concrete','a7a08e',8,.14)
    m.beam((0.,0.,7.323),(.0,-1.452,7.864),.084,'Anodised','93928a')
    m.box((.0,-1.553,7.826),(.341,.688,.141),'Metal','696b63',bevel=.044)
    m.box((.0,-1.553,7.738),(.252,.591,.072),'ColdTube','fbd89a',omit='T')
    w.freeze(m)
def on_road(w,deck,trees,k,s,width,info,buildings,q,slopes):
    count=max(2,ceil(s.length/2.91))
    samples=[s.interpolate(i/count,normalized=True) for i in range(count+1)]
    xy=np.array([item.coords[0]for item in samples])
    v=np.gradient(xy,axis=0)
    normal=v/np.maximum(np.linalg.norm(v,axis=1)[:,None],1.e-9)
    cross=np.column_stack([-normal[:,1],normal[:,0]])
    veh=info.get('highway') in ('primary','secondary','tertiary','residential','unclassified')
    step=info.get('highway')=='steps'
    w0=width*.5
    planes=[-w0-.89,-w0+.41,.0,w0-.41,w0+.89] if veh else [-w0,0.,w0]
    dh=np.zeros(len(xy))
    for side in planes:
        vals=np.array([slopes(x,y)for x,y in xy+cross*side])
        dh=np.maximum(dh,vals)
    z=gaussian_filter1d(dh,1.01) if count>=5 else dh
    z=np.maximum(dh+.041,z)+q.uniform(.093,.206)
    def P(i,a=0.,level=0.):return (*(xy[i]+cross[i]*a),z[i]+level)
    def lane(i,x0,x1,level,mat,c):
        deck.quad(P(i,x0,level),P(i+1,x0,level),P(i+1,x1,level),P(i,x1,level),mat,c,front=(0,0,1))
    run=0.;lamp=0.;car=q.randint(1,5)
    for i in range(count):
        gap=float(np.linalg.norm(xy[i+1]-xy[i]))
        if gap<.091:continue
        if step and abs(z[i+1]-z[i])>.32:
            steps=int(abs(z[i+1]-z[i])/.17)+1
            A=P(i,-w0);B=P(i+1,-w0);C=P(i,w0);D=P(i+1,w0)
            for j in range(steps):
                a=mix(A,B,j/steps);b=mix(A,B,(j+1)/steps);c=mix(C,D,j/steps);d=mix(C,D,(j+1)/steps)
                e=(*b[:2],a[2]);f=(*d[:2],c[2])
                deck.quad(a,e,f,c,'Concrete','bfb5a7',front=(0,0,1))
                deck.quad(e,f,d,b,'Concrete','766b5d')
        else:
            lane(i,-w0,w0,0.,'Asphalt' if veh else 'Pavement','777c7f' if veh else 'a9a294')
        if veh:
            if i%3!=1 and width>6.12:lane(i,-.081,.081,.043,'Enamel','d3ad64')
            for x in (-w0+.57,w0-.57):lane(i,x-.06,x+.06,.04,'Enamel','e4dec5')
        angle=degrees(atan2(*v[i][::-1]))
        for sign in [-1,1]:
            edge=sign*w0
            lo=edge-.77 if sign<0 else edge-.121
            hi=edge+.77 if sign>0 else edge+.121
            lane(i,lo,hi,.181,'Concrete','b7aa96')
            d=lo if sign<0 else hi
            a=P(i,d,.171);b=P(i+1,d,.171)
            za=slopes(*a[:2])-.866;zb=slopes(*b[:2])-.866
            deck.quad((*a[:2],za),(*b[:2],zb),b,a,'Cliff','a2957d',front=(*cross[i]*sign,0.))
            if max(a[2]-za,b[2]-zb)>2.926:
                for dz in [.69,1.086]:deck.beam(add(a,(0.,0.,dz)),add(b,(0.,0.,dz)),.068,'Anodised','a6a29a')
                deck.beam(a,add(a,(0.,0.,1.135)),.085,'Metal','7b7463')
        if veh and i%8==6:
            side=(-1 if i%16==6 else 1)
            at=P(i,side*(w0+.327),.167)
            if not len(buildings.query(Point(at[:2]),predicate='intersects')):
                w.place('HillLamp',at,angle+(180. if side<0 else 0.))
                deck.orb(P(i,side*(w0-.914),7.84),.192,'ColdTube','fdd08e',6,4)
            lamp+=1
        if veh and width>6.287 and (i+car)%3==0 and q.random()<.39 and i>1 and i<count-1:
            side=q.choice([-1.,1.])
            p=P(i,side*(w0-1.418),.039)
            pitch=degrees(atan2((z[i+1]-z[i-1])*.5,gap))
            if abs(pitch)<13. and not len(buildings.query(Point(p[:2]),predicate='intersects')):
                w.place('ParkedFar_'+str(q.randrange(4)),p,angle+(180. if side<0 else 0.),pitch=pitch*side)
        if (veh or width>4.) and i%4==0 and q.random()<.79:
            for side in [-1.,1.]:
                x,y,_=P(i,side*(w0+1.951))
                trees(x,y,q.uniform(.771,1.318),True)
        run+=gap
def vista_grid(w,elev,rows):
    """Street surfaces and evergreen vegetation set on the graded hill.
    Upper desk views reveal retaining walls previously hidden from the river."""
    from vista import shapes
    cluster_car(w)
    q=random.Random(6731)
    existing=skyline()
    parents=rows+existing
    footprints=[r['foot'].buffer(1.47) for r in parents if -611.<r['x']<659 and r['y']>-50.]
    buildings=STRtree(footprints)
    grid=list(elevated_paths())
    strips=STRtree([s.buffer(width*.5+.43)for k,s,width,t in grid])
    def slopes(x,y):
        if -530.<x<730. and -930.<y<329.9:return pavers(x,y)
        return elev(x,y)
    sums=[0]
    def plant(x,y,size,guide=False):
        if y<37 or (x>-60 and x<231 and y<108.):return
        point=Point(x,y)
        if len(buildings.query(point,predicate='intersects')):return
        if not guide and len(strips.query(point,predicate='intersects')):return
        z=slopes(x,y)
        if z<10.17:return
        if y<148. and x<-93. and abs(ground(x,y)-z)>7.:return
        w.place(q.choice(['FarCrown_plane','FarCrown_tree','FarCrown_fiddle']),(x,y,z-size*.421),q.randrange(360),(size,size,q.uniform(.894,1.31)*size))
        sums[0]+=1
    deck=w.mesh('MappedUphill','Vista',origin=(-61.,213.,63.),gi=False,shadow=True)
    for k,s,width,t in grid:
        on_road(w,deck,plant,k,s,width,t,buildings,q,slopes)
    w.freeze(deck)
    # HU01 and GBD28 show a deep, continuous tree line above the western
    # road. Thin it around each mapped building, lane and step.
    for x0,x1,y0,y1,step,amt in [(-411.,-59.,34.,107.,3.897,.919),(-395.,-41.,108.,178.,5.317,.657),
              (-370.,282.,181.,379.,8.66,.317),(-64.,311.,115.,180.,6.192,.538),(-424.,399.,383.,493.,10.006,.311),
              (-237.,-122.,56.,86.,3.68,.748),(240.,407.,89.,361.,6.915,.660)]:
        for a in np.arange(x0,x1,step):
            for b in np.arange(y0,y1,step):
                if q.random()>amt:continue
                x=a+q.uniform(-.388,.413)*step;y=b+q.uniform(-.44,.44)*step
                plant(x,y,q.uniform(1.057,2.43) if x<0. and y<145. else q.uniform(.861,1.746))
    print('Secondary street cover',len(grid),'mapped sections',sums[0],'crowns',flush=True)
    levels=[dict(key=k,road=t.get('name',''),kind=t.get('highway'),width=round(width,2),length=round(s.length,2)) for k,s,width,t in grid]
    (root/'Logs/hill_roads.json').write_text(json.dumps(levels,ensure_ascii=False,indent=2),encoding='utf8')

