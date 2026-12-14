from scgeom import *
from geodata import H,W,road_xy,cang_z,riverside,road_z,river,Polygon,shape,Point,LineString,box,shapely
import mapbox_earcut as earcut
# Extents recovered against N16's front, N08 and D18's diagonal views. X runs west to east.
# code, x0 x1, front Y, depth, base, eaves, occupied levels, roof class, gable rise, primary evidence
BLOCKS=[
('F01',.2,6.1,3.85,11.4,.34,13.45,3,'hip',1.9,'D05 N04 N10'),
('F02',6.1,21.3,1.15,13.1,.34,17.78,4,'long',2.45,'D05 N04 N16'),
('F03',21.3,32.8,1.38,14.8,.34,18.75,4,'long',2.3,'N04 D16 N16'),
('F04',32.8,43.1,0.54,15.0,.34,24.18,5,'gable',2.65,'D16 N16 N10'),
('F05',43.1,52.4,3.35,11.3,.34,21.10,5,'long',1.82,'D16 N04 N16'),
('F06',52.4,55.8,5.4,10.1,.34,17.1,4,'hip',2.1,'D16 D18 N16'),
('F07',55.8,67.6,1.75,14.3,.34,21.0,5,'gable',2.65,'D16 N16 N09'),
('F08',67.6,73.9,3.42,11.5,.34,21.0,5,'long',1.93,'D18 N16'),
('F09',73.9,83.8,.7,12.9,.34,26.4,6,'gable',2.5,'D16 N16 N09'),
('F10',83.8,96.55,1.96,12.9,.34,20.7,5,'long',2.1,'D14 D18 N08 N16'),
('F11',96.55,106.3,.35,16.4,.34,26.7,6,'hip',3.15,'D14 N08 N16'),
('F12',106.3,121.65,1.56,13.4,.34,18.5,4,'long',2.2,'D14 N08 N16'),
('F13',140.33,145.1,2.3,13.3,.34,20.6,5,'gable',2.65,'D11 D14 N16'),
('F14',145.1,155.6,.53,15.85,.34,16.9,4,'gable',2.5,'D11 N08 N16'),
('F15',155.6,168.1,1.4,15.1,.34,17.6,4,'long',2.46,'N08 N09 N16'),
('F16',168.1,176.3,.85,13.7,.34,11.5,3,'gable',2.45,'D11 N08 N16'),
('F17',176.3,182.6,1.5,13.1,.34,11.2,3,'gable',2.4,'D11 N08 N16'),
('F18',182.6,187.5,3.8,12.3,.34,13.7,3,'hip',2.3,'D11 N08 N16'),
('M01',.8,12.6,17.3,17.3,12.5,37.5,6,'gable',2.9,'D04 N04 D15'),
('M02',12.6,22.7,18.9,16.4,12.5,36.5,6,'long',2.3,'D05 N04 D15'),
('M03',22.7,34.3,20.2,17.2,12.5,31.1,4,'long',2.5,'N04 N08'),
('M04',34.3,47.8,17.55,20.0,12.5,32.7,5,'gable',2.78,'N08 N09'),
('M05',47.8,61.8,21.1,16.7,12.5,27.5,4,'long',2.35,'N08 D18'),
('M06',61.8,74.0,18.45,13.9,12.5,26.6,3,'long',2.50,'N08 D18'),
('M07',74.0,86.1,18.8,18.7,12.5,28.8,4,'hip',2.9,'N08 N09'),
('M08',86.1,99.068,19.25,16.4,12.5,27.3,3,'hip',3.12,'N02 N08'),
('M09',103.423,120.,18.6,17.1,12.5,24.6,3,'long',2.8,'N02 N08'),
('M10',120.,128.5,19.9,15.5,12.5,26.9,3,'gable',2.8,'N09 D18'),
('M11',128.5,141.6,22.35,14.3,12.5,31.8,4,'gable',2.9,'D14 N09'),
('M12',141.6,150.3,17.8,20.1,12.5,27.2,3,'long',2.5,'N08 N16'),
('M13',150.3,165.4,20.73,17.6,12.5,31.,4,'long',2.43,'N08 D11'),
('M14',165.4,184.5,18.5,19.7,12.5,23.5,3,'hip',3.1,'D11 N08 N16'),
('U01',4.3,14.6,32.,15.9,22.1,42.86,5,'hip',2.18,'N04 D05 N08'),
('U02',14.6,33.65,23.05,24.6,34.,54.2,5,'hip',3.0,'N04 D05 D10 N16'),
('U03',33.65,48.5,39.8,19.5,23.7,37.39,4,'long',2.2,'D18 N08 N16'),
('U04',48.5,65.3,38.7,18.3,13.5,35.1,5,'long',2.6,'N02 N08'),
('U05',65.3,82.4,39.42,19.5,16.7,35.6,4,'long',2.55,'N02 N09'),
('U06',82.4,96.,40.4,17.4,13.5,36.8,5,'long',2.36,'N02 N08'),
('U07',104.8,123.7,33.76,21.7,13.5,34.5,5,'long',2.14,'N02 N08 N16'),
('U08',123.7,139.1,36.38,19.5,13.5,34.14,5,'long',2.38,'N02 N08'),
('U09',139.1,152.8,38.624,18.8,13.5,33.463,5,'long',2.36,'N02 N08'),
('U10',152.8,173.5,37.347,18.5,13.5,33.4,5,'long',2.26,'N08 N16'),
('U11',173.5,184.45,39.5,7.6,12.5,30.55,4,'hip',2.75,'N08 N16')]
# Approximate storeys and facade classes assigned only to the immediate, visible context.
HEIGHTS={
'809713507':(7,'podium','D05 N03 N16'),
'809713481':(25,'residential','N03 N04 N16'),
'809713486':(29,'black','D10 N03 N08 N16'),
'809713485':(6,'white','D10 N08 N16'),
'809713471':(7,'residential','D10 N08'),
'809713472':(11,'residential','D10 D18'),
'809713470':(9,'residential','D10 D18'),
'809713473':(22,'glass','D10 D18'),
'809713474':(14,'residential','D18 N08'),
'809713477':(38,'glass','D18 N16'),
'809713478':(25,'residential','D18 N16'),
'809713479':(30,'residential','D18 N16'),
'809713480':(28,'glass','D18 N16'),
'809713482':(27,'residential','D10 N03'),
'809713483':(22,'residential','D10 N03'),
'809713484':(16,'residential','D10 D18'),
'809713468':(12,'residential','D10 N16'),
'809713475':(19,'residential','D18 N16'),
'809713476':(24,'glass','N16 D18'),
'809713509':(5,'cliffhouse','D21 N02'),
'809713537':(5,'old','D18 D21'),
'809713538':(5,'old','D18 D21'),
'809713539':(16,'residential','D10 D18'),
'809713540':(14,'residential','D18 N03'),
'809713541':(18,'cream','N03 N04 D10 N09'),
'809713527':(7,'old','D18 D21'),
'809713528':(8,'old','D18 D21'),
'809713529':(11,'residential','D10 D18'),
'809713530':(13,'residential','D10 D18'),
'809713531':(18,'residential','D10 D18'),
'809713526':(7,'old','D18 D21'),
'809713525':(7,'old','D18 D21'),
'809713488':(37,'glass','D10 N16'),
'809713464':(7,'residential','N10 D17'),
'809713465':(8,'residential','N10 D17'),
'748940003':(35,'crown','N10 D05 D17'),
'809713466':(28,'round','D05 N10'),
'809713467':(28,'round','D05 N10'),
'1128462224':(32,'residential','D05 D17'),
'847288621':(9,'residential','D17 N10')}
def topo(x,y):
    a=topo.arr
    return (int(a[int(clamp(round((y+930)/1.25),0,1008)),int(clamp(round((x+530)/1.25),0,1008))])-32768)/128.
