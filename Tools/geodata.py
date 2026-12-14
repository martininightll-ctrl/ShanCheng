from site_frame import *
from scipy import ndimage as nd
import shapely
import rasterio as rio
from rasterio.transform import Affine
from PIL import Image
# Photo catalogues are optional and supplied separately by the artist.
items={}
for index_file in sorted((root/'Reference/catalog').glob('*_list.json')):
    for image_record in json.loads(index_file.read_text(encoding='utf-8')):
        items[image_record['id']]=image_record
from collections import Counter
H=G/'HYC'
H.mkdir(exist_ok=True)
# Heights above the reference 187.5 m road surface. Positive local Y points inland.
N0=1009
step=1.25
xmin=-530.
ymin=-930.
zdatum=187.5
aoi=box(xmin,ymin,xmin+(N0-1)*step,ymin+(N0-1)*step)
district=box(-295,-175,435,252)
river=Polygon(W['31258061'][0])
def emit(name,obj): (H/name).write_text(json.dumps(obj,ensure_ascii=False,indent=1),encoding='utf8')
def ease(k):
    t=np.clip(k,0,1)
    return t*t*(3.-2.*t)
def road_xy(x,num):
    idsets=[['831047039','672167672','831047010'],['672167671','831047009','672167678'],['1416968869'],['59146722']]
    refs=[(i,j) for k in idsets[num] for i,j in W[k][0] if not (num==3 and (j>120 or i>=273))]
    xs,ys=zip(*sorted(refs))
    return np.interp(x,xs,ys)
def riverside(x):
    return (road_xy(x,0)+road_xy(x,1))*.5
def road_z(x):
    return np.interp(x,[-500,-285,-140,-30,80,188,315,500],[2.6,1.2,.68,.16,0.,-.28,-.47,-.3])
def cang_z(x):
    return np.interp(x,[-290,-110,-45,20,130,188,250,390],[53,47.5,43.5,41.1,40.5,40.,38,35])
