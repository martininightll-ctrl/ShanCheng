"""Illumination and water surfaces. Exteriors key off the lighting controller's sky time."""
from streets import *
def river(w):
    # A real-time normal and projected river reflection replace the temporary finish.
    from jialing import makefield
    w.mats['River'].update(normal=rel(makefield()),metal=.073,rough=.105,arm='')
    # The surveyed bank is cut by the Landscape and the pier steps. World-space current
    # in the shader carries ripples across the separate sections.
    for n,(a,b) in enumerate([(-5220.,-322.),(-322.,-42.),(-42.,205.),(205.,585.),(585.,6692.)]):
        m=w.mesh('Jialing_%02d'%n,'Water',origin=(.5*(a+b),-230.,-19.5),shadow=False,gi=False,nanite=False)
        xs=fseq(a,b,17. if n in (1,2,3) else 100)
        ys=[-5420.,-3690.,-2310.,-1116.,-923.,-793.,-671.,-545.,-410.,-257.,-178.,-134.,-99.,-60.,-32.,0.,20.,42.,89.,133.,293.,507.,642.,875.,1177.,1821.,3317.,4700.]
        for x,u in pairs(xs):
            for y,v in pairs(ys):
                points=[(x,y,-19.5),(u,y,-19.5),(u,v,-19.5),(x,v,-19.5)]
                m.quad(*points,'River','42716a',uv=[(j/7,k/7) for j,k,h in points],front=UP)
        w.freeze(m)
