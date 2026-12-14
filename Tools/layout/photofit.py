"""Fit a rectilinear camera to surveyed, photo-estimated features.
All deviations are in displayed preview pixels. Draft estimates for framing, not a surveying claim."""
from audit_view import camera_project,matrix
from district import *
from scipy.optimize import least_squares
from pathlib import Path
import json
# Control points in real preview pixels (Cache/ previews and D14_500.jpg).
# [X,Y,Z, pixel x, pixel y, confidence]
controls={
 'N08':[(2.8,2,.4,1260,586,.70),(9.,.32,17.78,1211,470,.43),(23.6,22.45,51.,1036,225,1.4),(18.3,22.1,60,1063,166,1.3),
    (148.,46.1,49.2,158,174,1.0),(148.0,46.12,40.5,169,255,.75),(126.65,.28,.34,606,828,1.65),(126.65,.28,12.5,608,683,1.48),
    (100.4,24.9,40.7,668,306,1.5),(105.4,19.3,27.3,634,437,.43),(101.4,8.35,29.85,729,403,.75),
    (155.62,.86,17.6,256,667,.52),(121.65,1.3,18.5,640,592,.92),(106.35,1.34,18.5,788,547,.74),(96.5,.25,26.8,848,449,.67),
    (29.45,23.0,53.,990,186,.32),(95.,-23.,.23,1065,799,.37)],
 'N04':[(37.95,-.52,26.15,120,229,.9),(6.12,.1,17.75,961,358,.67),(21.3,.0,17.75,524,371,.63),
    (13.55,-1.34,10.25,714,529,1.35),(26.8,-1.12,6.35,234,653,1.03),(18.3,22.1,60.,610,69,1.45),
    (23.6,22.45,51.,523,154,1.8),(32.8,.41,18.77,240,373,.91),(6.1,.25,12.12,961,495,.58),
    (13.55,.27,4.56,715,749,.94),(20.9,1.51,15.1,512,464,.45)],
 'N16':[(.33,3.81,.34,1018,419,1),(187.5,3.81,.34,404,399,1),(126.6,.2,12.5,600,372,.95),(100.4,24.9,40.7,688,288,1.1),
    (23.6,22.45,51.,935,249,1.3),(18.3,22.1,60.,959,218,1.05),(148.,46.1,49.2,540,257,.94),(38.,.43,26.15,896,334,.89),
    (101.45,8.7,29.85,689,323,.51),(179.,41.,45.6,440,262,.52),
    (194.6,-353.,41.8,182.,244.,1.1),(194.6,-353.,-19.5,169.,634.,1.7),(201.54,-41.0,-19.5,360.,492.,1.31),(200.57,-40.,40.82,379,273,.84)],
 'D14':[(126.6,.25,.34,162,332,1),(126.6,.25,12.5,163,229,.97),(121.65,.28,12.5,213,223,1),(131.8,.27,12.5,107,226,1),
    (121.6,1.0,18.5,225,166,.99),(106.3,1.28,18.5,374,169,.61),(106.3,-.15,26.7,352,132,.53),
    (100.4,24.9,40.7,301,96,.92),(130.2,0,3.4,124,298,.54),(101.4,-1.3,10.5,401,260,.59)]}
dims={'N08':(1300,867),'N04':(1150,863),'N16':(1150,647),'D14':(500,375)}
# Priors and uncertainty. EXIF is approximate. Keep bridge viewpoints on the pedestrian side.
limits={'N08':([189.8,-69.,42.1,131.,-8.7,0.,55.],[3.5,22.,4.4,14,12,4,15]),
 'N04':([18.67,-23.47,1.84,88,29,0,71],[5,.8,.55,14,16,5,14]),
 'N16':([114.,-770.,32.,87.8,-.4,-1.98,24.],[24.,44.,8.9,4.,4.,1.5,5.]),
 'D14':([135.2,-23.6,1.89,112,19,0,79.],[8.,1.2,.87,18,10,4,14])}
def camera(key,p):
    x,y,z,a,b,r,fov=p
    v=matrix(a,b,r)[:,0]
    f=785 if key=='N16' else 135 if key=='N08' else 33
    return {'id':key,'loc':np.array([x,y,z]).tolist(),'aim':(np.array([x,y,z])+f*v).tolist(),'roll':float(r),'hfov':float(fov)}
def fit(key):
    w,h=dims[key];refs=np.array(controls[key])
    prior,sigma=map(np.array,limits[key])
    def obj(p):
        cam=camera(key,p)
        d=camera_project(cam,refs[:,:3],w,h)-refs[:,3:5]
        return np.r_[(d*refs[:,5:6]/(.025*w)).flatten(),(p-prior)/sigma]
    r=least_squares(obj,prior,x_scale=sigma,bounds=(prior-sigma*1.95,prior+sigma*1.95),loss='soft_l1',diff_step=.001,max_nfev=1400)
    p=r.x
    cam=camera(key,p)
    d=camera_project(cam,refs[:,:3],w,h)-refs[:,3:5]
    return dict(camera=cam,pose=np.round(p,3).tolist(),residual_px=d.round(1).tolist(),controls=controls[key],image=dims[key],rms_px=float(np.sqrt((d*d).sum()/len(d))))
def calibrated():
    result=survey_cameras()
    store=root/'Logs/photofit.json'
    if store.is_file():
        table=json.loads(store.read_text(encoding='utf8'))
        result=[table[r['id']]['camera'] if r['id'] in table else r for r in result]
    return result
if __name__=='__main__':
    out={k:fit(k) for k in controls}
    for k,r in out.items():
        print(k,r['pose'],'RMS px',round(r['rms_px'],1));print(np.array(r['residual_px']).round().astype(int).T.tolist())
    (root/'Logs/photofit.json').write_text(json.dumps(out,indent=1),encoding='utf8')

