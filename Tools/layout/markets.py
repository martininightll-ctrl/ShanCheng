"""Pedestrian-scale fabric, merchandise and utilities for the existing public bays."""
from restaurant import *
from life import wicker
from lettering import shops
def shop_materials(w):
    for v in [
      spec('Tubelight',rough=.36,glow=3.364,two=True),
      spec('Charcoal',rough=.731,glow=.117),
      pbr('Rattan','fine_grained_wood',.73,strength=1.57,rough=.78),
      pbr('Canopy','cotton_jersey',.441,two=True,strength=1.771,rough=.427),
      spec('BulbGlass',rough=.21,glow=2.026,two=True),
      spec('FrostPrint',base='Assets/Derived/Signs.png',kind='sign',glow=2.617,rough=.38,two=True)]:
        w.mat(v)
def cable(m,a,b,slack=.061,width=.006,tint='302b28',n=9,material='Matte'):
    last=a
    for j in range(1,n+1):
        t=j/n
        q=add(mix(a,b,t),(0.,0.,-slack*4.*t*(1.-t)))
        m.tube(last,q,width,material,tint,n=6,caps=False);last=q
def fabric(m,F,y,width,h,depth,cloth,band,alternate):
    m0=max(3,int(width/.37));steps=10
    for s in (-1,1):
        u=s*(.5*width-.083)
        F.tube(m,(u,y,h-.67),(u,y-depth,h-.341),.014,'Metal','a3a5a4')
        F.tube(m,(u,y,h+.051),(u,y-depth,h-.336),.014,'Metal','d5d4cd')
        F.tube(m,(u,y,h-.79),(u,y,h+.114),.019,'Metal','a6aaa7')
    F.tube(m,(-.5*width,y,h),(.5*width,y,h),.045,'Metal','9e9a89')
    F.tube(m,(-.5*width,y-depth,h-.346),(.5*width,y-depth,h-.346),.026,'Metal','e7d8be')
    def P(u,t):
        squab=.048*(1.-(u/(width*.5))**2)
        return F.pt(u,y-t*depth,h-.316*t-(squab+.0135*sin(u*6.2))*sin(t*pi)+.0086*sin(23.5*u)*t)
    for i in range(m0):
        x0=(i/m0-.5)*width;x1=x0+width/m0
        v=cloth if not alternate or i%2==0 else band
        for j in range(steps):
            a=j/steps;b=(j+1)/steps
            pts=[P(x0,a),P(x0,b),P(x1,b),P(x1,a)]
            m.quad(*pts,'Canopy',v,uv=[(x*1.753,y*2.05) for x,y in ((x0,a),(x0,b),(x1,b),(x1,a))],front=UP)
        def fringe(s,z):
            x=x0+(x1-x0)*s
            return add(P(x,1.),(0,0,-z*(.146+.041*sin(pi*s))))
        for j in range(5):
            p=j/5;q=(j+1)/5
            for a,b,shade in [(0.,.84,v),(.84,1.,band)]:
                m.quad(fringe(p,a),fringe(p,b),fringe(q,b),fringe(q,a),'Canopy',shade,uv=[(p,a),(p,b),(q,b),(q,a)],front=F.front())
        m.tube(P(x0,0),P(x0,1.),.003,'Matte',tone(v,.72),5,caps=False)
def displaybox(m,F,p,width,h,c,word,style,angle=0,illum=True):
    S=Frame(F.at(p),F.angle+angle)
    S.box(m,(0,0,0),(width+.065,.104,h+.082),'Metal','4e443a',bevel=.016)
    S.box(m,(0,-.051,0),(width,.036,h),'BulbGlass' if illum else 'Oiled',tone(c,1.,213),bevel=.012)
    S.box(m,(0,-.076,.5*h-.025),(width-.061,.009,.008),'Tubelight' if illum else 'Bronze','f1bc73')
    S.box(m,(0,-.076,-.5*h+.025),(width-.061,.009,.008),'Tubelight' if illum else 'Bronze','f1bc73')
    if style==0:
        text(m,S.pt(0,-.076,.014),word,.747*width,'fff2d3',0,S.angle,True,width=min(width*len(word)*.824,.813*h),mat='FrostPrint' if illum else 'Print')
    else:
        text(m,S.pt(0,-.076,.006),word,min(.698*h,.898*width/len(word)),'fef2d4',style,S.angle,mat='FrostPrint' if illum else 'Print')
