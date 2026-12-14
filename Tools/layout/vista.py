"""Viewing envelope only. This does not extend the playable district.
Envelope 1 is the extra part of the GLO30 raster. Envelope 2 uses the real
exterior rings of major OSM buildings seen behind the game boundary."""
from neighbour import *
from site_frame import G
import scipy.ndimage as nd
import rasterio
from shapely.geometry import Polygon,Point,shape
from district import HEIGHTS,topo,horizontal_poly
from site_frame import W,ll
from collections import defaultdict
import shapely
FAR=G/'HYC'
otherbank=json.loads((FAR/'backdrop_osm.geojson').read_bytes())['features']
shapes={v['properties']['way_id']:(shape(v['geometry']),v['properties']) for v in otherbank}
def topsoil(w):
    # 10 m fill outside the denser UE Landscape. Smooth only the distant
    # surface to bridge building and canopy highs in the raw Copernicus DSM.
    x=np.r_[np.arange(-5112.,-1801.,24.),np.arange(-1800.,1801.,10.),np.arange(1824.,6580.,24.)]
    y=np.r_[np.arange(-5398.,-2111.,24.),np.arange(-2110.,1091.,10.),np.arange(1114.,4621.,24.)]
    X,Y=np.meshgrid(x,y)
    from site_frame import ll
    with rasterio.open(next(G.glob('Copernicus*.tif'))) as src:
        cc,rr=(~src.transform)*ll(X,Y)
        i=int(rr.min())-6;j=int(cc.min())-6
        area=rasterio.windows.Window(j,i,int(cc.max())-j+6,int(rr.max())-i+6)
        raw=nd.map_coordinates(src.read(1,window=area),[rr-i-.5,cc-j-.5],order=1)-187.5
    from shapely.ops import unary_union
    channels=unary_union([shape(f['geometry']) for f in json.loads((FAR/'horizon_water.geojson').read_bytes())['features']])
    water=shapely.contains_xy(channels,X,Y)
    d=nd.distance_transform_edt(~water)*10.
    level=nd.gaussian_filter(nd.grey_opening(raw,size=(10,10)),1.65)
    z=np.where(water,-27.,-19.5+np.clip((d-6.)/23.,0.,1.)*np.maximum(level+19.5,1.))
    # Avoid a visible cliff at the perimeter of the Landscape.
    inner=np.fromfile(FAR/'HYC_play.r16',dtype='<u2').reshape(1009,1009).astype(float)/128.-256.
    near=np.maximum(np.maximum(X-730.,-530.-X),np.maximum(Y-330.,-930.-Y))
    edge=inner[np.clip(np.rint((Y+930.)*.8).astype(int),0,1008),np.clip(np.rint((X+530.)*.8).astype(int),0,1008)]
    z=edge+(z-edge)*np.clip(near*.017,0.,1.)
    z-=np.maximum(0.,1.-np.abs(near)*.11)*.43
    # Fill the edge of the two river polygons past the eastern junction, through the second ridge.
    ids=np.arange(X.size).reshape(X.shape)
    x0=X[:-1,:-1]+5.;y0=Y[:-1,:-1]+5.
    ok=((x0<-529.)|(x0>729.)|(y0<-929.)|(y0>329.))
    a=ids[:-1,:-1][ok];b=a+1;c=a+len(x);e=c+1
    # Emit cells in indexed form with shared slope normals.
    I=np.vstack([np.c_[a,b,e],np.c_[a,e,c]])
    used,inv=np.unique(I.reshape(-1),return_inverse=True)
    V=np.stack([X,Y,z],2)
    N=np.cross(np.gradient(V,axis=1),np.gradient(V,axis=0))
    N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1.e-6)
    rgb=np.stack([126.+9*np.sin(.051*X),131.+8*np.sin(.068*Y),99.+10*np.cos(.071*X),np.ones_like(z)*255],2).astype('u1')
    m=w.mesh('Beyond_hill','Vista',origin=(0,-511.,0.),shadow=False,gi=False,nanite=True)
    m.addraw('Cliff',V.reshape(-1,3)[used],N.reshape(-1,3)[used],V.reshape(-1,3)[used,:2]/29.61,rgb.reshape(-1,4)[used],inv.reshape(-1,3))
    w.freeze(m)
    def elev(u,v):
        if -525.<u<-135. and 24.<v<236.:return float(topo(u,v))
        return float(nd.map_coordinates(z,[[np.interp(v,y,np.arange(len(y)))],[np.interp(u,x,np.arange(len(x)))]],order=1,mode='nearest')[0])
    return elev
