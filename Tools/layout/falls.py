"""The two drops along the mapped watercourse 1466385305.
Coordinate v stores free fall time in seconds, not distance, so that foam
accelerates between the upper lip and the splash pool behind the bridge."""
from foliage import *
def curtains(m,x,y,z,h,v,wid,rng,n,light=1.):
    for i in range(n):
        q=(i+.5)/n
        a=x+wid*(q-.5)+rng.uniform(-.052,.054)
        b=y+rng.uniform(-.29,.197)
        reach=v*rng.uniform(.87,1.129)
        side=rng.uniform(-.166,.163)
        slope=rng.uniform(.261,.67)
        tmax=(sqrt(slope*slope+19.62*(h+.104))-slope)/9.81
        length=wid/n*rng.uniform(.348,.973)
        phase=float(rng.randrange(1,117))
        volume=rng.uniform(.49,.976)
        if j(q*5.733)>.304:volume*=.67
        last=None
        for vstep in range(23):
            u=vstep/22.;t=tmax*u
            d=.014+.061*u
            c=add((a+side*t,b-reach*t,z-.5*9.81*t*t-slope*t),
                  (d*j(phase+3.9*t),d*j(phase*.766+4.77*t),0.))
            half=length*(.57-.33*u+u*u*.493)*(1.+.17*j(phase+4.377*t))
            left=add(c,(-half,.055*j(4.51*t+phase),.0))
            right=add(c,(half,.05*j(5.29*t+phase+.66),0.))
            alpha=255.*volume*(1.-.197*u)
            rgba=tone('bbdad9',light*(.954+.052*j(phase)+.119*u),alpha)
            if last:
                m.quad(last[0],last[1],right,left,'Fall',rgba,front=(0,-1,0),
                       uv=[(phase,last[2]),(phase+1,last[2]),(phase+1,t),(phase,t)],colors=[col0,col0,rgba,rgba])
            last=(left,right,t);col0=rgba
