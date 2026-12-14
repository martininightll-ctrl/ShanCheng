"""Visual horizon seen from the Hongyadong bank, no new playable streets.
OSM buildings, relations and measured height tags take precedence; masks for
the local DEM never extend the choked inlets with imaginary water or land."""
from vista import *
from shapely.geometry import LineString
from scipy.interpolate import CubicSpline
IDS=['748910920','661717190','661717191','748910916','748910917','748910918','748910919','748910921']
def backdrop(w,elev,keep):
    # Restrict distant architecture to layers visible from the player area.
    source=json.loads((FAR/'horizon_buildings.geojson').read_bytes())['features']
    rows=[]
    for obj in source:
        t=obj['properties'];k=t['osm'];index=k[1:]
        if index in keep or index in IDS or index in ('661717188','1307164454','230583762','754858725','754858726'):continue
        g=shape(obj['geometry'])
        if g.geom_type!='Polygon' or not g.is_valid or g.area>15500:continue
        x,y=g.centroid.coords[0]
        r=hypot(x-114.,y)
        if r<672 or y>1112. or r>3927. or (abs(x)<902. and -389.<y<618.):continue
        if t.get('building') in ('roof','construction','shed','bridge','train_station','stadium','garage','parking','school','industrial'):continue
        h=t.get('height');n=t.get('building:levels')
        if g.area<342 and not h:continue
        if not (n or h):
            if r>2350 or g.area<610.:continue
            # group estimates by the downriver sight lines, secondary skylines only
            p=25 if g.area>1045 else 18 if g.area>798 else 12
        else:p=round(float(n or 1)) if (n or '1').replace('.','',1).isnumeric() else 0
        try:
            H=float(h.strip(' m')) if h else 3.27*p
            if h and not n:p=round(H/3.36)
        except (ValueError,TypeError):continue
        if H<23. or H>492. or p<1:continue
        if H/r<.031 or g.area<r*.209:continue
        b=elev(x,y);c=g.distance(Point(110,0))
        if b< -9. or b+H<.021*c or c<635.:continue
        foot=g.simplify(min(3.52,r*.0013))
        if foot.geom_type!='Polygon' or not foot.is_valid:continue
        ref='JX07 Q16 J04' if x>0. and y< -450 else 'B10 D17 J02' if x>0 else 'Q14 Q24 Q05 J06'
        rows.append(dict(key=index if k.startswith('w') else k,at=b,n=p,levels=n,height=h,h=H,ground=0,foot=shapely.orient_polygons(foot),x=x,y=y,near=y<0,glass=H>115,ref=ref))
    # Keep a sparse far skyline. Secondaries behind higher silhouettes are unnecessary.
    bins=np.full(1080,-.22)
    selected=[]
    for row in sorted(rows,key=lambda a:hypot(a['x']-110,a['y'])):
        d=hypot(row['x']-110,row['y'])
        top=(row['at']+row['h']-2.8)/d
        mid=round(degrees(atan2(row['y'],row['x']-110))*3.)
        r=max(1,round(84.*sqrt(row['foot'].area)/d))
        u=np.arange(mid-r,mid+r+1)%1080
        if (bins[u]>top+.015).all() and d>1420:continue
        bins[u]=np.maximum(bins[u],top)
        selected.append(row)
    chunks=defaultdict(list)
    for r in selected:chunks[(floor(r['x']/856.),floor(r['y']/816.))].append(r)
    for i,group in enumerate(chunks.values()):
        x,y=np.mean([[q['x'],q['y']] for q in group],axis=0)
        m=w.mesh('Shoreline_Screen_%02d'%i,'Vista',origin=(x,y,62.),gi=False,shadow=False)
        for a in group:
            R=random.Random(str(a['key']))
            color=R.choice(['a7a9ad','9b9385','686f7b','746d68','525861','8c8d88'] if a['h']<=100. else ['4d5f6e','6a6d7a','465563','393f46'])
            p=a['foot']
            low=min([elev(xx,yy) for xx,yy in p.exterior.coords]+[a['at']])-5.97
            z=a['at']+a['h']
            for v,u in pairs(list(p.exterior.coords)):
                l=hypot(v[0]-u[0],v[1]-u[1])
                if l<.06:continue
                F=Frame((*v,low),degrees(atan2(u[1]-v[1],u[0]-v[0])))
                skin(m,F,0.,l,0.,z-low,0.,tone(color,R.uniform(.851,1.141),R.choice([61,126,185])),R.randrange(4,52),R.randrange(0,49),max(1,round(l/3.04)),a['n'])
                if a['h']>113:m.beam((*v,z),(*u,z),.541,'VistaLine',tone(R.choice(['daf2ff','ffe4a9','d7e9ed']),1.,95),1.121)
            horizontal_poly(m,p,z,'Concrete','767d81')
        w.freeze(m)
    return selected