# Values use storey counts estimated from groups and ratios in the cited
# photographs. The OSM height or levels, when present, always take priority.
estimates={
# D10 west bank. Do not turn the entire mall outline into a skyscraper.
'1504446988':4,'1430314852':6,'1430314853':6,'1430314854':8,'1430314855':11,
'1430314856':9,'1430314857':10,'809713490':22,'809713517':14,
'486221623':36,'486221624':34,'486221625':33,'486221626':35,'486221627':36,
'705956169':38,'705956168':7,'1156518226':42,'1378918762':33,'1378918763':6,
'1453572949':31,'1453572946':12,'1453572944':31,'1453572943':35,'1453572940':33,
'1450814754':23,'1448227569':7,'1448227568':9,'1278748727':3,'585362964':3,
'572053580':3,'1379109699':2,'1323610412':4,'706084038':34,'706084039':34}
def selection(zmap):
    for key,(g,t) in shapes.items():
        if not ('building' in t or 'building:part' in t) or key in HEIGHTS or key in ('939578294','1278988189','748910920'):continue
        if g.geom_type!='Polygon' or not g.is_valid:continue
        x,y=g.centroid.coords[0]
        north=y< -427.
        if north:
            if x< -1177 or x>1005 or y< -1764 or g.area<395:continue
            if x>495. and y>-1166. and g.area<973:continue
        else:
            if (-329<x<437 and y<242.) or y< -338. or x>856. or y>756. or x< -1066:continue
            if (g.area<368 or (y<141. and x< -435 and g.area<512)) and not (key.startswith('143031485') and key in estimates):continue
        if g.area>13300 and key not in ('486221629','1278989725'):continue
        if t.get('building') in ('roof','construction','shed','bridge','train_station'):continue
        area=g.area
        if north and x<-581. and y<-1280:
            ref='Q09 Q14 J06';n=29 if area>708 else 22
        elif north and x>218:
            ref='G08 J04 J07';n=29 if y<-1193 and area>830 else 8 if area>721 else 4
        elif north:
            ref='Q32 J07 J06';n=34 if area>1065 else 21
        elif y>278.:
            ref='N16 D10 N08';n=26 if area>1400 else 21 if area>850 else 15 if area>600 else 11
        else:
            ref='D10 N10 N16';n=31 if area>1770 else 23 if area>961 else 17 if area>643 else 12
        h=t.get('height')
        floors=t.get('building:levels')
        n=estimates.get(key,n)
        commercial=t.get('building') in ('commercial','office','hotel','retail','civic') or (north and -560<x<156)
        p=4.24 if commercial else 3.18
        if h and not floors:n=round(float(h)/p)
        if floors:n=round(float(floors))
        if h:h=float(h)
        else:h=n*p
        n=max(1,n)
        at=zmap(x,y)
        if key=='486221629':at=6.3;ref='G08 J04 J07'
        if key=='809713490':
            # Along the kerb the DSM contains part of the roof. Reference the
            # entrance to the Yuzhong road and the roof to the upper footbridges.
            at=2.14;ref='D10 N08'
            if not t.get('height'):h=n*3.277
        if key=='1504446988' or key in estimates and key.startswith('143031485'):
            at=56.51 if key=='1504446988' else 69.23
            ref='D10 N08'
        if north and at< -5.31 and key!='486221629':continue
        if not north and at<1.:continue
        if 'building:part' in t and -1750<y< -1445 and 2.<x<279.:at=zmap(147,-1615)
        if not (north or g.distance(Point(110.,0.))>271.):continue
        yield dict(key=key,at=at,n=n,levels=floors,height=t.get('height'),h=h,ground=int(t.get('building:min_level') or 0),
            foot=shapely.orient_polygons(g.simplify(.7)),x=x,y=y,near=north,glass=commercial or h>114,ref=ref)