def blade(w,m,F,x,h,word,colour,span=.564,down=1.917):
    # Perpendicular signs are double-faced so that they read in both directions.
    z=h+.5*down
    for a in (-1.,1.):
        v=z+a*(down*.5-.161)
        F.box(m,(x,-.463,v),(.069,.721,.059),'Metal','6a5337',bevel=.009)
        F.box(m,(x,-.217,v),(.176,.056,.217),'Metal','785439',bevel=.011)
        displaybox(m,F,(x+a*.068,-.808,z),span,down,colour,word,0,a*90,True)
    F.box(m,(x,-.808,z),(.164,span+.019,down+.013),'Metal','53413c',bevel=.018)
    cable(m,F.pt(x,-.212,h+down+.18),F.pt(x,-.789,h+down),.079)
def storefronts(w,K):
    rng=random.Random(91234)
    m=w.mesh('Shop_fronts','Markets',origin=(98.,1.,1.992),cull=292.)
    for i,S in enumerate(w.play['stores']):
        if S['entrance'] or i==0:continue
        F=Frame(S['p'],S['angle'])
        length=S['length'];left=-.5*length;right=.5*length
        h=S['h'];depth=S['depth'];j=S['id'];word,topic,_=shops[j%len(shops)]
        c=('7d1c0f','1f431f','722c19','6f311e','1d3746','74201f','365347','842012','554238')[i%9]
        # Exposed wiring, insulators and a small address panel fixed to the timber.
        for line in range(2 if i%3 else 3):
            y=-.303-.045*line
            cable(m,F.pt(left,y,h-.335),F.pt(right,y,h-.329),.09+line*rng.uniform(.023,.113),.007 if line!=1 else .012,n=15)
        for x in (left+.287,right-.311):
            F.box(m,(x,-.135,h-.284),(.044,.407,.042),'Oxide','916f4b')
            F.tube(m,(x,-.306,h-.325),(x,-.306,h-.265),.022,'Enamel','c7bf9f',9)
        U=left+.064
        F.box(m,(U,-.267,1.961),(.194,.013,.177),'Enamel','264e68',bevel=.004)
        text(m,F.pt(U,-.275,2.012),'嘉滨路',.046,'fff4d7',2,F.angle,mat='Print')
        text(m,F.pt(U,-.275,1.933),'1'+('%02d'%i),.084,'fff6e1',2,F.angle,mat='Print')
        # Only a subset of bays has freestanding projecting signage.
        if i in (1,4,6,10,14,16,18,22,24,26,29,31):
            blade(w,m,F,right-.145,2.192+rng.uniform(.02,.324),topic,'a8160e' if i%3 else '195168',.468 if i%2==0 else .513,1.726)
        if i in (3,7,9,12,15,18,20,22,25,28,30):
            fabric(m,F,-.181,length-.285,3.081,rng.uniform(.67,1.043),c,'e6ce9b' if i%2 else 'efb05b',i in (9,15,20,25))
        if i in (2,3,4,5,6,9,10,12,13,15,16,17,18,20,21,22,24,25,27,29):
            z=2.81
            n=max(2,round((length-.31)/1.37))
            for k in range(n):
                x=left+.221+(length-.442)*(k+.5)/n
                d=(length-.482)/n-.118
                tint='ffdfae' if i%3 else 'd0e6ff'
                F.box(m,(x,-.279,z),(d+.066,.136,.063),'Metal','675a48',bevel=.006)
                F.tube(m,(x-.5*d,-.293,z-.047),(x+.5*d,-.293,z-.047),.024,'Lamps',tone(tint,1.,193),12)
                for a in [-1,1]:F.box(m,(x+.5*d*a,-.277,z-.037),(.019,.133,.083),'Enamel','aca083')
            if i in (3,6,10,15,18,20,21,22,25):
                w.light(F.pt(.057,-.383,2.669),'ffe2b6' if i%3 else 'deedff',289,4.34,F.pt(.23,-1.008,.42),source=.104,type='rect',size=[min(3.12,length-.5),.136],group='Retail',shadow=True)
        if i in (7,8,11,12,13,14,23,26,27,28,29,30):
            # An inside shop panel and stock shelves brighten the previously sealed recesses.
            S0=Frame(F.pt(0,.032,2.12),F.angle)
            displaybox(m,S0,(0,.013,.181),min(length-.764,2.02),.377,c,topic,2,illum=i not in (7,14,27))
        if i in (6,9,15,18,21,24,25):
            F.place(w,'Lantern_1',(left+.51,-.455,2.741),.744)
            F.tube(m,(left+.487,-.079,2.857),(left+.514,-.484,2.857),.015,'Metal','694932')
            F.tube(m,(left+.514,-.46,2.856),(left+.513,-.46,2.708),.005,'Matte','372517')
        if i%2 and i!=21:
            K.local(F,'plant',(left+.375,-.486,.0),rng.uniform(-89.,89.),rng.uniform(.68,1.19),True)
        if i in [2,11,17,23,24,27]:
            F.box(m,(right-.21,-.146,1.208),(.35,.062,.68),'Beam','daae8e',bevel=.013)
            text(m,F.pt(right-.21,-.185,1.203),'欢迎光临',.136,'fbdd94',0,F.angle,True,mat='Print')
    w.freeze(m)
