"""Stone, broken ledges, wet faces and hanging vegetation in the western ravine.
Contour control from the 939578293 cliff polyline, 1418261460 walk and 1466385305 stream.
The rock texture, boulders and trees use Poly Haven scans. Distance units are metres."""
from bridgeside import *
from math import exp
cliff=np.asarray(way(939578293))[::-1]
trail=np.array(way(1418261460)[:9])
trail=np.c_[trail,np.array([8.273,8.157,8.466,8.622,9.017,13.584,17.842,22.338,40.56])]
def paths(x):
    return float(np.interp(x,trail[:,0],trail[:,1])),float(np.interp(x,trail[:,0],trail[:,2]))
def j(k):return .5*sin(1.166*k)+.34*sin(2.307*k-.533)+.16*cos(3.91*k)
def shelf(x,t):
    # t=0 at the foot, 1 directly below the top path
    y,z=paths(x)
    if x< -86.27:
        yy=np.interp(x,cliff[:,0],cliff[:,1])
        rock=y+(yy-y)*.732+min(4.,z*.524)*t
        return (x,float(rock)+.41*j(x*.22)+.57*j(.446*x+4.3*t),-.44+t*(11.37+.715*z+2.651*j(x*.1)))
    first=np.interp(x,[-86.27,-78.,-73.,-56.,-49.,-43.,-38.,-30.,-23.,-16.,-11.,-6.,-2.2,.24],
               [20.481,21.786,23.,20.88,19.21,17.89,17.,18.89,17.888,12.74,13.994,22.47,40.67,41.7])
    floor=-.381
    height=z-.19
    heightadj=.51*j(x*1.181+2.13*t)*sin(pi*t)
    zpt=floor+(height-floor)*t+heightadj
    gap=max(1.,y-first)
    s=t**1.713
    yy=first+(gap-1.08)*(.184*t+.816*s)
    noise=(.53*j(.343*x)+.71*j(.81*x+zpt*.182)+.363*j(zpt*1.069+.248*x)+.092*j(3.3*x+2.26*zpt))*(1.-t**5)
    # The central chute is nearly vertical. Keep the passage to the west
    # pavilion and the western public staircase clear of the protruding strata.
    if -41.4<x<-23.01:
        u=np.clip(min(x+41.4,-23.01-x)*.333,0,1)
        fall=24.73+3.106*t+3.071*max(0.,(t-.883)/.117)
        yy=yy+u*(fall-yy)
    if -51.<x<-42.:
        yy=max(yy,17.7+max(0.,zpt-9.24)*1.517)
    if x> -7.68:
        yy=max(yy,34.391+np.clip((x+4.536)/1.44,0,1)*6.83)
    return (float(x),float(yy+noise),float(zpt))
