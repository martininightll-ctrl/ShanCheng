"""Spinning road-car wheel inserts. Fit to the bead positions in each CC0
scan, in the same local basis as its body. Keep tyres at their authored sizes."""
from scgeom import *

def rolling_stock(w):
    w.mat(spec('ForgedMetal',rough=.224,metal=.815))
    w.mat(spec('BrakeShell',rough=.446,metal=.668))
    w.mat(spec('RubberWall',rough=.647,metal=.012))
    for style in range(3):
        name='TrafficWheels'+str(style)
        m=w.mesh(name,'Vehicles',tag='Move_Rim'+str(style),auto=False,nanite=True,shadow=False,gi=False,cull=48)
        for side in [-1,1]:
            # Local rolling axis is Y. Both sides share one draw and one transform.
            def v(angle,r,h=0.):
                return (cos(angle)*r,side*(1.+h),sin(angle)*r)
            def axis(h):return (0.,side*(1.+h),0.)
            def lathe(profile,mat,col,n=54):
                for (r1,y1),(r2,y2) in zip(profile,profile[1:]):
                    for k in range(n):
                        a=k*2*pi/n;b=(k+1)*2*pi/n
                        z=(a+b)*.5
                        dy=y1-y2;dr=r2-r1
                        direct=(cos(z)*dy,side*dr,sin(z)*dy)
                        m.quad(v(a,r1,y1),v(a,r2,y2),v(b,r2,y2),v(b,r1,y1),mat,col,front=direct)
            lathe([(.204,-.011),(.222,.008),(.234,.006),(.237,.008),(.258,.007),(.277,-.013)],'RubberWall','29282b')
            lathe([(.178,-.031),(.187,.006),(.197,.013),(.211,.013),(.216,.009),(.218,-.004)],'ForgedMetal','a6aab2')
            lathe([(.205,.015),(.21,.016)],'ForgedMetal','d7dce3')
            # The opaque brake backing covers the photocaptured stationary spokes.
            m.tube(axis(-.037),axis(.0008),.202,'BrakeShell','17191d',48)
            m.tube(axis(.001),axis(.003),.165,'BrakeShell','474443',48)
            lathe([(.076,.0031),(.078,.0048),(.136,.0048),(.138,.0031)],'BrakeShell','827f79',48)
            m.tube(axis(.004),axis(.021),.056,'ForgedMetal','636770',18,.048)
            m.tube(axis(.021),axis(.024),.027,'BrakeShell','333339',18)
            cold=['b9bac0','838489','c6ccd4'][style]
            bright=['d5dadf','a4a6aa','e1e2e4'][style]
            spokes=[5,7,5][style]
            for j in range(spokes):
                a=j*2*pi/spokes
                for k in ([0] if style==1 else [-1,1]):
                    sa=a+k*.107
                    ea=a+(.165*k+.018 if not style else .132*k-.19)
                    if style==2:sa+=.105
                    u=v(sa,.045,.016);p=v(ea,.202,.012)
                    width=[.027,.033,.026][style]
                    m.beam(u,p,width,'ForgedMetal',cold,.013,up=(0.,side,0.),bevel=.003)
                    m.beam(v(sa,.052,.023),v(ea,.194,.0191),width*.516,'ForgedMetal',bright,.002,up=(0.,side,0.))
                for k in [1,2,3]:
                    b=a+k*1.22/spokes
                    m.tube(v(b,.137,.005),v(b,.137,.006),.0037,'BrakeShell','232429',5)
            for j in range(5):
                a=j*2*pi/5+.21
                m.tube(v(a,.037,.02),v(a,.037,.025),.0065,'ForgedMetal','a9a7a3',6)
            m.tube(v(.128,.172,.015),v(.128,.189,.015),.006,'RubberWall','262329',6)
        for j in range(56):w.place(m,(0.,0.,-92.),scale=.001)
        w.freeze(m)