def fruit(w,K):
    # Wicker display, citrus crates and split bamboo tubs. Per-fruit orientations break repetition.
    rng=random.Random(9123)
    for j in range(3):
        m=w.mesh('Fruit_%d'%j,'Markets',auto=False,cull=69.,gi=False)
        wicker(m,(0,0,0),.239,.236,126+j,False)
        m.tube((0,0,.039),(0,0,.204),.214,'Matte','602f18',24)
        if j==1:
            roller(m,(.0,.0,.192),.212,.176,[(0,1.),(.43,.749),(.616,.613),(.853,.287),(1.,.002)],'Matte','7c1709',21)
            for k in range(72):
                phi=k*2.39996;rr=.191*sqrt(k/72.)
                chilli(m,(rr*cos(phi),rr*sin(phi),.376-.784*rr),rng.uniform(-180,180),rng.uniform(.039,.087),rng.choice(['e54218','7b180c','bb280c','c93512']))
        for h,n in enumerate((14,10,6,1)):
            for k in range(n):
                phi=k/n*2*pi+.471*h
                r=(.167,.114,.067,.008)[h];s=rng.uniform(.031,.042)
                p=(r*cos(phi),r*sin(phi),.236+.048*h+rng.uniform(-.012,.012))
                if j==0:
                    m.orb(p,(s,s,s*.927),'Enamel',rng.choice(['d8751a','e77e11','d35f17','ff9727']),11,7)
                    m.tube(add(p,(0.,0.,s*.802)),add(p,(.006,.004,s*1.117)),.003,'Matte','49371c',6)
                    if k%2==0:m.quad(add(p,(0,0,s)),add(p,(.041,-.013,s+.006)),add(p,(.065,.004,.024)),add(p,(.029,.014,.046)),'Leaf','495c25',front=UP)
                elif j==1:
                    for a in range(3):chilli(m,add(p,(.021*(a-1),0.,.006*(a-1))),rng.uniform(-148,159),rng.uniform(.04,.086),rng.choice(['bd2412','ab1209','c34917']))
                else:
                    m.orb(p,(s*.92,s*.93,s),'Matte',rng.choice(['bbb64d','afbd64','d2c679','bca442']),10,7)
        w.freeze(m)
    m=w.mesh('Counter_Produce','Markets',auto=False,cull=105.,gi=True)
    for d in [-1,1]:
        for t in [-1,1]:
            m.box((d*.749,t*.214,.317),(.041,.071,.643),'Beam','e6d8b5',bevel=.006)
            m.box((d*.749,t*.214,.041),(.058,.079,.082),'Metal','67554a',bevel=.004)
    for h in [.176,.629]:
        m.box((0,0,h),(1.736,.574,.044),'Rattan','ebc898',bevel=.006)
        for y in (-.278,.278):m.box((0,y,h+.037),(1.731,.023,.068),'Lacquer','dbbd8d',bevel=.004)
    for i,s in enumerate(('柑橘','海椒','青梨')):
        m.box((-.557+.557*i,-.296,.614),(.174,.028,.131),'Matte','623b25',bevel=.006)
        text(m,(-.557+.557*i,-.315,.619),s,.078,'f3d19e',0,mat='Print')
    w.freeze(m)
    for x,y,angle in [(112.721,.967,-3),(25.761,.68,4),(147.231,-.476,-6),(58.232,1.086,1)]:
        F=Frame(pavement(x,y),angle)
        F.place(w,'Counter_Produce',(0.,0.,0.))
        w.collide(F.pt(0,0,.411),(1.7,.558,.804),angle)
        for i in range(3):
            F.place(w,'Fruit_'+str(i),((i-1)*.557,0,.651),1.,rng.uniform(-156,178))
        K.local(F,'box',(-.304,0,.197),88,.819)
        K.local(F,'crate',(.377,0,.197),-7,.997)