def falls(w,K):
    rng=random.Random(19071)
    m=w.mesh('Watercourse','Geology',origin=(-32.887,26.63,15.748))
    # Support the roots of the crest all the way to the sloping cut behind it.
    for i,x in enumerate(np.linspace(-41.51,-24.224,18)):
        top=21.9+j(.831*x)*.23
        if -35.621<=x<=-30.723:top=21.823
        m.box((x,29.739,top-2.727),(1.591,4.244+.173*j(x),5.394),'WetSlab','969579',bevel=.192)
        m.box((x,34.883,top-3.347),(1.512,7.128,6.317),'Bedrock','a59b8a',bevel=.28)
        if x<-35 or x>-30.1:
            k='rock_'+str(rng.randrange(6));h=K.size(k)[2]
            K.place(k,(x,27.863,top-2.169),rng.uniform(-13,33),(.946,1.36,2.285/h))
            w.place('Fern_%d'%rng.randrange(3),(x,27.526,top-.124),rng.uniform(-160,151),rng.uniform(1.386,2.314))
            for ix in (0,1):
                w.place('Creeper_%d'%rng.randrange(3),(x-.471+ix*.48,26.966,top-.093),rng.uniform(-12,7),rng.uniform(1.44,2.67))
        else:
            m.box((x,27.789,21.526),(1.576,1.716,.624),'WetSlab','8c927c',bevel=.136)
    # Carved and limewashed plaque. Broken outline and flanks of wet stone.
    x=-38.198
    for i in range(6):
        z=8.23+2.016*i
        m.box((x-.1*j(2.31*i),25.791,z),(4.764+.568*j(i*.716),4.039,2.728),'Bedrock','d3cbbc',bevel=.447)
        for d in [-1,1]:
            k='rock_'+str(rng.choice([2,3,4]))
            K.place(k,(x+d*2.17,25.143,z-1.82),rng.uniform(0.,31.),(.69,1.12,rng.uniform(1.49,2.12)))
    m.box((x,24.267,13.719),(3.223,1.183,10.581),'Stone','c9bfae',bevel=.336)
    text(m,(x,23.664,13.891),'洪崖滴翠',2.486,'ae2719',1,vertical=True,mat='Signs',spacing=1.016)
    # Crest lantern strings as visible in N03. Vary cord lengths and yaw.
    for x0,x1 in [(-41.11,-35.739),(-30.644,-25.579)]:
        m.tube((x0-.081,25.681,21.937),(x1+.081,25.681,21.937),.046,'Metal','5b402e',8)
        for x in np.linspace(x0,x1,8):
            m.tube((x,25.681,21.937),(x,27.941,21.537),.021,'Metal','483a2b',8)
            z=21.868-rng.uniform(.036,.297)
            m.tube((x,25.681,21.94),(x,25.681,z),.008,'Metal','594836',6)
            for ix in range(1+(rng.random()<.891)+(rng.random()<.981)):
                w.place('Lantern_1',(x,25.681,z-.581*ix),yaw=rng.uniform(-24,25),scale=.894)
        w.light(((x1+x0)/2,25.663,20.823),'ff4b2a',852,5.987,source=.729,group='Cliff')
    # Shallow shelf, spillway and floor of the plunge pool.
    for x0,x1,y0,y1,z in [(-37.632,-26.601,16.113,26.776,5.966),(-38.863,-25.133,13.189,16.293,.827),
                           (-35.38,-30.743,26.936,35.801,21.851)]:
        m.box(((x0+x1)*.5,(y0+y1)*.5,z-.617),(x1-x0,y1-y0,1.026),'Scree','929784',bevel=.108)
        p=[(a,b,z) for a,b in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]]
        m.quad(*p,'WetSlab','65796a',uv=[(a*.328,b*.328) for a,b,z in p],front=UP)
    for i in range(27):
        x=-38.336+i*.43
        if -35.6<x<-30.15:continue
        k='rock_'+str(rng.randrange(6))
        K.place(k,(x,21.871+.91*j(x),5.588),rng.uniform(-180,180),rng.uniform(.44,1.131))
    w.freeze(m)
    m=w.mesh('Hanging_water','Geology',origin=(-33.1,23.236,9.487),shadow=False,gi=False,nanite=False,cull=334.)
    curtains(m,-33.039,27.025,21.92,16.012,2.694,4.659,rng,29)
    curtains(m,-33.221,27.553,21.879,15.962,2.297,4.492,rng,14,.79)
    for a,b,h in [(-35.676,1.32,6.05),(-31.912,2.912,6.084),(-28.472,1.482,6.136)]:
        curtains(m,a,15.535,h,h-.795,1.711,b,rng,12,.832)
    w.freeze(m)
    for k,p,s in [('Fall',(-32.811,26.812,21.918),1.),('Whitewater',(-32.98,22.412,5.991),1.15),
                  ('Cascade',(-32.911,22.056,6.012),1.22),('Whitewater',(-31.601,13.807,.853),.61),
                  ('Cascade',(-31.404,14.182,.819),.51)]:
        w.vfx.append(dict(type=k,p=list(p),scale=s))
    for p,c,lm,r,aim,angle in [
        ((-40.11,19.598,7.749),'ffb445',9185,14.,(-37.775,23.937,14.46),27.),
        ((-29.823,20.78,7.255),'d9e0d7',2689,12.,(-33.072,24.899,15.58),22.),
        ((-31.811,25.063,21.835),'d6e4e7',2192,12.,(-32.911,25.922,13.33),21.),
        ((-29.112,14.44,6.102),'ffd77c',1232,7.25,(-32.11,18.331,6.908),32.),
        ((-39.918,11.938,.911),'ebffab',650,6.957,(-41.79,14.682,5.41),33.),
        ((-24.24,11.13,.839),'d7ffaa',645,7.087,(-22.91,14.244,6.),39.)]:
        w.light(p,c,lm,r,aim,outer=angle,inner=angle*.37,source=.19,shadow=True,group='Cliff')
    w.cams.extend([dict(id='Spray',loc=[-31.091,17.751,12.32],aim=[-34.29,25.677,15.89],hfov=84.343)])