def panels(m,xx,n,material='Bedrock'):
    w=m.world
    profile=np.linspace(0.,1.,n+1)
    pts=np.array([[shelf(x,t) for t in profile] for x in xx])
    if xx[0]<-245.:
        # Roof clearance, including the non-colliding rock behind the upper path.
        r=pts[:,:,2]
        pts[:,:,2]=r+np.clip((-pts[:,:,0]-263.834)/5.428,0.,1.)*np.maximum(8.769-.38*r,0.)
    g=np.gradient(pts,axis=0)
    h=np.gradient(pts,axis=1)
    normals=np.cross(g,h)
    normals/=np.maximum(1.e-8,np.linalg.norm(normals,axis=2,keepdims=True))
    # UVs account for vertical and gently slanted parts of the same rock.
    ll=np.cumsum(np.linalg.norm(np.diff(pts,axis=1),axis=2),axis=1)
    ll=np.c_[np.zeros(len(pts)),ll]
    U=pts[:,:,0]*.143+.013*pts[:,:,1]
    V=-.143*(.532*ll+.468*pts[:,:,2])+.017*np.sin(U*17.)
    UV=np.stack([U,V],axis=2)
    x,y,z=pts.transpose(2,0,1)
    wet=.54+.335*np.sin(x*1.269+np.sin(z*2.016)*.15)+.142*np.sin(x*3.214+z*.335)
    factor=.76+.132*np.cos(x*.547+z*.71)+.099*np.sin(1.678*z+np.sin(.471*x))
    factor*=np.where((x>-41)&(x<-26),.719+.246*(1.-wet),1.)
    rgb=np.stack([240*factor,218*factor+8*wet,204*factor,255+0*x],axis=2)
    idx=np.arange(len(pts)*(1+n)).reshape(-1,n+1)
    a=idx[:-1,:-1].flatten();b=idx[1:,:-1].flatten();c=a+1;d=b+1
    I=np.vstack([np.c_[a,b,d],np.c_[a,d,c]])
    m.addraw(material,pts.reshape(-1,3),normals.reshape(-1,3),UV.reshape(-1,2),np.asarray(np.clip(rgb,0,255),'u1').reshape(-1,4),I)
    for j,(a,b) in enumerate(zip(xx,xx[1:])):
        p,q=pts[j,-1],pts[j+1,-1]
        if a> -87:
            pa,za=paths(a);pb,zb=paths(b)
            m.quad(p,q,(b,pb+3.782,zb-.257),(a,pa+3.782,za-.257),'Understory','baae80',uv=[(x*.094,y*.094) for x,y in [(a,p[1]),(b,q[1]),(b,pb),(a,pa)]],front=UP)
            m.quad((a,pa+3.763,-.53),(a,pa+3.763,za-.262),(b,pb+3.763,zb-.262),(b,pb+3.763,-.53),'Cliff','bdb99b',
                   uv=[(a*.168,0),(a*.168,-za*.168),(b*.168,-zb*.168),(b*.168,0)],front=(0,1,0))