def extras(w,K):
    rng=random.Random(5950)
    for i,(x,y,a) in enumerate([
      (6.876,.185,83),(18.753,.291,-96),(46.691,1.847,10),(51.801,2.463,-27),
      (73.477,1.965,-14),(93.877,1.319,3),(107.75,1.035,9),(118.11,1.098,-7),
      (145.213,.905,-1),(154.302,-.186,4),(164.719,.843,-4),(182.066,.693,5)]):
        if i in (6,7):continue
        F=Frame(pavement(x,y),a)
        if i%3==2:
            K.place('trestle',F.o,F.angle+90,.798,True)
            F.place(w,'Drinking_Tea',(.438,0,.765),.899,3)
            F.place(w,'Floor_Service',(-.47,.078,.765),1.,6)
            for s in (-1,1):K.local(F,'fold',(.486*s,-.691,0.),rng.uniform(-60.,60.),.835,True)
            K.local(F,'cook',(-.648,.115,.765),0,.78)
        else:
            K.place('box',F.o,a,.93,True)
            K.local(F,'crate',(.011,.034,.317),8,.868)
            if i%2:K.local(F,'binbag',(.371,.024,0),8,.81,True)
            else:K.local(F,'bucket',(.423,.05,0),-13,.872,True)
    # Delivery scooter near the rider, paper route tags, parked commuter bikes.
    for k,x,y,a in [
      (1,104.364,-6.083,5),(2,103.291,-5.908,57),(3,69.471,-6.099,-7),
      (3,65.128,-6.142,9),(1,40.241,-6.187,8),(2,21.973,-6.46,176),
      (3,143.83,-6.114,7),(2,146.652,-6.126,7),(1,172.476,-6.18,4)]:
        if k==2 and x>102 and x<104:continue
        K.place('scoot'+str(k),pavement(x,y),a,.964,True)
    for i,x in enumerate((-101.,-83.,-64.18,5.724,41.01,79.41,106.536,129.412,164.376,175.32)):
        p=pavement(x,inner(x)+.512)
        if i%3:
            K.place('utility',p,yaw_at(inner,x)+90.,.916,True)
        else:
            K.place('bin_2',p,89.,.927,True)
            K.place('binbag',add(p,(.477,.124,0.)),13.,.774)
    for i,x in enumerate((22.721,64.16,84.6,122.168,132.84,176.537)):
        p=bank(x,.741)
        K.place('parkbench',p,90+yaw_at(towpath,x),1.31,True)
        if i%2:
            K.place('bin_2',bank(x+1.494,.722),0.,.828,True)
            K.place('binbag',bank(x+1.88,.701),23.,.671)
            K.place('plant',bank(x-1.365,.711),rng.uniform(0,360),1.245)
    w.cams.extend([
       dict(id='Oranges',loc=[111.778,-.077,1.698],aim=[112.64,1.017,1.159],hfov=61.),
       dict(id='Courier',loc=[105.737,-3.649,1.815],aim=[102.74,-5.291,1.392],hfov=70.4),
       dict(id='Bench',loc=[62.37,-21.921,1.577],aim=[64.115,-24.154,.942],hfov=67.),
       dict(id='Vendor',loc=[115.811,-1.597,1.921],aim=[114.148,2.314,1.745],hfov=77.4)])
def markets(w,K):
    shop_materials(w)
    cafe(w);book(w)
    kitchen(w,K)
    fruit(w,K);storefronts(w,K);extras(w,K)
    from frontroom import emporium
    emporium(w,K)