topo.arr=np.fromfile(H/'HYC_1009.r16',dtype='<u2').reshape(1009,1009)
def skyline():
    result=[]
    for obj in json.loads((H/'HYC_local_metres.json').read_bytes())['features']:
        t=obj['properties']
        key=str(t.get('way_id','n'))
        if t['class']!='building' or key not in HEIGHTS:continue
        n,kind,src=HEIGHTS[key]
        g=shape(obj['geometry']);x,y=g.centroid.coords[0]
        if g.geom_type!='Polygon':continue
        src_height=t.get('height')
        osm_levels=t.get('building:levels')
        if osm_levels:n=int(float(osm_levels))
        pitch={'black':3.62,'glass':3.58,'white':3.82,'cream':3.43,'crown':3.1,'round':3.12,'podium':3.65,'cliffhouse':3.5}.get(kind,3.08)
        h=float(src_height) if src_height else n*pitch
        foundation=topo(x,y)
        if key=='809713507':foundation=21.85
        if kind=='crown':foundation=6.4
        if kind=='cliffhouse':foundation=1.2
        if kind in ('white','black','cream'):foundation=float(cang_z(x))
        if kind=='old' and 28<y<73:foundation=min(43.,topo(x,y)+.3)
        classification='OSM 高度' if src_height else 'OSM 楼层，层高为照片估算' if osm_levels else '照片估算'
        result.append(dict(key=key,x=x,y=y,n=n,z=foundation,h=h,pitch=h/n,kind=kind,source=src,category=classification,foot=g))
    return result