def ground():
    xs=xmin+np.arange(N0)*step
    ys=ymin+np.arange(N0)*step
    xx,yy=np.meshgrid(xs,ys)
    lon,lat=ll(xx,yy)
    with rio.open(next(G.glob('Copernicus*.tif'))) as src:
        invgrid=~src.transform
        cc,rr=invgrid*(lon,lat)
        window=rio.windows.Window.from_slices((int(rr.min())-3,int(rr.max())+4),(int(cc.min())-3,int(cc.max())+4))
        data=src.read(1,window=window)
        tr=src.window_transform(window)
        params=dict(driver='GTiff',width=data.shape[1],height=data.shape[0],count=1,dtype='float32',crs=src.crs,transform=tr,compress='deflate')
        with rio.open(H/'GLO30_native_crop.tif','w',**params) as out:out.write(data,1)
    raw=nd.map_coordinates(data,[rr-window.row_off-.5,cc-window.col_off-.5],order=1)
    water=shapely.contains_xy(river,xx,yy)
    flat=float(np.median(raw[water & (yy<-125)&(yy>-385)]))
    bed=flat-zdatum
    r=raw-zdatum
    shore=nd.distance_transform_edt(~water)*step-nd.distance_transform_edt(water)*step
    coarse=nd.gaussian_filter(nd.grey_opening(r,size=(45,45)),sigma=7)
    terrain=coarse.copy()
    terrain=bed+np.minimum(shore*.22,0)+ease(shore/21.)*np.maximum(coarse-bed,.2)
    terrain=np.maximum(terrain,bed-10.)
    # Walkway and quay. A grade-separated viaduct is authored as a mesh above the terrain.
    dy=yy-riverside(xx)
    top_y=road_xy(xx,3)
    upper=cang_z(xx)
    lower=road_z(xx)
    low_quay=lower-11.7
    frontage=lower-1.0
    terrainA=bed+np.clip(shore*.34,-6,7.5)
    ramp=np.maximum(3.,-dy-9.)
    terrainA=np.where(dy>-10.,low_quay,terrainA)
    terrainA=np.where(dy>-5,low_quay+ease((dy+5)/15.)*(frontage-low_quay),terrainA)
    terrainA=np.where(dy>=10,frontage,terrainA)
    # The western stairs start and end on mapped landings. Set the hillside back under the buildings.
    incline0=np.interp(xx,[-385,-280,-142,-40,-10,0,45,130,180,205,270,490],[9,5,19,31,39,44,49,50,44,44,39,32])
    incline1=np.clip(top_y-12.,incline0+7.,98.)
    rise=ease((yy-incline0)/(incline1-incline0))
    terrainA=terrainA*(1.-rise)+(upper-.82)*rise
    terrainB=upper-.82+np.clip(yy-top_y-10.,0.,220)*.086
    terrainA=np.where(yy>top_y,terrainB,terrainA)
    strength=ease((xx+430)/135.)*ease((545-xx)/169.)*ease((yy+210)/64.)*ease((267-yy)/117.)
    terrain=terrain*(1.-strength)+terrainA*strength
    terrain=np.where(water,np.minimum(terrain,bed-np.clip(-shore*.28,.22,8.0)),terrain)
    terrain=np.where((~water)&(shore<10.)&(dy<-10.)&(yy>-200),bed+np.minimum(5.,shore*.38),terrain)
    terrain=np.round(terrain*128).astype(np.int32)
    assert np.min(terrain)>=-32768 and np.max(terrain)<=32767
    hgt=(terrain+32768).astype('<u2')
    hgt.tofile(H/'HYC_1009.r16')
    Image.fromarray(hgt).save(H/'HYC_1009.png')
    # Projected geotiff retains east/north mapping, rotated to match local UE axis.
    mat=Affine(c*step,s*step,c*(xmin-step/2)+s*(ymin-step/2),s*step,-c*step,s*(xmin-step/2)-c*(ymin-step/2))
    for fil,field in [('HYC_DSM_unmodified_m',raw),('HYC_terrain_m',terrain/128.+zdatum)]:
        with rio.open(H/(fil+'.tif'),'w',driver='GTiff',width=N0,height=N0,count=1,dtype='float32',crs=local.to_wkt(),transform=mat,compress='deflate') as out:out.write(field.astype(np.float32),1)
    meta={'origin_wgs84_lonlat':O,'end_wgs84_lonlat':E,'elevation_at_ue_0_m':zdatum,'x_ccw_from_east_deg':math.degrees(theta),'projection':local.to_proj4(),'facade_length_m':math.hypot(ex,ey),'footprint_m2':Polygon(W['939578294'][0]).area,'ue_scale_cm_per_m':100,'heightmap':{'file':'HYC_1009.r16','width':N0,'height':N0,'scale_xyz':[125,125,100],'actor_xyz_cm':[xmin*100,ymin*100,0],'order':'row major, +X east-northeast, +Y south-southeast, unsigned little endian Z = 32768 + 128 * (elevation - datum in metres)','components':8,'sections_per_axis':2,'section_quads':63},'river_level_m':flat,'range_m':[terrain.min()/128+zdatum,terrain.max()/128+zdatum],'checks':[]}
    for x,y,label in [(80,-300,'water bed'),(80,-25,'below north sidewalk'),(80,0,'beneath front'),(80,80,'beneath Cangbai'),(-40,29,'cliff base'),(160,145,'background relief')]:
        iz=int(round((y-ymin)/step));ix=int(round((x-xmin)/step))
        meta['checks'].append([x,y,label,round(float(raw[iz,ix]),3),round(float(terrain[iz,ix])/128.+zdatum,3)])
    emit('geo_meta.json',meta)
    print('terrain',meta['range_m'],'water',flat,'cross section',meta['checks'])
