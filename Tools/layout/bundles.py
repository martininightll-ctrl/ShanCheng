"""Small working props for the food errands. Local grip directly above the centre of mass."""
from scgeom import *
import random
def paper_loop(m,pepper):
    for sign in [-1.,1.]:
        for v in [-1.,1.]:
            path=[(.042*sign,0.,.371),(.056*sign,.008*v,.361),
                  (.094*sign,.052*v,.243 if pepper else .182),(.103*sign,.069*v,.202 if pepper else .112)]
            for a,b in zip(path[:-1],path[1:]):
                m.tube(a,b,.00321,'Silk' if pepper else 'Panel','ac221a' if pepper else 'eab878',8)
            if not pepper:
                m.tube(path[-1],(.108*sign,.071*v,.052),.00318,'Panel','bf8952',8)
    m.tube((-.052,0.,.371),(.052,0.,.371),.0092,'Lacquer','b83421' if pepper else 'e5af74',12)
    for i in range(-4,5):
        u=i*.00973
        m.tube((u-.0039,0,.371),(u+.0039,0,.371),.00956,'Panel','9b5026' if pepper else 'ad724c',9)
    if pepper:
        for u in [-.113,.093]:
            m.box((u,0.,.203),(.007,.177,.005),'Silk','a82716',bevel=.002)
            m.tube((u,-.093,.201),(u,-.093,.021),.003,'Silk','842517',7)
            m.tube((u,.093,.201),(u,.093,.021),.003,'Silk','9a190d',7)
def carryout(w):
    for flavor in ['Iced','Spice']:
        m=w.mesh('Tiffin_'+flavor,'Personal',auto=False,tag='Move_'+flavor,cull=71.,gi=True)
        R=random.Random(931)
        c='a02419' if flavor=='Spice' else '1e6559'
        m.box((0,0,.019),(.231,.192,.029),'Panel','ae6e3d',bevel=.009)
        # Folded cardboard tray, pressed walls and hem.
        for s in (-1.,1.):
            m.box((.108*s,0.,.074),(.006,.182,.109),'Panel','dbac74',bevel=.002)
            m.box((0.,.091*s,.063),(.217,.006,.084),'Panel','e7b77b',bevel=.002)
            m.box((0.,.095*s,.058),(.213,.0024,.034),'Enamel',c)
            m.box((0.,.095*s,.094),(.22,.002,.005),'Panel','d19752')
            for j in range(-2,3):m.tube((.016*j,.095*s,.058),(.016*j,.098*s,.058),.0055,'Enamel','f8ead1',7)
        # Waxed rim and a snap lid with a translucent-coloured edge.
        for a,b,r,k,color in [(.033,.149,.081,'Enamel','e1e1d9'),(.137,.151,.092,'Enamel',c),(.151,.166,.094,'Enamel','fff6e4'),(.166,.171,.087,'Enamel','ddd7c2')]:
            m.tube((0,0,a),(0,0,b),r,k,color,32,r2=.09 if a==.033 else r)
        m.tube((-.081,.039,.174),(.084,-.011,.174),.0041,'Lacquer','cdb18f',9)
        m.orb((.072,-.006,.174),(.019,.012,.0037),'Enamel','fff1db',14,6)
        for j in range(3):
            a=.014*j-.046
            m.box((a,.033,.172),(.005,.018,.0019),'Enamel',c)
        paper_loop(m,False)
        w.place(m,(0.,0.,-92.))
        w.freeze(m)