def doc_heights():
    lines=['# 洪崖洞首轮建筑定位与标高表','','**数据口径**　本轮没有现场测量记录。OSM 楼层标签仅代表贡献者记录，未伪称“实测数据”。无标签时按实拍开间、轮廓和相邻层数估算。表内为相对嘉滨路模型零点的米数，高层屋冠、檐灯、招牌和女儿墙另计。地形模型中的地面值不是实测标高。','','## 主体分段','','单一地标的拆分体块采用前 F、中 M、后 U 编号，不能相加当作独立建筑或景区层数。OSM 939578294 提供外轮廓，[城市档案记录](https://zfcxjw.cq.gov.cn/cqcjdag/csjy/202504/t20250416_14526589.html) 提供景区 11 层口径。N16 正面原图的临江左右端控制点与 188.28 米正立面匹配，结合 N08、D18 确定层叠遮挡。楼间退台、被挡侧墙和屋顶进深误差最大，不能视作竣工图。照片编号见 [索引](../Reference/index.md)。','','|段|X 西端至东端|前缘 Y / 进深|台基至檐口|可见层数|屋脊增高|依据|','|---|---|---|---|---|---|---|']
    for key,x0,x1,y,d,z,h,n,t,r,src in BLOCKS:lines.append(f'|{key}|{x0:.2f}–{x1:.2f}|{y:.2f} / {d:.2f}|{z:.2f}–{h:.2f}|{n}|{r:.2f}|照片估算 · {src}|')
    lines+=['','## 单独定位的构件','','|部位|首轮模型控制值|资料|','|---|---|---|','|临街拱门及台阶|F12 和 F13 间，局部 X 约 122–140 米，拱门与上方平台分开制作|照片估算 · D14 N08 N16|','|观光电梯与大字|X 约 96–105 米，前缘 Y 约 25 米，高至约 41 米|照片估算 · N08 N09 D10|','|西端高塔|U02 相邻，招牌单设转角立柱，屋冠约 60 米|照片估算 · N04 D05 N16|','|城市阳台和街道|上部出口接沧白路，嘉滨路至此约 40 米|[公开报道](https://epaper.cqdsrb.com.cn/m/att/202603/26/64a167f2-c346-4948-a709-bc57da202be7.pdf) 与 D10、N08|','|崖壁与瀑布|参考 OSM 1466385305 与 939578293，台阶和洞口按照片补形|照片估算 · D03 D22 D24 N03|','','## 必要背景轮廓','','范围只取对岸长焦、桥侧和滨江路机位需要的直接背景。遮挡较多时高度仅作为低置信度估值，未逐栋确认的外立面不能计为已还原街区。','','|OSM way|中心 X, Y|底标高|层数|主体高|分类|照片|','|---|---|---|---|---|---|---|']
    for t in skyline(): lines.append(f"|[{t['key']}](https://www.openstreetmap.org/way/{t['key']})|{t['x']:.1f}, {t['y']:.1f}|{t['z']:.2f}|{t['n']}|{t['h']:.2f}|{t['category']}|{t['source']}|")
    (root/'Logs/buildings.md').write_text('\n'.join(lines)+'\n',encoding='utf-8-sig')
def horizontal_poly(m,g,z,mat,tint,front=(0,0,1)):
    pts=np.array(g.exterior.coords[:-1],dtype='f8')
    if len(pts)<3:return
    tri=earcut.triangulate_float64(pts,np.array([len(pts)],dtype='u4'))
    for i,j,k in tri.reshape(-1,3):
        p,q,r=[tuple(v)+(z,) for v in pts[[i,j,k]]]
        m.tri(p,q,r,mat,tint,uv=[(v[0]/m.world.mats[mat]['size'],v[1]/m.world.mats[mat]['size']) for v in pts[[i,j,k]]],front=front)
