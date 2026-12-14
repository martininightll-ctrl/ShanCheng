"""Qiansimen / Jialing quay junction. The two sidewalks track the actual offset
edges of the imported slip, including the flare, in the same stationing as streets.ramp.
JX06 and D14/D16/D18/Q13-15 are photographic references. JX01/02 are proposals.
The construction envelope and its cladding are estimates, not a finished station."""
from streets import *
import random
import numpy as np
def outside_curve(s):
    p=EASTWAY
    t=directions(p)
    # Inbound vertices run west, hence the Y-normal flips without extra signs.
    u=np.c_[p[:,0]-3.521*t[:,1],p[:,1]+3.521*t[:,0],p[:,2]]
    return u[:64] if s>0 else u[::-1][:64]
def points(s,x):
    A=outside_curve(s)
    y,z=(float(np.interp(x,A[:,0],a)) for a in A[:,1:].T)
    if s>0:
        f=fade(x,186.75,188.5)
        a=lerp(inner(x),y,f)
        z=lerp(low(x),z,f)+.178
        b=lerp(6.868,a+3.485,fade(x,191.,209.))
        b=lerp(b,a+.644,fade(x,232.,239.4))
        t=clamp(-2.627,a+.165,b-.128)
        top=lerp(.336,z+.052,fade(x,188.,207.))
    else:
        f=fade(x,205.,207.)
        a=lerp(outer(x),y,f)
        z=lerp(low(x),z,f)+.178
        b=lerp(towpath(x),a-3.72,fade(x,205.,215.))
        b=lerp(b,a-.622,fade(x,251.38,259.1))
        t=lerp(a,b,.37)
        top=z
    return [(x,a,z),(x,t,top),(x,b,top)]
def floor_e(x,y):
    a,b,c=points(1,x)
    return lerp(a[2],b[2],clamp((y-a[1])/(b[1]-a[1]),0.,1.))
