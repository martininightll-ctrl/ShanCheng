"""Casting and place-specific assignments for the Hongyadong milestone.
This file changes the local derived wardrobe, not any supplied Blender file.
"""
from scgeom import *
from vstory import F,inside
from access import Envelope
from vsign import here,logo,Frame
from pathlib import Path
from rig import idx
from PIL import Image
from scipy.spatial import cKDTree
# The hero is never duplicated as a pedestrian.
selection=(36,38,40,32,31,29,37,39,17,4,25,3,8,9,20,6,14,10,30,19)
females={36,38,40,32,31,29,37,39,17,4,25,8}
# Only selected roles wear the narrow teal ID, including Zhou Lan in the four-storey gallery.
staffstyles={3,16,76,78,57,44,80,69}
def badge(w,m,K,W,style):
    from v01 import matter,A,B,C,D,E
    if style not in staffstyles:return
    matter(w)
    start=m.count
    v=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)[:,:3].copy()
    x,y,z=v.T
    test=(abs(x)<.164)&(z>1.137)&(z<1.53)&(y>.018)&(y<.243)
    top=v[test]
    def depth(a,u):
        d=(top[:,0]-a)**2+(top[:,2]-u)**2
        if not len(d):return .118
        which=np.argpartition(d,min(len(d)-1,9))[:10]
        return max(.048,min(.177,np.percentile(top[which,1],94.)+.0075))
    # Fit the lanyard to the actual jacket, preserving free space around the headphone hinges.
    hanging=max(depth(x,1.326) for x in (-.033,.0,.034))
    front=max(hanging+.012,depth(.0,1.259)+.017)
    for s in [-1,1]:
        line=[]
        for i in range(12):
            t=i/11.
            a=s*(.079-.073*t);u=1.473-.161*t
            d=depth(a,u)
            if i>7:d=max(d,(i-7)*.25*front+(11-i)*.25*d)
            line.append((a,d,u))
        for a,b in zip(line,line[1:]):
            m.beam(a,b,.012,B,'0e4d50',.004,up=(0,1,0))
    m.tube((-.012,front,1.299),(.012,front,1.299),.007,C,'ccaf81',12)
    m.box((.0,front,1.249),(.072,.011,.097),B,'1c222d',bevel=.0037)
    m.box((.0,front+.007,1.249),(.068,.004,.092),A,'e3dcc3',bevel=.001)
    m.box((.0,front+.0093,1.276),(.067,.003,.031),B,'14303e')
    logo(m,Frame((.0,front+.0111,1.276),180.),(.0,0.,0.),.014,.0014,A,'fcf3dd',C,'728685')
    m.box((.019,front+.0097,1.238),(.017,.002,.027),A,'268788')
    for i in range(4):
        m.box((-.013,front+.0098,1.249-.006*i),(.032-.004*i,.0016,.002),B,'24343a')
    m.box((0.,front+.0096,1.212),(.055,.002,.004),A,'e5763a')
    count=m.count-start
    kk=np.zeros((count,4),dtype=int)
    kk[:,0]=idx['spine_05'];kk[:,1]=idx['spine_04']
    height=np.frombuffer(m.verts,dtype='<f4').reshape(-1,9)[start:,2]
    ww=np.zeros((count,4))
    ww[:,0]=np.clip(.47+(height-1.259)*3.39,.42,1.)
    ww[:,1]=1.-ww[:,0]
    K.append(kk);W.append(ww)
def wardrobe(w):
    from castfit import fit_crew
    from v01 import matter
    from ensemble import cache
    import levels
    matter(w)
    fit_crew(w,[32])
    deps=[Path(__file__),Path(levels.__file__),Path(__file__).with_name('ensemble.py')]
    folder=stage/'FittingCrew'
    for i in selection:
        record=folder/('Cast%02d.json'%i)
        model=cache/('%02d'%i)/'model.json'
        if not record.exists() or max(p.stat().st_mtime for p in deps+[model])>record.stat().st_mtime:
            from ensemble import prepare
            prepare(i)
        data=json.loads(record.read_bytes())
        assert data['body']['id']==i+40
        body=data['body']
        for field in body['slots']:
            key=field['name']
            w.mat(data['mat'][key])
            w.keep.add(key)
        w.play['people'].append(body)