def tower_shell(m,t,mat,tint):
    g=shapely.orient_polygons(t['foot'])
    z0=t['z'];z1=z0+t['h']
    ring=list(g.exterior.coords)
    bottom=min(z0-1,min(topo(x,y) for x,y in ring)-.5)
    if str(t['key'])=='809713525':bottom=max(bottom,22.116)
    for (x0,y0),(x1,y1) in zip(ring,ring[1:]):
        sill=bottom
        if str(t['key'])=='809713509' and x1-x0>19. and y1<8.22 and y0<6.:
            # The forward shop walls have real depth, with a lintel, display and glazing.
            # The gable and all residential floors remain unchanged.
            sill=z0+2.539
        m.quad((x0,y0,sill),(x1,y1,sill),(x1,y1,z1),(x0,y0,z1),mat,tint)
    # If an authored interior owns the top slab, its finish is the only
    # upward surface. A second cap here races the wood finish in the depth buffer.
    if t.get('roof_cap',True):horizontal_poly(m,g,z1,mat,tint)
def survey_cameras():
    return [dict(id='N16',loc=[110,-788.5,28.0],aim=[137.,1.5,26.7],roll=-2.,hfov=25.5),
        dict(id='N08',loc=[191.2,-68.5,40.6],aim=[100.8,18.5,28.4],roll=0.,hfov=65.0),
        dict(id='D10',loc=[189.624,-50.5,43.974],aim=[67,36,40.4],roll=0,hfov=72.0),
        dict(id='N04',loc=[18.7,-23.5,1.9],aim=[18.1,5.4,19.7],roll=0,hfov=74.),
        dict(id='N10',loc=[-44.673,-6.497,1.996],aim=[11.604,12.532,17.832],roll=0,hfov=57.177),
        dict(id='D14',loc=[135.7,-23.4,1.94],aim=[117.5,3.,13.3],roll=0,hfov=78.)]
def gray():
    w=World('graybox')
    w.cams=survey_cameras()
    m=w.mesh('SM_HYC_Masses','Survey',origin=(95,25,23),nanite=False)
    for code,x0,x1,y,d,z0,z1,n,style,rise,src in BLOCKS:
        color={'F':'d4d0c7','M':'a8b9c5','U':'909eae'}[code[0]]
        m.box(((x0+x1)*.5,y+d*.5,(z0+z1)*.5),(x1-x0-.09,d,z1-z0),'Matte',color)
        for j in range(n):
            m.box(((x0+x1)*.5,y-.1,z0+(z1-z0)/n*(j+1)-.25),(x1-x0,.4,.21),'Matte','7c929e')
        m.box(((x0+x1)*.5,y+d*.5,z1+rise*.34),(x1-x0+.51,d+1,rise*.68),'Matte','606e79')
    m.box((130,5.7,8.3),(14.,9.,2.15),'Matte','cdb388')
    m.box((100.4,39.6,26.7),(8.05,8.1,28.1),'Matte','96b9cc')
    m.box((15.5,35.,48.),(3.1,3.1,24.),'Matte','bd966e')
    m.box((97.,52.,6.4),(157.,32.,12.1),'Matte','847e7b')
    m.box((96.,62.,26.6),(150.,13.0,27.6),'Matte','847e7b')
    m=w.mesh('SM_OSM_Context','Survey',origin=(44,95,50),nanite=False)
    for t in skyline():tower_shell(m,t,'Matte','5b6471')
    m=w.mesh('SM_OSM_Quay','Survey',nanite=False)
    for i in range(-255,351,5):
        x=i+2.5;y=riverside(x);z=road_z(x)
        m.box((x,y,z-.64),(5.,22.,1.2),'Matte','5a606a')
        if i%25==0:m.box((x,y-7,z-9.88),(1.9,1.9,18.7),'Matte','697375')
        if -35<i<240:m.box((x,road_xy(x,3),cang_z(x)-.35),(5.01,17.,.65),'Matte','858b90')
    g=river.intersection(box(-600,-830,710,5))
    for a in shapely.get_parts(g):horizontal_poly(m,a,-19.5,'Matte','3a687f')
    m.box((203,-91,39.4),(24,280,2.2),'Matte','774639',rot=-1.4)
    w.save()
if __name__=='__main__':doc_heights();gray()