def wall(w,K):
    w.mat(pbr('Bedrock','rock_face_03',6.233,rough=.773,strength=1.967,two=True))
    w.mat(pbr('Understory','forest_ground_05',5.123,rough=.87,strength=1.886,two=True))
    w.mat(pbr('WetSlab','rock_face',3.86,rough=.238,strength=1.378,two=True))
    w.mat(pbr('Scree','dry_river_pebbles',1.717,rough=.648,strength=1.341))
    m=w.mesh('Cliff_Centre','Geology',origin=(-34.606,26.,9.04))
    panels(m,np.linspace(-86.05,-.394,382),81)
    # Pedestrian courtyard and slate bands below the bells.
    terrace(m,-48.98,-11.701,6.68,19.867,.334,.438,'dad4c8','Limestone')
    for x in np.arange(-48.,-12.,2.474):
        m.box((x,12.571,.336),(.059,11.576,.003),'Moss','838f85',omit='BD')
    for y in (7.997,8.176,12.937,15.759):
        m.box((-30.387,y,.336),(36.855,.092,.005),'Stone','888375',omit='BD')
    # Supporting piers under both cliffside pavilions. The relief surface
    # is layered over the supports, leaving no unsupported cornice.
    for x,y,sx,sy,h in [(-43.56,17.941,5.968,5.706,12.487),(-16.938,16.227,6.098,6.181,12.477),(-12.968,16.296,4.791,5.731,12.371),
                       (-31.956,19.662,13.621,7.416,6.052),(-22.235,21.032,5.356,7.681,9.149)]:
        m.box((x,y,h*.5-.115),(sx,sy,h+.217),'WetSlab','b1b29d',bevel=.316)
        w.collide((x,y,h*.5-.106),(sx-.049,sy-.05,h+.19))
    # Openings and bases below the sky walk stay solid.
    m.box((-5.887,28.076,5.743),(2.342,13.77,12.622),'Stone','bdab85')
    w.collide((-5.887,28.076,5.743),(2.364,13.768,12.568))
    m.box((1.17,45.847,19.746),(6.852,3.381,40.91),'Cliff','bdafa2')
    w.collide((1.17,45.847,19.746),(6.852,3.381,40.91))
    for xx in (2.21,5.984,10.667):
        m.box((xx,38.681,7.776),(.476,.672,17.642),'Stone','bcb3a6')
    # Behind the ascent the real path climbs across a retaining wall.
    for x in np.arange(-82.789,-6.146,2.681):
        p=shelf(x,.412)
        top=p[2];w.collide((float(x),p[1]+1.842,top*.5),(2.914,3.806,top+.963))
    w.freeze(m)
    m=w.mesh('Cliff_Extension','Geology',origin=(-185.,23.34,6.417))
    panels(m,np.linspace(-295.,-86.283,196),38)
    w.freeze(m)
    rng=random.Random(2669)
    S=K.size('cliff')
    # Broad escarpment, covered westward faces and dry blocks partly embedded into the exposed sides.
    for a,b,n in [(-282.,-90.,47),(-85.,-51.,24),(-49.,-11.,31)]:
        for i in range(n):
            x=a+(b-a)*(i+.21+rng.random()*.642)/n
            p=shelf(x,rng.uniform(.079,.48))
            if x> -49. and x< -40.:continue
            if -39.<x< -25.:continue
            s=rng.uniform(.84,1.68)
            if x< -85:s*=1.56
            az,ti=rng.uniform(-23.,26.),rng.uniform(-14,16)
            if x< -261.129:continue
            if -26.<x<-18.:
                # On the east shoulder of the fall these exposed rocks have to touch the bedrock.
                # Support the overhang with a buttress and reduce its depth toward the bridge.
                K.place('cliff',(x,p[1]+1.91,1.578),az,(s*.823,s*.578,s*1.08),pitch=ti*.43)
            else:
                K.place('cliff',add(p,(0.,.53,-1.62*s)),az,(s,.73*s,1.34*s),pitch=ti)
    for x,y,h,rx,ry in [(-16.93,16.06,12.51,3.01,3.018),(-43.669,17.97,12.51,2.972,2.923),(-31.876,19.331,6.032,6.527,3.671)]:
        count=13 if h>10 else 18
        for i in range(count):
            a=-3.121+i*3.101/(count-1)
            xx=x+rx*cos(a);yy=y+ry*sin(a)
            for v in range(2):
                u=rng.uniform(.68,1.347)
                k='rock_'+str(rng.choice([0,2,3,4,5]))
                z=K.size(k)[2]
                dim=(u,.989*u,.526*h/z)
                origin=(xx+.49*j(i),yy+.36*j(i+2*v),-.096+v*.461*h)
                K.place(k,origin,rng.uniform(0,360),dim,pitch=rng.uniform(-4.,4.))
    for i in range(83):
        x=rng.uniform(-48.419,-12.776)
        if -39.9<x<-22.61:continue
        y=rng.uniform(11.658,15.299)
        k='rock_'+str(rng.randint(0,5))
        scale=rng.uniform(.181,1.234)
        K.place(k,(x,y,.248),rng.uniform(0,360),scale)
    # Edge plants at the courtyard have a low curb backing the collision.
    for x0,x1,y,h in [(-47.612,-39.072,11.283,.469),(-22.708,-12.363,10.789,.457),(-38.1,-24.807,12.992,.391)]:
        w.collide(((x0+x1)*.5,y+2.26,1.395),(x1-x0,4.47,2.1))
        stem=w.mesh('Flower_ledge_%d'%round(-x0),'Geology',origin=((x0+x1)*.5,y,.46))
        stem.box(((x1+x0)*.5,y,h*.5+.334),(x1-x0,.529,h),'Stone','b1aca0',bevel=.056)
        stem.box(((x1+x0)*.5,y,h+.336),(x1-x0+.046,.583,.087),'Moss','bcb5a1',bevel=.024)
        w.freeze(stem)

