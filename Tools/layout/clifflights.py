"""Hillside footway, west landing and bank. Path from OSM way 1418261460.
Lighting and foliage mass estimated from D21/D22/D24. Does not add a road."""
from streets import *
import random
def low_lanterns(w):
    m=w.mesh("Hillside_Bank","Public",origin=(-165.,4.,8.4),cull=403.)
    rng=random.Random(6262861)
    path=np.array(w.play['hillside_track'][:5])
    def anchor(x,lateral,dz):
        u=np.searchsorted(path[:,0],x,side='right');u=min(max(u,1),len(path)-1)
        a,b=path[u-1:u+1];d=b-a;f=(x-a[0])/d[0]
        c=a+f*d
        g=np.array([-d[1],d[0],0.]);g/=np.linalg.norm(g)
        c+=lateral*g
        return (float(c[0]),float(c[1]),float(c[2]+dz))
    for j,x in enumerate(fseq(-263.583,-90.134,8.78)):
        p=anchor(x,1.069,-.034)
        a=anchor(x,1.069,2.837)
        m.tube(add(p,(0.,0.,-.562)),a,.062,'WeatherSteel','715136',12,.044)
        m.tube(add(p,(0.,0.,-.305)),add(p,(0,0,.172)),.123,'Stone','b09e84',10,.099)
        for z in [.183,2.556,2.659]:
            p=anchor(x,1.069,z)
            m.tube(p,add(p,(0,0,.047)),.072,'Bronze','bc9766',10)
        w.place('LampTip',a,scale=1.049)
        b=anchor(x,.841,2.978)
        w.light(b,'ffd79c' if j%3 else 'ffe1b1',891,7.18,anchor(x+.653,.259,.431),outer=75,inner=29,shadow=True,source=.198,group='Steps')
    for j,x in enumerate(fseq(-158.61,-115.31,1.424)):
        # A low facing, with the inner edge of the rock garden above it.
        a=anchor(x-.733,1.391,-.078);b=anchor(x+.733,1.391,-.078)
        t=rng.uniform(.187,.253)
        m.beam(add(a,(0,0,-.267)),add(b,(0,0,-.267)),.384,'Moss','9d845f',.965,bevel=.028)
        m.beam(add(a,(0,0,.244)),add(b,(0,0,.244)),.459,'Limestone','b5a18b',.098,bevel=.031)
        if j%2:
            w.place('Scan_bush_1',anchor(x,2.25,-.351),rng.uniform(-170,161),rng.uniform(1.015,1.648))
        for k in range(rng.randrange(2,5)):
            w.place('Fern_'+str(rng.randrange(3)),anchor(x+rng.uniform(-.643,.713),rng.uniform(1.402,2.09),rng.uniform(.024,.129)),rng.uniform(-152,160),rng.uniform(.862,1.664))
        if j%4==0:
            w.place('Tree_plane' if j%3 else 'Tree_tree',anchor(x,4.713,-.963),rng.uniform(-167,165),rng.uniform(1.343,1.884))
        if j%6==3:
            q=anchor(x,1.93,.334)
            m.tube(add(q,(0,0,-.425)),q,.091,'WeatherSteel','423532',9)
            m.tube(q,add(q,(0,0,.044)),.089,'Lamps',tone('fac68e',.94,155),10)
            w.light(add(q,(0.,0.,.121)),'ffcd84',716,7.614,anchor(x+.389,4.947,2.374),outer=59,inner=23,source=.12,shadow=True,group='Steps')
    # Place a second source toward the inner turn. Keep the stone risers darker than the hands.
    p=anchor(-139.35,1.195,.374)
    m.box(p,(.327,.185,.147),'Bronze','a28c63',bevel=.027)
    m.box(add(p,(0,-.095,0)),(.221,.017,.089),'Lamps',tone('ffca98',.957,154),bevel=.005)
    w.light(add(p,(.017,-.141,.0)),'ffe1b0',296,6.46,source=.193,shadow=True,group='Steps')
    w.freeze(m)