def pave(w,dec,s):
    A=outside_curve(s);first,last=(186.75,40) if s>0 else (205.,42)
    X=[first]+[float(a) for a in A[1:last+1,0]]
    if s>0:X[1:1]=[187.137]
    else:X[1:1]=[205.29]
    m=w.mesh('QuaySlip_'+('East' if s>0 else 'West'),'Roads',origin=(218.,-9.,.08),nanite=False,collision=True)
    P=[points(s,x) for x in X]
    for n,(a,b) in enumerate(pairs(P)):
        for i in [0,1]:
            v=[a[i],b[i],b[i+1],a[i+1]]
            uv=[(x/2.43,y/2.43) for x,y,z in v]
            surf(m,*v,'Limestone' if s>0 else 'Pavement','ded4bf' if s>0 else 'b6afa2',uv)
            dec.quad(*[add(p,(0,0,-1.344)) for p in v],'Concrete','98988d',front=(0,0,-1))
        vertical(m,a[0],b[0],.251,'Limestone','c3b496',(0,-s,0))
        vertical(dec,a[-1],b[-1],1.68,'Moss','afaa97',(0,s,0))
        mark(dec,add(a[0],(0,-s*.29,-.178)),add(b[0],(0,-s*.29,-.178)),.106,'efede5')
        for j in range(2):
            d=(0,.11*s,-.072)
            dec.beam(add(mix(a[0],b[0],(j+.01)/2),d),add(mix(a[0],b[0],(j+.987)/2),d),.214,'Pavement','f7efd6',.163,omit='D')
        if n%9==3:w.place('DrainGrille',add(b[0],(0,-s*.56,-.176)),yaw=degrees(atan2(b[0][1]-a[0][1],b[0][0]-a[0][0])))
        if s<0:
            mark(dec,add(a[0],(0,-1.126,0)),add(b[0],(0,-1.126,0)),.259,'dcad5a','Pavement',.007) if b[0][0]<253. else None
            glow_line(dec,add(a[-1],(0,-.084,-.426)),add(b[-1],(0,-.084,-.426)),.081,111,'cfecff','Lamps')
            dec.beam(add(a[-1],(0,-.02,-.607)),add(b[-1],(0,-.02,-.607)),.128,'Metal','909796',.14,omit='LR')
            for d in [.926,3.48]:
                dec.beam(add(a[-1],(0,d,-1.84)),add(b[-1],(0,d,-1.84)),.75,'Concrete','aa9b84',1.16,omit='LR')
            if n%12==5:
                q=add(a[-1],(0,1.86,-2.106))
                dec.box(q,(1.919,5.14,1.76),'Moss','c9b8a0',rot=-10.54,bevel=.14)
                dec.box(add(q,(0,0,-10.79)),(1.336,2.51,22.71),'Moss','b5ada1',rot=-10.54,bevel=.132)
                dec.tube(add(q,(0,-1.311,.944)),add(q,(0,-1.311,-18.743)),.068,'Metal','887463',9)
    vertical(dec,P[-1][0],P[-1][-1],1.51,'Concrete','c7c1a8',(1,0,0))
    if s<0:
        for a,b in pairs(fseq(first,X[-1],4.738)):
            handrail(dec,add(points(s,a)[-1],(0,.21,0)),add(points(s,b)[-1],(0,.21,0)),h=1.174,spacing=1.76,kind='quay')
    for a,b in pairs(fseq(X[-1]-5.961,X[-1],2.98)):
        parapet(dec,add(points(s,a)[0],(0,.147*s,0)),add(points(s,b)[0],(0,.147*s,0)))
    if s<0:handrail(dec,P[-1][0],P[-1][-1],h=1.174,kind='quay')
    else:
        for a,b in pairs(fseq(228.51,X[-1],2.13)):
            handrail(dec,points(s,a)[-1],points(s,b)[-1],h=1.174,kind='iron')
    for i,x in enumerate([195.09,221.213] if s>0 else [210.42,238.32]):
        pa=points(s,x)[0];y=pa[1]+s*.601
        b=points(s,x+.2)[0]
        place_pole(w,(x,y,floor_e(x,y) if s>0 else pa[2]),degrees(atan2(b[1]-pa[1],.2))+(0 if s>0 else 180),i,s>0)
    # Delineate the split on the two main decks.
    F=inner if s>0 else outer
    end=242.44 if s>0 else 249.37
    for i in range(26):
        x=end-1.627*i-.288
        mark(dec,(x,F(x)-s*.422,low(x)+.022),(x-1.62,F(x-1.62)-s*.422,low(x-1.62)+.022),.098,'f4e8ca')
        if i<10:
            h=(10-i)*.089
            mark(dec,(x,F(x)-s*.452,low(x)+.024),(x-h,F(x-h)+s*h,low(x-h)+.024),.139,'fcf4de')
    w.freeze(m)