def document(rows):
    lines=['','## 只供眺望的外围轮廓','','以下建筑为洪崖洞观景所见的背景，不跨区开放。编号为 OSM way，几何只使用实际轮廓。来源为地理记录的楼层或高度时保留标签，未实地测量。缺失标签时按所列实拍中同一排建筑的尺度和同类楼层密度作分组估计，远景遮挡处有较大误差。未核验单栋外墙。大剧院 25 米主体依 OSM，高出部分的屋顶设备井按 G08 估算。','','|OSM|X / Y 米|主体高 米|层数|高度依据|实拍机位|','|---|---|---:|---:|---|---|']
    for r in rows:
        src='OSM 高度' if r['height'] else 'OSM 楼层，层高为照片估算' if r['levels'] else '照片估算（组团）'
        if r['key']=='412612156':src='设计院资料 51 米，地上 7 层'
        if r['key']=='412612144':src='OSM 最高点、设计院层数。四塔 145、153、168、195 米'
        lines.append(f"|{r['key']}|{r['x']:.1f} / {r['y']:.1f}|{r['h']:.1f}|{r['n']}|{src}|{r['ref']}|")
    lines.extend(['', '## 交互室内的位置补注', '', '- 809713486 采用照片估算的 29 层体量。28 层的 Vanso 访客中心、录音区、前台、样机和会客室为虚构布景。', '- 809713472 采用照片估算的 11 层体量。11 层公寓木地面位于局部 71.721875 米。楼体与室内共用这块楼面，楼壳不再另封一层。户型、门牌与陈设服务于游戏。室内不对应现实住户。'])
    f=root/'Logs/buildings.md'
    base=f.read_text(encoding='utf-8-sig').split('## 只供眺望')[0].rstrip()
    f.write_text(base+'\n'+'\n'.join(lines)+'\n',encoding='utf-8-sig')


def skin(m,F,a,b,z0,z1,y,color,u,v,dx,dz,mat='VistaGlass'):
    m.quad(F.pt(a,y,z0),F.pt(b,y,z0),F.pt(b,y,z1),F.pt(a,y,z1),mat,color,
        uv=[(u,v+dz),(u+dx,v+dz),(u+dx,v),(u,v)],front=F.front())
