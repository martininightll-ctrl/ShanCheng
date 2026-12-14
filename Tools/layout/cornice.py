"""Cangbai terrace, lift shaft and upper arcade. Calibrated to N08/N09,
with the western signs and cornice checked against N04 and N16."""
from facades import *

def commercial_edge(w):
    m=w.mesh('Cliff_shops','Hongyadong',origin=(97.,36.,36.))
    w.mat(spec('CoolInterior',rough=.304,metal=.093,glow=4.82))
    w.mat(spec('CoolOpal',rough=.287,metal=.19,glow=9.671))
    w.mat(spec('CorridorRed',rough=.331,glow=3.02))
    w.mat(spec('PaperLetters',rough=.488,glow=9.921,two=True,kind='sign',base='Assets/Derived/Signs.png'))
    s=random.Random(1972)
    # Thin galleries behind the lift alternate food stalls, exit openings,
    # parapets with integrated lights, dark bays and glazed stair landings.
    for ix,(xmin,xmax,y,z) in enumerate([(34.04,57.593,41.09,36.191),(58.03,96.15,40.946,36.46),(104.88,119.07,39.842,36.31),(119.098,129.72,39.875,36.32)]):
        center=(xmin+xmax)*.5
        L=xmax-xmin
        F=Frame((center,y,z))
        F.box(m,(0,1.493,-.343),(L,5.794,.613),'Beam','925842',bevel=.078)
        F.box(m,(0,-1.061,-.064),(L,.89,.134),'Stone','eed9c9',bevel=.022)
        F.box(m,(0,.604,2.662),(L,3.35,.331),'Beam','9b643d')
        F.box(m,(0,-1.167,2.669),(L,.248,.251),'Lacquer','d24616')
        F.box(m,(0,-1.115,2.523),(L,.092,.062),'Strip',tone('ffd256',1,112))
        n=max(4,int(round(L/1.779)))
        for j in range(n):
            span=L/n
            dx=-.5*L+(j+.5)*span
            k=j+ix*19
            lit=(ix==2 or k%5 in (0,2,4))
            cool=(ix in (2,3) or k%7 in (0,4))
            colour=s.choice(['9eb2cc','5c829e','edfcff','587eaa','a4bdea'] if cool else ['ffb871','d08656','fbd9af','edd5ab'])
            lum=s.randint(146,238) if lit else s.randint(13,51)
            wall=tone(colour,.856,lum)
            F.quad(m,dx-span*.49,dx+span*.49,.0,2.61,-.631,'CoolInterior',wall,colors=[tone(colour,.414,lum*.42)]*2+[wall]*2)
            F.box(m,(dx+span*.487,-.743,1.321),(.085,.253,2.644),'Metal','3a3433')
            F.box(m,(dx,-.707,2.042),(span,.139,.065),'Lacquer','a57c51')
            if k%3:
                F.box(m,(dx,-.714,1.032),(.041,.072,2.019),'Metal','574b36')
                F.box(m,(dx,-.713,.078),(span,.069,.14),'Metal','594429')
            if lit:
                F.box(m,(dx,-.752,2.394),(span*.834,.12,.072),'CoolOpal' if cool else 'LED',tone('c8e3ff' if cool else 'fff1b7',1,187))
                for i in range(7):
                    dz=s.uniform(.41,1.042)
                    c=s.choice(['afb8c8','70382f','261f26','bfc0ae','d77933','4584ae','8c292e'])
                    F.box(m,(dx+span*(i-3)/8,-.68,dz*.5),(span*.112,.061,dz),'Diffuse',tone(c,.61,139),omit='BD')
            if j%4==0:
                F.box(m,(dx+span*.48,-1.152,1.31),(.177,.266,2.62),'Beam','ab7355')
                if k%3==0:lampstring(w,F.pt(dx+span*.48,-1.524,2.32),2,1,.894,.617)
        count=max(2,round(L/5.024))
        for j in range(count):
            dd=(j+.5)*L/count-L*.5
            cool=(3*ix+j)%7 in (0,1,4,5)
            tint=['cae3ff','f0fcff','b6d3ff'][j%3] if cool else ['ffdea7','fff6dd','ffaa74'][j%3]
            W=L/count
            # Thin canvas with alternating sewn panel strips, deep raking light
            # on the inside fascia and a short hanging valance.
            for k in range(7):
                u=dd+W*(k-3)/7
                a=F.pt(u,-1.313,2.711)
                b=F.pt(u,-2.14,2.46)
                m.beam(a,b,W/7+.005,'Enamel' if k%3==0 else 'Silk',
                       ('3991ba' if cool else 'c55637') if k%3==0 else 'fff1db',.039)
                F.box(m,(u,-2.146,2.395),(W/7+.002,.036,.141),'Silk',('316997' if cool else '9c3c2a') if k%3==0 else 'cfb798')
            F.box(m,(dd,-1.699,2.414),(W*.891,.165,.066),'Lamps',tone(tint,1,193))
            for side in [-1,1]:
                u=dd+side*W*.485
                m.tube(F.pt(u,-1.313,2.321),F.pt(u,-2.12,2.447),.027,'Metal','79756e',8)
                F.box(m,(u,-1.609,3.237),(.098,.072,1.048),'Trace',tone(tint,1.,57 if (ix+j)%2 else 226))
            w.light(F.pt(dd,-1.736,2.334),tint,858+(j*7+13*ix)%5*138,6.57,
                    F.pt(dd,-.84,.82),type='rect',group='Cang',size=[W*.839,.234])
        # Openwork black guardrail rather than a luminous flat strip.
        for r in (.204,.797,1.051):
            F.box(m,(0.,-1.48,r),(L,.056,.063),'Metal','786242')
        count=round(L/.336)
        for j in range(count):
            u=(j/count-.5)*L
            h=1.118 if j%5==0 else .805
            F.box(m,(u,-1.458,h*.5),(.077 if j%5==0 else .031,.068,h),'Metal','4e4440')
            if j%5==0:F.box(m,(u,-1.505,1.027),(.106,.094,.151),'LED',tone('ffe1a3',1,87))
        F.box(m,(0,-1.357,3.258),(L,.415,1.173),'Metal','272326')
        for i in range(round(L/4.565)):
            c=L/round(L/4.565);dx=(i+.5)*c-L*.5
            hit=shops[(ix*6+i+18)%len(shops)][0]
            if ix==2:hit=['观景栈道','民俗街入口','扶梯'][i%3]
            tint=['ffc59f','ff3724','fa4330','f1ebff','ffae76','9abffe'][((ix+1)*3+i)%6]
            text(m,F.pt(dx,-1.59,3.269),hit,.651,tint,2,width=min(c*.872,.738*len(hit)),mat='PaperLetters')
            F.box(m,(dx-c*.495,-1.593,3.297),(.037,.071,1.027),'Trace','fce0ae')
        F.box(m,(0,-.395,3.885),(L,2.373,.198),'Stone','ad8975')
        for j in range(max(1,round(L/3.481))):
            x=-L*.5+1.23+j*3.481
            F.box(m,(x,-1.417,4.069),(.14,.177,.463),'Metal','776546')
            F.box(m,(x,-1.501,4.132),(.094,.081,.231),'Warm','fff1d3')
    # The bridge side of the central shaft. Dark glazing, copper jambs, lift
    # raceways, and the red lantern run visible immediately below the sign.
    for side in [-1.,1.]:
        u=100.38+3.902*side
        for y in [25.117,26.377,27.664,28.962,30.19]:
            m.box((u,y,32.172),(.117,.095,14.929),'Bronze','825e45')
            m.box((u+side*.071,y,32.453),(.027,.038,14.413),'Trace',tone('db5127',1,32))
        for k in range(8):
            z=25.229+1.835*k
            for i in range(4):
                y=25.72+i*1.296
                m.box((u,y,z),(.082,1.218,1.747),'FacadeGlass',tone('2c2426',1.,14))
                if i==0 and k in (1,2,3,5):m.box((u+.061*side,y-.246,z),(.078,.203,.761),'CorridorRed','b6471c')
            m.box((u,27.91,z+.905),(.176,6.092,.094),'Metal','875642')
        for z in [27.33,29.51,31.68,33.76,35.81,37.97]:
            m.tube((u,25.007,z),(u+.278*side,24.432,z),.032,'Metal','9a8956',8)
            w.place('Lantern_1',(u+.271*side,24.434,z-.236),scale=.81)
    m.box((100.184,23.911,25.967),(6.873,1.595,.542),'Stone','d0a979')
    m.box((100.184,23.638,27.734),(6.882,1.614,.182),'Stone','edc398')
    m.box((100.184,24.74,26.941),(6.554,.49,1.581),'FacadeGlass',tone('222423',1.,19))
    for x in [97.327,98.912,100.49,102.077,103.191]:
        m.box((x,23.417,26.875),(.101,.104,1.813),'Metal','8a805b')
    # Rear wall of the corner pavilion, lighting and fascia below the arcade.
    for x in [132.71,137.87,143.03,153.366,158.447,163.53,168.642,173.551]:
        m.box((x,45.209,37.298),(.245,.227,6.016),'Brick','a58868')
        m.box((x,45.091,36.834),(.103,.099,4.371),'Trace',tone('ffb24b',1,45))
    for x0,x1 in [(130.316,143.131),(153.28,173.699)]:
        m.box(((x0+x1)*.5,45.119,34.291),(x1-x0,.381,.61),'Brick','ba9771')
        m.box(((x0+x1)*.5,45.027,34.569),(x1-x0,.113,.047),'Trace','efad44')
        for x in np.arange(x0+.253,x1,.427):
            m.box((x,45.004,34.647),(.161,.215,.163),'Trace',tone('f6bc67',1,s.randrange(57,155)))
    w.freeze(m)