def site_line(w,m,K):
    # The pedestrian improvement has not opened. Keep an uninterrupted
    # route under the bridge, with solid hoarding along the active works.
    R=random.Random(51046)
    X=fseq(186.699,228.63,2.18)
    for k,(a,b) in enumerate(pairs(X)):
        p,q=points(1,a)[-1],points(1,b)[-1]
        t=mix(p,q,.5);s=mathdist(p,q)
        F=Frame(t,degrees(atan2(q[1]-p[1],q[0]-p[0])))
        glass=a<193.9
        H=1.99 if glass else 2.476
        F.box(m,(0,-.01,.047),(s+.09,.341,.351),'Concrete','bcbcb6',bevel=.029)
        F.box(m,(0,0,H*.5),(s+.065,.127,H),'Shutter',tone('306870' if glass else '155c65',R.uniform(.792,1.167)))
        for dx in np.arange(-s*.5,s*.5,.139):
            F.box(m,(dx,-.071,H*.495),(.019,.024,H-.21),'WeatherSteel','688385',omit='TD')
        F.box(m,(0,-.008,H),(s+.055,.173,.087),'Paint','cbd0cd')
        F.box(m,(-s*.5,-.026,H*.5),(.102,.216,H+.085),'Metal','e2dbcc',bevel=.014)
        F.box(m,(0,-.088,.344),(s+.059,.028,.236),'Paint','242b30')
        for x in np.arange(-s*.5+.166,s*.5-.016,.339):
            F.beam(m,(x-.125,-.108,.271),(x+.032,-.108,.425),.027,'Paint','f4bf42',.106)
        F.box(m,(-s*.5,-.142,H*.703),(.107,.021,.246),'Trace',tone('fe6621',1,93))
        w.collide(F.pt(0,0,H*.482),(s+.136,.265,H+.154),F.angle)
        if k%4==1 or k==0:
            F.box(m,(0,-.196,H+.007),(.764,.425,.111),'WeatherSteel','89918e',bevel=.014)
            F.box(m,(0,-.242,H-.063),(.624,.181,.045),'Lamps',tone('f9da92',1,135))
            w.light(F.pt(0,-.314,H-.126),'ffe2ad',258,4.906,F.pt(0,-1.258,.151),outer=68,inner=27,source=.17,group='Walk')
        if k in [0,3,6,10,14,17,19]:
            word=['施工路段','注意安全','靠左通行','小心车辆','施工路段','注意安全','严禁翻越'][[0,3,6,10,14,17,19].index(k)]
            F.box(m,(0,-.112,H*.622),(s*.813,.047,.654),'Paint','f2e7ce',bevel=.016)
            F.box(m,(0,-.141,H*.622),(s*.775,.017,.571),'Paint','993b26' if k%2 else '1e484b')
            text(m,F.pt(0,-.165,H*.618),word,.314,'ffefcd',2,F.angle,width=s*.694,mat='Print')
        elif k%4==2:
            F.box(m,(0,-.109,H*.592),(s*.901,.014,1.084),'Paint','567474')
            for j in range(18):
                x=-.393*s+j*.0463*s
                h=.212+.472*R.random()
                F.box(m,(x,-.127,H*.592-.388+h*.5),(.0411*s,.019,h),'Paint','9da79c')
            F.box(m,(0,-.153,H*.592-.366),(.847*s,.03,.067),'Paint','ebddc2')
    w.collide((186.636,12.668,2.418),(.463,12.037,7.682))
    m.box((186.665,12.63,2.342),(.52,12.14,7.772),'Moss','b2ab94')
    for x,dy,key,angle,sz in [(188.41,.779,'utility',0.,1.37),(187.302,.599,'cablebox',8.,1.348),(190.43,.679,'plant',51.,1.423),(192.14,.619,'parkbench',71.,1.292),(194.33,.612,'bin_2',-46.,1.027),(197.15,.722,'bush_1',-31.,.893)]:
        y=points(1,x)[-1][1]-dy
        K.place(key,(x,y,floor_e(x,y)-.027),angle,sz,True)
    for j,x in enumerate([176.532,179.134,182.34,185.431,188.596,191.49,198.276,201.288,204.311,207.56,210.692,213.949,216.98,225.567]):
        y=(inner(x) if x<186.75 else points(1,x)[0][1])+.592
        p=x,y,walk_top(x,y) if x<186.75 else floor_e(x,y)
        w.place('Bollard',p)
        w.collide(add(p,(0,0,.342)),(.167,.168,.684))
    for x in [199.33,223.496,242.133]:
        v=towpath(x) if x<205. else points(-1,x)[-1][1]
        z=kerb(x) if x<205. else points(-1,x)[0][-1]
        yaw=-1.463 if x<205 else -10.84
        K.place('parkbench',(x,v+.916,z),yaw+90.,1.207,True)
        K.place('bin_4',(x-1.836,v+1.135,z),yaw+32.,1.02,True)
        if x>210.:K.place('plant',(x+1.511,v+.588,z),yaw+79.,1.34,True)
    # Concrete bays adjacent to the station screen. Do not open this area to the promenade.
    for a,b in pairs(fseq(228.622,264.,2.763)):
        p=points(1,a)[2] if a<=239.3 else (a,float(np.interp(a,outside_curve(1)[:,0],outside_curve(1)[:,1]))+.951,-.143)
        q=points(1,b)[2] if b<=239.3 else (b,float(np.interp(b,outside_curve(1)[:,0],outside_curve(1)[:,1]))+.951,-.143)
        h=2.546+.21*sin(a*.277)
        d=mathdist(p,q)
        F=Frame(mix(p,q,.5),degrees(atan2(q[1]-p[1],q[0]-p[0])))
        F.box(m,(0,.521,h-.676),(d+.124,.811,2*h+.494),'Brick','a6a796',bevel=.041)
        F.box(m,(0,-.049,.575),(d+.109,.529,3.681),'Moss','b0aca2',bevel=.054)
        F.box(m,(0,-.066,2.398),(d+.191,.674,.139),'Concrete','cbc3ae',bevel=.023)
        F.box(m,(-.476*d,.019,.877),(.315,.788,3.34),'Concrete','958873',bevel=.027)
        if b<242.:w.collide(F.pt(0,0,.824),(d+.23,.32,4.81),F.angle)
        for j in range(2):w.place('Fern_%d'%R.randrange(3),F.pt(R.uniform(-d*.49,d*.49),.448,2*h-.473),yaw=R.uniform(-70,70),scale=R.uniform(.832,1.876))
        if a>235.3 and R.random()<.82:K.place('tree' if R.random()<.28 else 'plane',F.pt(.043,1.414,2*h-1.02),R.uniform(-165,165),R.uniform(1.013,1.474))
        K.place('bush_1',F.pt(.223,.867,2*h-.752),R.uniform(-55,80),R.uniform(1.014,1.916))