def downriver_profile(w,elev):
    # Thin, strictly non-playable skyline layer behind the Qiansimen approach.
    # The deck and the eight heights are tagged OSM geometry. B10 is the
    # reference for the vertical crown seams and red side lighting.
    m=w.mesh('View_East_Terminus','Vista',origin=(947.,5.,132.),shadow=False,gi=False)
    ref='B10 B14 D17'
    rows=[]
    def record(k,at,z,n):
        g,t=shapes[k];x,y=g.centroid.coords[0]
        rows.append(dict(key=k,at=at,n=n,height=t.get('height'),levels=t.get('building:levels'),h=z,x=x,y=y,ref=ref))
    # Street datum, inferred from the visible pier building, separate from DSM roof returns.
    base=1.989
    for key,z,n in [('1307164454',29.2,6),('230583762',7.13,1)]:
        g,t=shapes[key];g=shapely.orient_polygons(g.simplify(.74))
        at=base if n>1 else -5.11
        record(key,at,z,n)
        horizontal_poly(m,g,z+at,'Concrete','aaaba3')
        for a,b in pairs(list(g.exterior.coords)):
            L=hypot(a[0]-b[0],a[1]-b[1])
            if L<.04:continue
            F=Frame((*a,at),degrees(atan2(b[1]-a[1],b[0]-a[0])))
            F.box(m,(L*.5,.958,-10.565),(L+1.85,2.07,21.32),'Concrete','817765')
            skin(m,F,0.,L,0.,z,0.,tone('d5cfb5',1.,46),0.,0.,round(L/3.8),n)
            for r in [1.,.32,.85]:
                F.beam(m,(0.,-.097,r*z),(L,-.097,r*z),.72,'VistaLine',tone('ffdb91',1.,139),1.016 if n>1 else .327)
    for i,k in enumerate(IDS):
        g,t=shapes[k]
        z=float(t.get('height'))
        n=int(t.get('building:levels') or 46)
        record(k,base,z,n)
        # Curve toward the river at the crown while preserving each footprint.
        tall=z>300.; G=shapely.orient_polygons(g.simplify(.6))
        for j,(a,b) in enumerate(pairs(list(G.exterior.coords))):
            l=hypot(a[0]-b[0],a[1]-b[1])
            if l<.127:continue
            f=Frame((*a,base),degrees(atan2(b[1]-a[1],b[0]-a[0])))
            def p(t,u,off=0):
                d=-3.34*sin(pi*t)
                return add(f.pt(l*u,-off,t*z),(d*.619,d*.782,0))
            red=f.front()[1]<-.25 and f.front()[0]>.071
            for l0,l1 in pairs([0.,.141,.289,.394,.508,.656,.781,.889,1.]):
                pts=p(l0,0),p(l0,1),p(l1,1),p(l1,0)
                m.quad(*pts,'VistaGlass',tone('405568',1.,181),front=f.front(),uv=[(0.,l0*n),(l/2.9,l0*n),(l/2.9,l1*n),(0.,l1*n)])
                for dx in ([0.,.085,.229,.521,.78,.914] if not red else [0.,.061,.944]):
                    m.beam(p(l0,dx,.151),p(l1,dx,.149),.771,'VistaLine',tone('fff0d0',1.,143 if dx>.08 else 97),.471)
                if red and l0>.13:
                    for a0 in [.09,.892]:m.beam(p(l0,a0,.514),p(l1,a0,.514),.617,'VistaLine',tone('e83d25',1.,212),.907)
                    for a0 in range(8):
                        t0=lerp(l0,l1,(a0+.71)/10.)
                        m.beam(p(t0,.121,.424),p(t0,.865,.424),.686,'VistaLine',tone('f62819',1.,175),1.661)
            m.beam(p(1.,0),p(1.,1),1.16,'VistaLine',tone('fff2bf',1.,154),1.87)
        horizontal_poly(m,G,base+z,'Concrete','84949b')
    key='661717188'
    g,t=shapes[key];z0=float(t['min_height']);h=float(t['height'])-z0
    record(key,base,float(t['height']),1)
    # Match two arclength samples across the OSM envelope rather than using a straight beam.
    a=list(g.simplify(.59).exterior.coords)
    def near(x,y):return int(np.argmin(np.linalg.norm(np.asarray(a)-[x,y],axis=1)))
    i,j=near(847.8,-77.5),near(1049.7,99.3)
    A=LineString(a[i:j+1]);B=LineString((a[j+1:]+a[1:i])[::-1])
    def ring(t):
        u=np.asarray(A.interpolate(t,normalized=True).coords[0]);v=np.asarray(B.interpolate(t,normalized=True).coords[0])
        mid=(u+v)*.5
        return [(float(x),float(y),base+z0+h*.5*(1.+sin(i*.125*pi))) for i in range(17) for x,y in [mid+(v-u)*.504*cos(i*.125*pi)]]
    loops=[ring(i/53) for i in range(54)]
    for i,(a,b) in enumerate(pairs(loops)):
        for j in range(16):
            p,q,u,v=a[j],a[j+1],b[j+1],b[j]
            mid=mix(a[0],a[8],.5)
            m.quad(p,q,u,v,'VistaGlass',tone('7f9aaf',1.,190),front=sub(mix(p,q,.5),mid),uv=[(i,j),(i,j+1),(i+1,j+1),(i+1,j)])
            if i%3==0:m.beam(p,q,.429,'VistaLine',tone('fdedd5',1.,148),.424)
            if j in (0,6,9,12):m.beam(p,v,.494,'VistaLine',tone('fff3c1',1.,184),.681)
    for a in [loops[0],loops[-1]]:
        mid=mix(a[0],a[8],.5)
        for p,q in pairs(a):
            m.tri(mid,p,q,'Panel','7a8694')
            m.beam(p,q,.833,'VistaLine',tone('ffedbb',1.,196),.907)
    w.freeze(m)
    return rows
def close_sightlines(w,elev,rows):
    keep={str(k) for k in HEIGHTS}|{r['key'] for r in rows}
    far=backdrop(w,elev,keep)
    return far+downriver_profile(w,elev)