def vote(w):
    # Assignment happens before the distant crowd bake. Preserve all quest, prop and vendor indices.
    B=w.play['pedestrians'];occ=Envelope(w.colliders)
    stories=w.play['neighbours']
    for person in stories:
        if person['model'] in staffstyles:person['vanso']=True
    stories[5].update(vanso=True)
    def assign(i,source,chat):
        them=B[i]
        assert not them.get('streetRole',0)
        original=them['model']
        them.update(model=40+source,woman=source in females,chat=chat,scale=1.,ensemble=source,
             vanso=40+source in staffstyles)
        assert original!=1
    # A camera crew, an after-work walking group and the street performance.
    for i,k,s in [(15,40,21),(17,32,0),(49,29,23),(53,39,9),(106,31,4),
          (21,3,11),(35,9,5),(80,8,0),(26,20,8),(47,25,4),(51,17,21),(59,37,6),
          (61,4,23),(70,30,3),(88,10,1),(93,14,5),(115,6,7),
          (129,19,8),(145,32,6),(151,31,9),(163,25,4),(185,29,23),(215,8,0),(221,37,6),(237,39,9)]:
        if i>=len(B) or B[i].get('streetRole'):continue
        assign(i,k,s)
    for i,chat in [(16,22),(52,24),(57,22),(66,24),(113,24),(141,22),(203,24),(225,22)]:
        if i<len(B) and not B[i].get('streetRole'):
            B[i].update(model=3,woman=False,chat=chat,vanso=True)
    # Office staff and guests are individuals. Stand outside the hero's through routes.
    for i,(style,x,y,ang,chat) in enumerate([(80,8.83,5.61,-90,27),(69,10.48,-15.28,-47,28),
                (57,-8.009,.992,37,25),(44,12.421,-12.985,-1,27),(26,8.211,-8.927,61,26),
                (72,-10.714,-6.999,113,28),(27,-10.851,4.636,-15,26),(12,-9.533,4.218,146,25),
                (71,5.161,9.183,-23,28),(28,6.663,8.956,-176,26)]):
        p=inside(x,y,.018)
        margin=occ.margin(p,.326,1.812)[0]
        if margin<.044:
            # Adjust only within the same bay; abort if a chair has been moved into the intended spot.
            cand=[inside(x+dx,y+dy,.018) for dx in (-.602,-.313,0.,.274,.516) for dy in (-.641,-.27,0.,.312,.561)]
            p=max(cand,key=lambda pt:occ.margin(pt,.331,1.821)[0])
        assert occ.margin(p,.32,1.81)[0]>.016,(i,p,occ.margin(p))
        B.append(dict(p=p,model=style,woman=style-40 in females or style in (12,16),vanso=style in staffstyles or style in (26,27,28,12),
                    chat=chat,yaw=ang+F.angle,scale=1.,umbrella=-1,indoor=True))
    assigned=[dict(who=i,style=a['model'],p=np.round(a['p'],3).tolist(),chat=a.get('chat',-1),staff=a.get('vanso',False))
          for i,a in enumerate(stories+B) if a['model']>=41 or a.get('vanso')]
    report=dict(lead=35,staff=len([a for a in assigned if a['staff']]),used=sorted({v['style']-40 for v in assigned if v['style']>=41}),
            supported=list(selection),characters=assigned)
    assert report['used']==sorted(selection),report['used']
    (root/'Logs/casting_live.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
    print('Casting',len(report['used']),'derived guest models,',report['staff'],'staff',flush=True)
def distant_colors(m,xy):
    # A lightly filtered albedo sample of the same atlas, not a neutral mannequin.
    d=assets/'Derived/YCCast'/('%02d'%int(m.split('_')[-1]))
    path=next(d.glob('RainPost*.png')) if m=='Ensemble_36' else next(d.glob('Ensemble*.png'))
    with Image.open(path) as im:
        arr=np.asarray(im.convert('RGB').resize((448,448),Image.Resampling.LANCZOS))
    i,j=np.clip((xy*448).astype(int),0,447).T
    return np.c_[arr[j,i],np.zeros(len(i),dtype='u1')]