def vectors():
    rel_build={mid:(k,t) for k,(members,t) in R.items() if 'building' in t for typ,mid,role in members if typ=='way' and role=='outer'}
    rows=[]; lines=[]; footprints=[];count=Counter()
    for key,(p,t) in W.items():
        t=t.copy()
        if key in rel_build:
            rid,rprops=rel_build[key]
            t.update(rprops);t['parent_relation']=rid
        if key=='31258061':
            kind='river';geom=river.intersection(aoi)
        elif ('building' in t or 'building:part' in t) and len(p)>3 and p[0]==p[-1]:
            kind='building';geom=shapely.make_valid(Polygon(p))
        elif 'highway' in t or 'railway' in t:
            kind='rail' if t.get('railway') else 'steps' if t.get('highway')=='steps' else 'road'
            geom=LineString(p)
        elif 'man_made' in t or 'natural' in t or 'waterway' in t:
            kind='support';geom=LineString(p)
        else:continue
        if not geom.intersects(district):continue
        if kind in ['road','steps','rail','support']:geom=geom.intersection(district)
        if geom.is_empty:continue
        props={a:b for a,b in t.items() if not any(x in a for x in ('contact:','phone','email','website','addr:'))}
        props.update({'way_id':int(key),'class':kind})
        count[kind]+=1
        def geo(x,y,z=None):return ll(np.asarray(x),np.asarray(y))
        rows.append({'type':'Feature','properties':props,'geometry':mapping(transform(geo,geom))})
        lines.append({'type':'Feature','properties':props,'geometry':mapping(geom)})
    for k,(p,t) in N.items():
        if not district.contains(Point(p)):continue
        if not ('highway' in t or t.get('tourism')=='viewpoint' or 'natural' in t or 'entrance' in t):continue
        props={'class':'anchor','node_id':int(k),**{a:b for a,b in t.items() if a in ['name','tourism','natural','highway','entrance','bus']}}
        count['anchor']+=1
        rows.append({'type':'Feature','geometry':mapping(Point(ll(*p))),'properties':props})
        lines.append({'type':'Feature','geometry':mapping(Point(p)),'properties':props})
    emit('HYC_4326.geojson',{'type':'FeatureCollection','features':rows})
    emit('HYC_local_metres.json',{'type':'FeatureCollection','features':lines})
    emit('inventory.json',dict(count))
    print(count)
def photos():
    meta=[]
    md=['# 洪崖洞 · 实拍参考目录','','N 为夜景，D 为洪崖洞，Z、Q、J、G 含广场、沿江及背景参照，S 为街铺与露台的现场图片。前六组中后缀 _500 为 Commons 调查缩略图。S 组保留可查的原网页，供内部建模观察。机位来自照片的元数据，坐标只是初值。角度和透视需要用建筑锚点复核。图片与游戏纹理分离。','','|编号|实拍文件与来源|作者|许可|时间|WGS84 经度、纬度|局部 x, y 米|','|---|---|---|---|---|---|---|']
    for f in sorted((root/'Reference').glob('*.jpg')):
        if f.stem[:3] not in items:continue
        q=items[f.stem[:3]].copy()
        q['file']=f.name
        lis=q.get('LicenseShortName','?')
        if q.get('LicenseUrl'):lis=f"[{lis}]({q['LicenseUrl']})"
        if q.get('GPSLatitude'):
            q['raw_xy']=xy(float(q['GPSLongitude']),float(q['GPSLatitude']))
            loc=q['GPSLongitude']+', '+q['GPSLatitude'];pl=', '.join(f'{t:.1f}' for t in q['raw_xy'])
        else: loc=pl='—'
        md.append(f"|[{q['id']}]({f.name})|[{q['ObjectName'].replace('|',' / ')}]({q['web']})|{q.get('Artist','见原页').replace('|',' / ')}|{lis}|{q.get('DateTimeOriginal','—')[:10]}|{loc}|{pl}|")
        meta.append(q)
    for s in json.loads((root/'Reference/shops.json').read_bytes()):
        k=s['key'];f=k+'.jpg'
        q={'id':k,'file':f,'ObjectName':s['title'],'web':s['source'],'url':s['url'],'usage':'visual study only','originalSize':s['originalSize']}
        md.append(f"|[{k}]({f})|[{s['title'].replace('|',' / ')}]({s['source']})|见原页|内部观察，未作为游戏纹理|—|—|—|")
        meta.append(q)
    (root/'Reference/index.md').write_text('\n'.join(md)+'\n',encoding='utf-8-sig')
    (root/'Reference/index.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    print('reference photos',len(meta))
if __name__=='__main__':vectors();ground();photos()