def side_glass(m,g,base,n,h,R,glass,tone0,north,major,key):
    span=h/max(1,n)
    # UVs express integer bays and levels. Each face has deterministic
    # offsets in this grid, preserving window lighting between frames.
    for a,b in pairs(list(g.exterior.coords)):
        l=hypot(b[0]-a[0],b[1]-a[1])
        if l<.096:continue
        F=Frame((*a,base),degrees(atan2(b[1]-a[1],b[0]-a[0])))
        density=2.613 if glass else 3.65
        count=max(1,round(l/density))
        u=R.randrange(0,64);v=R.randrange(0,64)
        style=(R.randrange(137,239) if glass else R.randrange(12,105))
        if l<.944:style=2
        # Major river-facing glass bays of the twin towers and their neighbours, Q32 and J06.
        screen=key in ('486221623','486221624','486221625','486221626') and F.front()[1]>.282 and l>=25.
        if screen:
            style=194 if key in ('486221623','486221624') else 58
        skin(m,F,0.,l,0.,h,0.,tone(tone0,R.uniform(.91,1.119),style),u,v,count,n,'QuayCurtain' if screen else 'VistaGlass')
        if screen:
            primary=F.front()[0]>.26
            caption={'486221623':'两江相会','486221624':'灯火山城'}.get(key)
            if primary and caption:
                height=min(l*.476,h*.164)
                text(m,F.pt(l*.493,-.894,h*.556),caption,height,'fff6d3',1,F.angle,True,spacing=1.063,mat='LetterRed')
            for x in (.031,l-.032):
                F.box(m,(x,-.144,h*.524),(.719,.543,h*.948),'VistaLine',tone('98dfff',1.,189),omit='BDT')
            for i0 in (0,1,2):
                F.quad(m,.04,l-.04,h-.36-i0*.837,h-.049-i0*.837,-.406,'VistaLine',tone('cdf2f8',1.,179))
        cx,cy=F.front()[:2]
        seen=((100.-a[0])*cx-a[1]*cy)>-45.
        if not seen or l<3.7:continue
        # Small-scale architectural relief in the second row. Use whole
        # sections rather than tiny coplanar light cards so motion-parallax
        # and oblique sun remain readable above the Cangbai roof line.
        nearcity=not north and hypot(a[0]-32.,a[1]-110.)<506.
        if nearcity and n>=6 and l>5.7 and key!='809713490':
            detail=random.Random(int(key)*3157+round(l*1000))
            rhythm=int(key)%5
            shift=span*(.11 if glass else .167)
            face='Metal' if glass else 'Facing'
            if glass:
                gap=max(2,3+rhythm%2)
                for j in range(1,count,gap):
                    x=l*j/count
                    F.box(m,(x,-.201,h*.498),(.319,.515,h*.997),face,tone(tone0,1.79),omit='BTD')
                for floorId in range(1,n):
                    z=span*floorId
                    F.box(m,(l*.5,-.113,z),(l+.066,.316,.274),'Enamel',tone(tone0,1.13),omit='BLR')
                    if n>17 and floorId in (n-2,n//2) and l>10.:
                        F.box(m,(l*.5,-.248,z-.038),(l+.096,.569,.737),'Metal','383d41',omit='BLR')
                        for dz in [-.273,-.044,.221]:
                            F.quad(m,0.,l,z+dz,z+dz+.086,-.548,'Enamel','858582')
            else:
                if rhythm in (0,1,4):
                    for j in range(1,count,2+rhythm%2):
                        x=l*j/count
                        F.box(m,(x,-.221,h*.492),(.47,.636,h*.983),face,tone(tone0,.812),omit='BTD')
                        if rhythm==4:
                            F.box(m,(x,-.59,h*.492),(.157,.156,h*.983),'Enamel','a19589',omit='BTD')
                if rhythm in (0,1,3):
                    dx=l/count
                    for floorId in range(1,n):
                        y=span*floorId
                        x=dx*(.5 if rhythm==0 else count-.5 if rhythm==1 else max(.5,count//2-.5))
                        F.box(m,(x,-.596,y+.18),(dx*.933,1.249,.284),face,tone(tone0,1.061),omit='B')
                        F.box(m,(x,-1.146,y+.644),(dx*.911,.153,.786),'Enamel',tone(tone0,.764),omit='BD')
                        F.box(m,(x,-1.158,y+1.28),(dx*.928,.107,.084),'Metal','87817c',omit='BD')
                        if dx>2.51 and detail.random()<.453:
                            F.box(m,(x+dx*.371,-.593,y+1.76),(.86,.577,.682),'Enamel','c7bfb3',omit='B')
                if l>13.1 and rhythm%2==1:
                    for j in range(2,n,4):
                        F.box(m,(.5*l,-.187,j*span),(l+.185,.518,.341),'Facing',tone(tone0,1.104),omit='LRB')
            if n>18 and l>11.:
                length=min(4.627,l*.275)
                x=l*(.63 if int(key)%2 else .27)
                F.box(m,(x,.251,h+1.138),(length,1.431,2.811),'Facing',tone(tone0,1.16),omit='D')
                for j in range(5):
                    z=h+.477+j*.309
                    F.quad(m,x-length*.42,x+length*.42,z,z+.153,-.478,'Metal','57514e')
        if key=='809713490' and l>7.81 and (F.front()[1]<-.08 or F.front()[0]>.264):
            # Narrow continuous bands above the river, as seen through the
            # gap north of the bluff, and vertical fins between inset loggias.
            for i in range(2,n+1):
                yy=i*span
                F.box(m,(l*.5,-.516,yy-.264),(l+.092,1.114,.694),'Facing','8c8f86',omit='LRD')
                F.quad(m,-.041,l+.041,yy-.218,yy+.104,-1.101,'VistaLine',tone('fff2c3',1.,136+((i*19)%45)))
            for j in np.linspace(.411,l-.411,max(2,round(l/7.67))):
                F.box(m,(j,-.721,h*.522),(.779,1.49,h*.971),'Facing','bbb59f',omit='BD')
            for z in [h+.117,h+.643]:
                F.box(m,(l*.5,-.445,z),(l+.21,1.24,.381),'VistaLine',tone('e7e5c8',1.,185),omit='LRBD')
        if key in ('1430314855','1430314857','1430314854','1430314856','1504446988'):
            for z in (h-.692,h-.064):
                F.quad(m,-.057,l+.057,z-.274,z+.072,-.776,'VistaLine',tone('e8b665' if key!='1504446988' else 'e2d190',1.,124))
            if key in ('1430314855','1430314857') and l>7:
                for x in np.arange(.93,l-.5,2.124):
                    F.box(m,(x,-.242,h-1.54),(.266,.664,3.261),'VistaLine',tone('ffbf47',1.,128),omit='BD')
        if l>8.2:
            # Horizontal transfer beams and mechanical bands at the roof.
            for z in ([h*.5,h-.03] if n>31 else [h-.013]):
                F.box(m,(l*.5,-.238,z),(l+.221,.784,.782),'Enamel',tone(tone0,1.027),omit='LRD')
        # Sculpt the occupied face even when only fractions of a bay
        # are resolved. Fins and lips keep the skyline from becoming planar.
        if not north and l>=11. and n>=7:
            rail=int(key)%7
            if (glass or rail in (1,4,6)) and l>13.7:
                gap=max(1,int(count/(1+rail%3)))
                for i in range(1,gap):
                    F.box(m,(l*i/gap,-.237,h*.496),(.261 if glass else .477,.564,h*.983),'Metal' if glass else 'Facing',tone(tone0,1.241),omit='BDT')
            if not glass and rail in (0,2,3,4) and key!='1504446988':
                for z in np.arange(2,n)*span:
                    a=(.049 if rail!=4 else .626)*l
                    b=(.735 if rail==3 else .946)*l
                    F.box(m,((a+b)*.5,-.354,z-.175),(b-a,.917,.281),'Facing',tone(tone0,.867),omit='B')
                    F.box(m,((a+b)*.5,-.802,z+.579),(b-a,.128,.116),'Metal','9f9891',omit='B')
        if major and l>8.9:
            c=R.choice(['f3cd7f','c0cede','f1d59a','a8c4e2','e2c462'])
            all_led=key in {'486221622','1133763612','486221628','1133763614','706084042'}
            if all_led or R.random()<.72:
                # Fine contours around a few prominent towers, never a uniform neon grid.
                s=R.randrange(124,241)
                bands=[h-.054] if n<23 else [h-span*.774,h-.107]
                for z in bands:F.quad(m,-.048,l+.048,z-.51,z+.178,-.672,'VistaLine',tone(c,1.,s))
                if all_led or R.random()<.41:
                    for x in ([.39,l-.35] if l>16. else [.29]):
                        F.box(m,(x,-.346,h*.631),(.485,.553,h*.708),'VistaLine',tone(c,1.,R.randrange(73,141)),omit='BDT')
                if key in {'486221622','486221623','486221624','486221625','486221626'}:
                    for j in range(0,n,1 if l>17.1 else 2):
                        F.quad(m,.051,l-.051,span*(j+.027),span*(j+.093),-.171,'VistaLine',tone(R.choice(['78b7ff','f4deb3','e0c991','e8d2b4']),.83,R.randrange(41,142)))
            if l>26 and glass and n>=25 and n<61:
                for x in np.arange(4.,l-.51,4.31):
                    F.box(m,(x,-.292,h*.483),(.27,.74,h*.968),'Metal','7f7d77',omit='BDT')
        elif n>16 and l>7 and R.random()<.394:
            F.quad(m,.02,l-.02,h-.557,h-.216,-.72,'VistaLine',tone(R.choice(['f4ca7f','dda271','c8dbdf','f9dd96','e1aeeb']),1.,R.randrange(44,143)))
        
def hulks(w,elev,rows):
    from uphill import special,extra
    groups=defaultdict(list)
    for r in rows:
        if r['key']=='486221629':continue
        groups[(floor(r['x']/311.),floor(r['y']/382.))].append(r)
    for c,section in enumerate(groups.values()):
        X,Y=np.mean([[t['x'],t['y']] for t in section],axis=0)
        m=w.mesh('Outlook_%02d'%c,'Vista',origin=(X,Y,93.),gi=False,shadow=True)
        for r in section:
            G=r['foot'];n=r['n'];h=r['h'];z=r['at']
            R=random.Random(int(r['key']))
            minlvl=min(r['ground'],n-1)
            start=h*minlvl/n
            if not minlvl:
                lowest=min(min(elev(a,b) for a,b in G.exterior.coords),z)-9.
                if r['key'] in extra and -421.<r['x']<-175. and r['y']<151.:
                    lowest=max(lowest,min(z-.178,24.24 if r['y']>47. or r['x']>-260 else 12.27))
                for a,b in pairs(list(G.exterior.coords)):
                    m.quad((*a,lowest),(*b,lowest),(*b,z+.1),(*a,z+.1),'Moss','82786d')
                if not r['near'] and hypot(r['x']-32.,r['y']-85.)<623.:
                    from gradefront import ribbon
                    ribbon(w,m,G,z,r['key'],elev)
            if special(w,m,r):continue
            color=R.choice(['434f5a','363a42','415462','394449','414956','46484a'] if r['glass'] else ['b9aa94','8a857d','ac9581','b6ab9e','a5a19b','988d78','a59988'])
            major=r['near'] and h>=116 and abs(r['x'])<581 or h>168.
            side_glass(m,G,z+start,n-minlvl,h-start,R,r['glass'],color,r['near'],major,r['key'])
            horizontal_poly(m,G,z+h,'Concrete','a69e92')
            if n<7:continue
            p=G.representative_point();limit=p.distance(G.exterior)
            if limit<.481:continue
            angle=R.uniform(-18,17)
            cap=min(15.9,limit*1.22);capz=R.uniform(2.341,5.97) if major else R.uniform(1.3,3.421)
            m.box((p.x,p.y,z+h+capz*.5),(cap*1.083,cap*.841,capz),'Facing',tone(color,1.23),angle,omit='D')
            if limit>3.11 and (not r['near'] and n>=9 or major):
                dr=random.Random(179*int(r['key']))
                F=Frame((p.x,p.y,z+h+capz),angle)
                F.box(m,(0.,0.,.08),(cap*1.165,cap*.928,.283),'Concrete',tone(color,1.411),omit='D')
                for k in range(1+min(3,int(cap/4.3))):
                    w0=cap/(1+min(3,int(cap/4.3)))
                    x=(k+.5)*w0-.5*cap
                    w1=min(2.531,w0*.861)
                    F.box(m,(x,0.,.751),(w1,w1*1.167,1.4),'Enamel','95928a',omit='D')
                    F.tube(m,(x,0.,1.413),(x,0.,1.707),w1*.38,'Metal','4f5051',8)
                if dr.random()>.44:
                    x=cap*.356
                    y=cap*.34
                    hh=dr.uniform(4.25,8.43)
                    F.tube(m,(x,y,0.),(x,y,hh),.136,'Metal','7f8585',6,.029)
                    if n>20:m.orb(F.pt(x,y,hh),.138,'VistaLine','ea3827',6,4)
            if major:
                m.tube((p.x,p.y,z+h),(p.x,p.y,z+h+capz+R.uniform(3.6,10.)),.33,'Metal','878387',6,.081)
                m.box((p.x,p.y,z+h+capz),(cap*1.11,cap*.88,.651),'VistaLine',tone('e5c98e',1.,88),angle)
                if R.random()<.71:m.orb((p.x,p.y,z+h+capz+.811),.612,'VistaLine','ed3931',6,4)
        w.freeze(m)
def theatre(w,elev):
    # G08, J04, J07. Splayed glass end walls meet five parallel, folded
    # lantern volumes. The theatre stays a backdrop to this milestone.
    g,t=shapes['486221629']
    g=shapely.orient_polygons(g);m=w.mesh('Distant_theatre','Vista',origin=(581.,-695.,22.),gi=False)
    # Align the plinth with the two surrounding river terraces. GLO-30
    # in the footprint blends the podium into the hill at the water's edge.
    anchor=w.groups[m.name]['instances'][0]
    anchor[2]+=11.74
    anchor[8]=1.176
    F=Frame((579.11,-695.74,6.3),20.06)
    outer=g.buffer(6.98,join_style=2)
    horizontal_poly(m,outer,6.301,'Concrete','cebc90')
    for a,b in pairs(list(outer.exterior.coords)):
        m.quad((*a,-21.),(*b,-21.),(*b,6.32),(*a,6.32),'Cliff','8b887b')
        m.beam((*a,6.521),(*b,6.521),.398,'VistaLine','e9d18b',.465)
    for a,b in pairs(list(g.exterior.coords)):
        m.quad((*a,6.311),(*b,6.311),(*b,13.71),(*a,13.71),'Glass','415463')
        m.beam((*a,13.754),(*b,13.754),.515,'VistaLine','ccc1a1',.394)
    for k,(a,b,w0,w1,top,ed,cap) in enumerate([
        (-108.,87.,-36.,-26.,23.4,15.7,-16.),(-101.,108.,-26.,-11.,24.52,11.9,18.),
        (-110.,114.,-11.,7.,31.5,14.6,-21.),(-79.,93.,7.,21.8,25.75,15.62,4.19),
        (-48.,68.,21.8,36.,22.78,11.,13.84)]):
        tint=['bcd8e5','8cb7cb','a9d8f1','acc3d5','8cb2ce'][k]
        V=[(a+7,6.87),(a,ed),(cap,top),(b,ed+2.31),(b-6.8,6.87)]
        for idx,sgn in [(w0,-1.),(w1,1.)]:
            pts=[F.pt(x,idx+sgn*(z-7.)*.132,z) for x,z in V]
            normal=mul(F.y,sgn)
            for j in [1,2,3]:
                m.tri(pts[0],pts[j],pts[j+1],'TheatreWall',tone(tint,1.,181),front=normal)
            for p,q in pairs(pts):
                m.beam(p,q,.723,'Metal','383d43',.849)
            # The frosted double facade breaks into narrow bays below the folds.
            for z in np.arange(8.34,top-.27,1.99):
                xa=lerp(a,cap,clamp((z-ed)/(top-ed),0,1))
                xb=lerp(b,cap,clamp((z-ed-2.31)/(top-ed-2.31),0,1))
                if xb-xa<.1:continue
                v=idx+sgn*((z-7.)*.132+.081)
                m.beam(F.pt(xa,v,z),F.pt(xb,v,z),.077,'Metal','363945',.071)
            if sgn>0 and k>=2:
                for x0 in [-37.,35.]:
                    for ii in range(4):
                        xx=x0+ii*1.762
                        za=9.327;zb=min(top-.58,za+5.6 if k==4 else 15.783)
                        m.beam(F.pt(xx,idx+(za-7.)*.132+.13,za),F.pt(xx,idx+(zb-7.)*.132+.13,zb),.684,'Metal','272d38',.635)
            for x in np.arange(a+8.,b-7.,1.691):
                h=float(np.interp(x,[a,cap,b],[ed,top,ed+2.31]))
                m.beam(F.pt(x,idx+sgn*.137,6.908),F.pt(x,idx+sgn*((h-7.)*.132+.144),h),.077,'Metal','495863',.089)
        for j,((x,z),(y,h)) in enumerate(pairs(V)):
            P=[F.pt(u,v+a0*(z0-7.)*.132,z0) for u,z0,v,a0 in [(x,z,w0,-1),(x,z,w1,1),(y,h,w1,1),(y,h,w0,-1)]]
            m.quad(*P,'TheatreWall',tone(tint,.71 if j in (1,2) else .98,214))
            m.beam(P[0],P[1],.62,'Metal','3d4448',.583)
    for a,b,h in [(-42.,-13.,37.88),(20.6,47.53,41.68)]:
        for i in range(6):
            x=lerp(a,b,(i+.5)/6.)
            F.box(m,(x,.3,h*.5+3.14),((b-a)/6-.088,26.76,h-6.28),'TheatreWall',tone('c9ced0',.93,137),omit='D')
            F.box(m,(x,13.783,h*.5+9.71),(.327,.63,h-20.35),'Metal','484248')
    w.freeze(m)


def greenbelt(w,elev,line):
    # J07, around the road embankment. From 540-1160 metres the
    # leaf cards of the original scans are sub-pixel. Fit clusters of
    # opaque shells to the actual distributions in the three source assets.
    from scipy.spatial import ConvexHull
    from scipy.cluster.vq import kmeans2
    from canopy import prepare
    R=random.Random(15583)
    r=np.random.default_rng(50891)
    for i,key in enumerate(['plane','fiddle','tree']):
        a=np.load(prepare(key))
        v=a['v1'][:,:3].astype(float)
        m=w.mesh('FarCrown_'+key,'Vista',gi=False,shadow=False,cull=1800.,auto=False)
        p=v[r.integers(0,len(v),3401)]
        seeds,groups=kmeans2(p,26,minit='++',iter=11,seed=201+i)
        for j,o in enumerate(seeds):
            pts=p[groups==j]
            if len(pts)<4:continue
            hull=ConvexHull(pts)
            tint=tone(['34472d','263d2f','344f37'][i],R.uniform(.82,1.21))
            for tri in hull.simplices:
                abc=pts[tri];rad=abc-o
                if np.linalg.norm(np.cross(abc[0]-abc[1],abc[2]-abc[0]))<1.e-6:continue
                N=[norm(add(z,(0,0,.118))) for z in rad]
                m.tri(*abc,'Matte',tone(tint,.844+R.uniform(-.078,.071)),front=rad.mean(0),normals=N)
        first=np.array([0.,0.,-.31])
        for z in np.arange(.041,2.473,.37):
            layer=a['v0' if i!=2 else 'v2'][:,:3]
            good=layer[np.abs(layer[:,2]-z)<.24]
            end=(float(np.median(good[:,0])),float(np.median(good[:,1])),z) if len(good) else (0.,0.,z)
            m.tube(first,end,.119-.022*z,'Matte','554836',6,.114-.022*z)
            first=end
        w.freeze(m)
    tree_names=['FarCrown_'+key for key in ['plane','fiddle','tree']]
    avoid=[g.buffer(5.3) for g,t in shapes.values() if g.geom_type=='Polygon' and g.bounds[1]<-430 and g.area>687.]
    exclude=shapely.prepare if not avoid else shapely.STRtree(avoid)
    for x0,y0,z in line:
        if x0>801.:continue
        for j in range(7):
            x=x0+R.uniform(-5.77,6.38)
            y=y0-R.uniform(24.,174.)
            a=elev(x,y)
            if not -8.<a<38.:continue
            if avoid and len(exclude.query(Point(x,y),predicate='intersects')):continue
            if 416.<x<720. and -640.<y<-480. and a>6.61:continue
            if min(shapes[k][0].distance(Point(x,y)) for k in ('176512377','819801616'))<5.76:continue
            h=R.uniform(.92,1.68)*(1. if a>-3.18 else .61)
            w.place(R.choice(tree_names),(x,y,a-.44),R.uniform(-180.,180.),(h,h,h*R.uniform(.92,1.42)))

def northshore(w,elev):
    m=w.mesh('Jiangbei_promenade','Vista',origin=(80,-722.,.74),gi=False)
    # Match the promenade to the north lip of the Jialing relation. Do
    # not create a second road network or any collision over the river.
    river=Polygon(W['31258061'][0])
    from shapely.geometry import LineString
    line=[]
    for x in np.arange(-1015.,871.,8.25):
        hit=shapely.get_coordinates(river.boundary.intersection(LineString([(x,-1840.),(x,-274.)])))
        if len(hit)==0:continue
        y=min(hit[:,1])
        z=elev(x,y-24.)
        line.append((x,y-24.,max(z-1.1,-19.81)))
    greenbelt(w,elev,line)
    R=random.Random(31258061)
    for i,(a,b) in enumerate(pairs(line)):
        if i%2==0 and -599<a[0]<499:
            # Separated points of light amid the rocks, never a continuous lit waterline.
            if R.random()<.44:
                m.tube(a,add(a,(0,0,3.67)),.083,'Metal','736b60',5)
                m.orb(add(a,(0,0,3.73)),(.404,.419,.341),'Strip','e6c783',8,5)
        if mathdist(a,b)>29.1:continue
        if R.random()<.797:
            for k in range(3):
                p=add(a,(R.uniform(-5.,5.),R.uniform(-3.,4.),-.89))
                m.orb(p,(R.uniform(2.4,5.18),3.27,R.uniform(1.453,3.11)),'Cliff',R.choice(['beb599','b29773','a39d91']),7,4)
    for way_id in ['176512377','819801616']:
        g,t=shapes[way_id]
        # Observe from the south, so the front is +Y.
        path=shapely.segmentize(g,12.).coords
        pts=[]
        for x,y in path:
            z=max(-1.7,min(35.63,elev(x,y)+1.277))
            pts.append((x,y,z))
        k=2
        for i,p in enumerate(pts):
            diff=np.mean([q[2] for q in pts[max(i-k,0):i+k+1]])
            pts[i]=(*p[:2],diff)
        for j,(a,b) in enumerate(pairs(pts)):
            if mathdist(a,b)<.1:continue
            m.beam(a,b,9.754,'Concrete','b3a998',1.663)
            unit0=unit(a,b);side=mul(norm(cross(unit0,UP)),4.807)
            if side[1]<0:side=mul(side,-1.)
            q=add(add(a,side),(0,0,.863))
            p=add(add(b,side),(0,0,.863))
            m.beam(q,p,.392,'VistaLine',tone('ebddbd' if j%4 else 'd9dbe4',1.,168),.287)
            if j%2==0:
                m.tube(q,add(q,(0,0,8.881)),.127,'Metal','8f8a7d',6,.079)
                m.orb(add(q,(0,0,8.931)),(.792,.552,.36),'Lamps','eadfce',8,4)
                m.box(add(a,(0,0,-5.73)),(1.888,5.737,10.481),'Concrete','989187')
    w.freeze(m)
def vista(w):
    w.mat(spec('QuayCurtain',rough=.29,metal=.387,glow=5.7,kind='lightwall'))
    w.mat(spec('VistaGlass',rough=.309,metal=.332,glow=.703,kind='district'))
    w.mat(spec('VistaLine',rough=.289,metal=.117,glow=1.643,kind='surface'))
    w.mat(spec('TheatreWall',rough=.358,metal=.143,glow=2.315,two=True))
    elev=topsoil(w);rows=list(selection(elev))
    from uphill import amend
    from curtainwall import bay_materials
    bay_materials(w)
    amend(rows,shapes,elev)
    hulks(w,elev,rows)
    theatre(w,elev);northshore(w,elev)
    from farfield import close_sightlines
    distant=close_sightlines(w,elev,rows)
    from bankscreen import distant_ground
    distant_ground(w,elev,rows)
    from highstreet import vista_grid
    vista_grid(w,elev,rows)
    from canopy import reinforce_hills
    reinforce_hills(w)
    document(rows+distant)
    w.cams.extend([dict(id='RiverEye',loc=[71.182,-26.451,2.012],aim=[88.,-682.,56.613],hfov=88.12),
        dict(id='Q16',loc=[129.168,-36.312,-8.87],aim=[511.311,-507.71,43.181],hfov=76.31),
        dict(id='Q32',loc=[2.71,-36.819,2.075],aim=[-35.,-882.,76.143],hfov=73.32),
        dict(id='G08',loc=[148.57,-158.232,24.1],aim=[578.,-695.,24.836],hfov=23.44)])
    print('Distant silhouettes',len(rows),'including',sum(a['near'] for a in rows),'across river',flush=True)
if __name__=='__main__':
    w=World('Sight')
    detail_materials(w)
    vista(w)
    w.save()