def slope(w,K):
    m=w.mesh('Qian_East_Batter','Quay',origin=(218.,23.,12.))
    R=random.Random(1302168)
    # Screen the steep section cut into the DEM with the existing terraced retaining walls.
    for k,(y,z) in enumerate([(24.,6.6),(30.4,12.92),(35.2,19.71),(39.7,25.77),(44.83,31.956),(50.928,38.679)]):
        for i,(a,b) in enumerate(pairs(fseq(183.269,268.,7.746))):
            if k>3 and a<214.9 and b>191.:continue
            xx=(a+b)*.5;d=7.1 if k<5 else 9.83
            z1=z-.035*(xx-204.)+R.uniform(-.27,.23)
            Y=y+.042*(xx-205.)+R.uniform(-.22,.24)
            # At the upper end the local datum cannot lift the hillside into Cangbai Street.
            z1=min(z1,38.47)
            m.box((xx,Y+6.57,z1-d*.56),(b-a+.16+.032*k,13.14,d*1.123),'Moss' if (k+i)%3 else 'Brick',tone('a99f87',R.uniform(.875,1.119)))
            m.box((xx,Y+.425,z1),(b-a+.21,1.424,.29),'Concrete','b8b09f',bevel=.049)
            m.box((a,Y+.064,z1-d*.52),(.571,.833,d+.461),'Concrete','9a917e',bevel=.071)
            m.tube((a+.696,Y-.112,z1-.043),(a+.696,Y-.112,z1-d-.289),.111,'Metal','85807a',9)
            for j in range(3):
                u=a+.993+2.37*j
                m.tube((u,Y-.166,z1-1.494),(u,Y+.191,z1-1.494),.041,'Metal','292a28',8)
                if 194.<u<213. and k>2:continue
                K.place('bush_1',(u,Y+.649,z1-.153),yaw=R.uniform(-115,115),scale=R.uniform(1.2,2.37))
                if R.random()<.767:w.place('Fern_%d'%R.randrange(3),(u+.61,Y-.015,z1+.066),yaw=R.uniform(-64,64),scale=R.uniform(1.051,2.392))
            if R.random()<.88 and (xx>214.6 or xx<191.68):
                K.place('tree' if i%4==2 else 'plane',(xx+R.uniform(-1.,1.),Y+1.937,z1-.43),yaw=R.uniform(-180,180),scale=R.uniform(.868,1.575))
        if k==3:
            # Abutment and shadowed interstice behind the lower chord.
            m.box((204.04,50.7,20.48),(19.772,16.4,17.031),'Concrete','8d8373')
            m.box((204.13,50.57,33.844),(19.13,14.61,10.403),'DarkSlot','181a1b')
    # Construction around the lift pit. The six public levels are not yet in service.
    m.box((222.81,14.69,-.731),(18.09,26.86,1.117),'Concrete','929994',bevel=.14)
    for i in range(3):
        for j in range(4):
            x=216.73+6.209*i;y=4.711+6.839*j
            h=10.31+2.691*(j//2)+(2.47 if i==2 else 0.)
            m.box((x,y,h*.498-.184),(.863,.811,h+.129),'Concrete','bdb6aa',bevel=.042)
            for iz in range(6):
                x1=x+(iz%3-1)*.238;y1=y+(.231 if iz<3 else -.231)
                m.tube((x1,y1,h-.308),(x1,y1,h+R.uniform(1.42,2.481)),.023,'WeatherSteel','a28c79',6)
            if i==0 and j<3:
                m.box((222.9,y+3.39,5.167),(15.36,7.498,.321),'Concrete','c7bb9f')
                m.box((222.9,y+3.39,4.832),(15.361,.39,.632),'Concrete','a7a49d')
    for sign in [-1,1]:
        F=Frame((222.814,14.682,-.171),0 if sign<0 else 90.)
        L=7.923 if sign<0 else 11.327
        Y=-11.229 if sign<0 else -7.85
        bars=fseq(-L,L,1.567)
        for j,x in enumerate(bars):
            F.tube(m,(x,Y,0),(x,Y,9.769),.043,'WeatherSteel','949081',8)
            if j==len(bars)-1:continue
            b=bars[j+1]
            for r in range(5):
                z=.617+1.78*r
                F.tube(m,(x,Y,z),(b,Y,z),.037,'Metal','938779',7)
                F.tube(m,(x,Y-.062,z+1.761*(j%2)),(b,Y-.062,z+1.761*(1-j%2)),.034,'Paint','c99b64',7)
                if (r>1 or r==0) and (j!=2 or r<4):
                    F.box(m,((x+b)*.5,Y+.056,z+.831),(b-x+.008,.038,1.652),'Understory',tone('397b6b',R.uniform(.77,1.18)))
        for z in [1.019,5.395,8.867]:
            F.box(m,(0,Y-.09,z),(L*2.017,.144,.212),'Paint','f6bf42')
            for x in bars:F.box(m,(x,Y-.176,z),(.677,.047,.219),'Paint','241d1c')
    for i in range(25):
        x=188.831+R.random()*23.418;y=7.998+R.random()*15.351
        if i%3==1:K.place('plane',(x,y,-1.637),yaw=R.uniform(-180,180),scale=R.uniform(1.05,1.269))
        else:K.place('bush_1',(x,y,-1.441),yaw=R.uniform(0,360),scale=R.uniform(1.5,3.423))
    for i in range(17):
        x=232.693+R.random()*28.791;y=6.811+R.random()*20.881
        K.place('plane' if i%4 else 'tree',(x,y,-1.775),yaw=R.uniform(-180,180),scale=R.uniform(1.13,2.058))
    # raking maintenance lights and underside structure
    for y in [-24.,-15.7,-7.4,.9,9.2,17.5,25.8,34.1,42.4]:
        from wharf import bd
        a,b=bd(y,-8.993,-12.277),bd(y,8.993,-12.277)
        m.beam(a,b,.448,'WeatherSteel','914334',.606)
        for s in [-1,1]:
            m.beam(bd(y,5.326*s,-12.585),bd(y+1.752,5.326*s,-12.585),.492,'Metal','986352',.095)
            m.beam(bd(y+.125,5.326*s,-12.652),bd(y+1.627,5.326*s,-12.652),.248,'Trace',tone('ffe2bd',1,118),.036)
    for x,y,z in [(216.55,3.223,9.021),(229.659,3.223,9.043)]:
        m.box((x,y,z),(.682,.511,.361),'Paint','929076',bevel=.047)
        m.box((x,y,z-.221),(.593,.412,.085),'Lamps',tone('ffeed3',1,211))
        w.light((x,y,z-.289),'ffdec0',2814,13.267,(x+1.4,y-3.,-.27),source=.217,outer=46,inner=16,group='Street')
    w.freeze(m)
def pier_landings(w,K):
    m=w.mesh('Quay_Tie','Roads',origin=(216.,-9.267,.07))
    for s in (1,-1):pave(w,m,s)
    site_line(w,m,K)
    w.freeze(m)
    slope(w,K)