def lighting(w):
    from collections import Counter
    w.mat(spec('RoomType',base='Assets/Derived/Signs.png',kind='sign',glow=1.73,rough=.4,two=True))
    for i,L in enumerate(w.lights):
        g=L['group'];x,y,z=L['p']
        if g=='Street':
            L['shadow']=True
            L['source']=.331
        if g=='Walk' and y>-10 and -44<x<183:
            L['shadow']=True
            L['source']=.219
        if g=='Arch':
            L['shadow']=y<0 or (y>0 and i%5==0)
        if g=='Retail' and L['lm']>=451:
            L['shadow']=True
            L['source']=.209
        if g=='Lantern':
            L['shadow']=True
        if g=='Tunnel' and i%4==0:L['shadow']=True
    # Indirect diffuse layers from the actual display cases and sign soffits.
    # Rect lights are directed out of shop bays, never at the camera or attached to the player.
    for x,y,z,target,c,power,width in [
       (126.74,10.55,3.13,(126.2,8.28,1.24),'ffb877',535,2.74),
       (127.1,4.65,5.71,(126.45,4.56,1.06),'ffb769',694,1.75),
       (123.83,6.89,2.357,(129.23,7.91,1.67),'ffc286',216,1.86),
       (113.96,1.33,2.815,(114.18,-1.44,1.49),'ffd4a5',706,3.72),
       (119.68,1.51,2.92,(118.92,-1.58,1.03),'ffddb1',580,2.98),
       (108.74,1.41,2.889,(107.74,-1.692,1.217),'f1edff',627,3.15),
       (101.62,.12,2.774,(102.92,-2.543,1.34),'ffe7bb',575,3.82),
       (117.36,18.06,15.46,(119.06,16.61,13.85),'fff1cd',568,2.67),
       (92.39,59.1,43.893,(88.952,60.02,41.78),'ffd5a8',1000,2.23),
       (78.94,2.61,2.93,(79.13,-.386,.73),'ffb465',452,2.65),
       (26.82,1.34,2.96,(26.44,-1.564,1.07),'ffc87a',665,2.54),
       (45.88,.744,2.916,(44.53,-1.654,.914),'edfaff',562,2.35)]:
        w.light((x,y,z),c,power,6.418,target,shadow=True,type='rect',group='Kitchen' if y<14 else 'Hall',size=[width,.61])
    # Linear LED trays and illuminated menus at ground floor, sized to the
    # individual shop leases on N08. The breezeway and lift opening stay clear.
    from lettering import shops
    m=w.mesh('EaveTrays','Hongyadong',origin=(87.,0.,3.4))
    coolset=(1,2,3,4,6,7,9,13,14,15,16,18,19,23,25,26,27,29)
    for ix,b in enumerate(w.play['stores']):
        if ix==0 or ix in (20,21,22):continue
        x,y,z=b['p']; h=b['h']; L=b['length']
        F=Frame((x,y,z),b['angle'])
        cool=ix in coolset
        c=['d2ebff','e4efff','cfdaff','f1ffff','eeeeff'][ix%5] if cool else ['ffdba9','ffb888','ffe2b5','eee6b6'][ix%4]
        ln=(L-.47)*(.886 if ix%4 else .967)
        bright=ix in (2,3,4,5,7,9,13,14,15,16,19,23,25,26,29,30)
        zh=min(2.902,h-.969)
        y0=.548 if ix%5!=0 else .849
        # Wall brackets including cantilever rods and a beaded back edge.
        for v in [-1,1]:
            u=v*(ln*.414)
            F.box(m,(u,-y0*.51,zh+.073),(.063,y0,.069),'Metal','8a7259',bevel=.009)
            F.tube(m,(u,-.09,zh+.332),(u,-y0,zh+.09),.016,'Bronze','ad8f62',7)
        F.box(m,(0.,-y0,zh+.023),(ln+.074,.262,.174),'Metal','74634e',bevel=.019)
        F.box(m,(0.,-y0,zh-.072),(ln,.23,.046),'Lamps',tone(c,1.,225 if bright else 108))
        F.box(m,(0.,-y0-.137,zh+.023),(ln,.032,.093),'CoolOpal' if bright else 'Trace',tone(c,1.,212 if bright else 107))
        if bright and (not b['entrance']):
            # Long, narrow light boxes carry real Chinese menu strips. Separate
            # the luminous diffusion layer and the opaque, printed characters.
            word=shops[b['id']%len(shops)][1]
            width=min(ln*.871,.28*len(word)+.45)
            u0=(ln*.5-width*.5-.041)*(-1 if ix%2 else 1)
            F.box(m,(u0,-.197,zh-.262),(width+.065,.103,.307),'Enamel','482623',bevel=.019)
            F.box(m,(u0,-.256,zh-.262),(width,.036,.266),'CoolInterior',tone(c,1.,213))
            text(m,F.pt(u0,-.281,zh-.259),word,.188,'6f0d18' if ix%2 else '102945',2,F.angle,width=min(.203*len(word),width*.868),mat='Print')
        w.light(F.pt(0.,-y0,zh-.133),c,(665 if cool else 464) if bright else 239,
                7.74 if bright else 5.34,F.pt(.08,-1.908,.665),shadow=True,
                type='rect',group='Arcade',size=[ln*.917,.248])
    # These stationary sources correspond to the restaurant's front pendants,
    # cool light outside the lift and the corridor ceiling.
    for x,y,z,u,v,r,lm,c,wide in [
        (125.22,7.42,3.53,126.81,9.102,1.84,342,'ffd9ad',1.182),
        (128.117,6.677,3.334,126.612,9.07,1.693,116,'e8f1ff',.94),
        (104.374,-.674,3.322,102.998,-5.362,1.675,916,'fff1df',1.295),
        (118.211,15.59,15.724,119.491,17.093,14.12,114,'fbe2c8',1.416)]:
        F=Frame((x,y,z))
        F.box(m,(0.,0.,.074),(wide+.098,.333,.129),'Enamel','665140',bevel=.031)
        F.box(m,(0.,0.,.004),(wide,.317,.056),'Lamps',tone(c,1.,211),bevel=.016)
        for s in [-1,1]:
            F.tube(m,(s*wide*.388,0.,.118),(s*wide*.388,0.,.762),.016,'Metal','483a37',7)
        w.light((x,y,z-.078),c,lm,8.32,(u,v,r),type='rect',size=[wide,.308],shadow=True,group='Kitchen' if y>0 else 'Arcade')
    w.freeze(m)
    # Illuminated footway maps provide side fill from the river, not from the player's position.
    m=w.mesh('Quay_Maps','StreetItems',origin=(92.15,-5.87,.2))
    for ix,x in enumerate((24.08,72.68,112.276,143.084)):
        y=inner(x)+.848; z=walk_top(x,y)
        F=Frame((x,y,z),165.72 if ix==2 else 180.+yaw_at(inner,x))
        for s in (-1,1):
            F.box(m,(s*.729,0,1.342),(.081,.158,2.741),'Metal','69615c',bevel=.019)
            F.box(m,(s*.729,0,.058),(.217,.392,.116),'Metal','554e4d',bevel=.026)
        F.box(m,(0,0,1.623),(1.42,.18,2.051),'Metal','393f42',bevel=.032)
        F.box(m,(0,0,2.701),(1.721,.448,.087),'Bronze','8a7551',bevel=.018)
        for side in (-1,1):
            S=Frame(F.o,F.angle+(180 if side<0 else 0))
            S.box(m,(0,-.102,1.615),(1.335,.048,1.956),'Bounce',tone('e5f2ff',1,238))
            for h1,label,bg in [(2.46,'洪崖洞   游览图','18617c'),(1.216,'嘉陵江滨江路','25657b'),(.895,'观景电梯    码头','763928')]:
                S.box(m,(0,-.13,h1),(1.293,.009,.204),'Enamel',bg)
                text(m,S.pt(0,-.14,h1),label,.139,'fffeea',2,S.angle,mat='RoomType')
            for j in range(3):
                S.box(m,(0,-.132,1.571+j*.276),(1.22,.006,.056),'Enamel','4c677b')
            for j in range(8):
                u=-.55+j*.155
                S.box(m,(u,-.135,1.79),(.014,.007,.533),'Enamel','9c8469')
                S.box(m,(u,-.141,1.585+.276*(j%3)),(.116,.006,.162),'Enamel','947855' if j<4 else '982121')
            S.box(m,(0,-.157,2.652),(1.366,.083,.042),'Lamps','d2edff')
        w.collide(F.pt(0,0,1.351),(1.533,.213,2.692),F.angle)
        w.light(F.pt(0,-.218,1.878),'e5f1ff',599 if ix==2 else 478,7.317,F.pt(.04,-4.82,1.431),shadow=True,type='rect',group='Walk',size=[1.296,1.87])
    w.freeze(m)
    # Reverse faces of the two-sided boards are also luminous at night.
    for x,y,z in [(24.08,inner(24.08)+.848,1.929),(72.68,inner(72.68)+.848,1.947),
                  (112.276,inner(112.276)+.848,1.889),(143.084,inner(143.084)+.848,1.94)]:
        n=112.1<x<112.5
        w.light((x+.091 if n else x,y-.235,z),'c2dfff',1662 if n else 889,8.163,
                (x+(2.718 if n else .21),y-4.18,1.013),shadow=True,type='rect',group='Walk',size=[1.327,1.986])
    # Repeatable sight lines for GI and exposure A/B evaluations.
    w.cams.extend([
        dict(id='Door',loc=[128.18,-2.33,1.68],aim=[125.96,8.3,3.24],hfov=76.),
        dict(id='Stall',loc=[116.41,-3.41,1.886],aim=[113.41,1.274,1.92],hfov=75.),
        dict(id='Inside',loc=[125.21,5.08,1.846],aim=[126.82,9.8,1.706],hfov=74.2),
        dict(id='Shade',loc=[129.1,6.83,1.941],aim=[125.741,-2.51,2.076],hfov=73.),
        dict(id='Upper',loc=[109.14,63.51,42.644],aim=[92.23,49.13,43.396],hfov=75.5),
        dict(id='Bank',loc=[127.,-23.25,1.32],aim=[107.,9.32,13.522],hfov=75.2),
        dict(id='Under',loc=[100.44,-122.52,-14.01],aim=[89.91,-14.43,13.5],hfov=68.47),
        dict(id='Close',loc=[115.32,-2.44,1.822],aim=[114.57,-1.21,1.5],hfov=56.4)])
    report=dict(count=len(w.lights),by_location=dict(Counter(l['group'] for l in w.lights)),
        vsm=dict(Counter(l['group'] for l in w.lights if l['shadow'])),positions=w.lights)
    (root/'Logs/fixtures.json').write_text(json.dumps(report,indent=1),encoding='utf8')
    print('Lights',report['by_location'],'cast shadows',report['vsm'],flush=True)

