"""Street wall of 809713509. S03/S04/S05 guide fixture size and display depth.
The window goods and printed menus belong to fictional businesses."""
from frontroom import *
from lettering import plaque
from tableware import sticks
# Stable layout in the two outer walls of the same footprint. A wall recess
# never extends through the rear of the OSM polygon.
BAYS=[(35,'55190d','f8d5a6'),(4,'43301f','efc47b'),(9,'123446','b4dded'),(14,'405046','fae8ba'),
      (19,'7a2d21','f2c989'),(24,'eadcc4','ad2219'),(29,'653021','fcdd9f'),(34,'174052','add4e3'),
      (1,'8e2e20','eecc97'),(6,'39302e','deb26c'),(11,'ddceb1','9f1916'),(16,'473131','d1af83')]
MENU={0:('MHot02','鲜毛肚锅','68元'),1:('MSoup03','酒酿汤圆','6元'),2:('MTea08','茉莉香茶','15元'),
      3:('MCake04','糯米饼','6元'),4:('MSpice01','煎蛋面','12元'),5:('MOil07','红油辣子','16元'),
      6:('MCake05','手作酥饼','9元'),7:('MHot01','双人餐','58元'),8:('MHot01','小火锅','48元'),
      9:('MTea08','夏日花茶','13元'),10:('MSpice20','豌杂面','12元'),11:('MOil04','香辣红油','15元')}

def books(m,F,i,width,leather=False):
    r=random.Random(900+i)
    F.box(m,(0,.117,1.139),(width,.037,2.23),'Beam','5e351d')
    for sign in (-1,1):
        F.box(m,(sign*width*.5,0,1.121),(.044,.34,2.23),'Oiled','613a24',bevel=.005)
    for j in range(7):
        z=.112+.342*j
        F.box(m,(0.,0.,z),(width,.347,.032),'Oiled','8c5234',bevel=.004)
        if j>=6:break
        depart=-width*.5+.049
        if j%2==1:
            F.box(m,(0.,-.104,z+.313),(width*.965,.04,.029),'Tubelight',tone('ffe5ba',1.,99))
        while depart+.064<width*.5:
            length=r.uniform(.084,.182) if leather else r.uniform(.023,.071)
            ht=r.uniform(.143,.244) if leather else r.uniform(.207,.307)
            depth=r.uniform(-.033,.024)
            color=r.choice(['483134','873822','5b342b','705043','af6241','3e3937'] if leather else ['a52214','244868','d4ac61','e6e1cb','763625','baa082','77a0af','32665e','e5c0a1'])
            if depart+length>width*.5-.025:break
            x=depart+length*.5
            F.box(m,(x,depth,z+.016+.5*ht),(length,.199,ht),'Lacquer' if leather else 'Panel',color,bevel=.008 if leather else .001)
            for v in [.052,.088] if not leather else [.038,ht*.76]:
                F.box(m,(x,depth-.1008,z+v),(length*.86,.003,.007 if leather else .014),'Bronze' if leather else 'Panel',r.choice(['d3a567','e5dbb8','b69763']))
            depart+=length+r.uniform(.002,.012)

def west_shop(w,build,F,dx,i):
    shop,bg,ink=BAYS[i];name,sub,font=shops[shop]
    x=dx*.5;sign=1 if i in [0,1,4,6,8,11] else -1
    timber=['684026','672e1a','583924','493328','704528'][i%5]
    wood=['926545','875031','b68d5e','754126','6c3c22'][i%5]
    tint=['a88a69','b29876','af9d84','c4a27e','ceb89e'][i%5]
    color='ffe4bb' if i not in (2,3,5,8) else 'f6ece2'
    for pos,sz,mat,col in [
        ((0,1.187,-.069),(dx+.042,3.547,.138),'Limestone',tint),
        ((0,2.871,1.357),(dx+.002,.149,2.811),'Stucco',tint),
        ((0,1.074,2.617),(dx+.051,3.817,.167),'Beam',wood),
        ((0,-.181,2.999),(dx-.054,.67,1.031),'Lacquer',timber)]:
        F.box(build,pos,sz,mat,col)
    for side in (-1,1):
        F.box(build,(side*x,1.19,1.27),(.151,3.371,2.654),'Stucco',tint)
        F.box(build,(side*(x-.168),-.213,1.304),(.381,.732,2.684),'Beam',timber,bevel=.015)
    plaque(build,F.pt(0,-.624,2.967),dx-.419,.854,name,font,F.angle,bg,ink,trim=i not in (1,3,5,10))
    F.box(build,(0,-.702,2.511),(dx-.124,.795,.086),'Metal','8b7662',bevel=.012)
    F.box(build,(0,-.875,2.457),(dx-.716,.115,.027),'Strip',tone(color,.97,173))
    m=w.mesh('Cabinet_West_%02d'%i,'Markets',origin=F.pt(0,1,1.418),cull=127.,gi=True)
    # Structure, rails, working counter. Window mullions hide the edge of the glass.
    for z in [.114,2.337]:
        F.box(m,(0.,-.47,z),(dx-.435,.138,.208),'Lacquer',timber,bevel=.008)
        F.box(m,(0.,-.54,z),(dx-.523,.016,.025),'Bronze','c89a60')
    for u in (-x+.412,-.882,.882,x-.412):
        F.box(m,(u,-.464,1.229),(.081,.139,2.446),'Oiled',wood,bevel=.009)
    glass=clearcase(m)
    for k in (-1,1):
        u,v=sorted([k*(x-.427),k*.876])
        F.quad(glass,u,v,.209,2.29,-.498,'Vitrine',tone('b2cbd2',1.,41 if k==sign else 53))
        F.box(m,((u+v)*.5,-.488,.582),(v-u,.081,.035),'Lacquer',wood)
        if i in (2,3,5,9,11):
            # Double swing doors. Two stiles and separate handles.
            F.quad(glass,min(0.,k*.856),max(0.,k*.856),.197,2.255,-.487,'Vitrine',tone('afbdc8',1.,61))
            F.box(m,(k*.026,-.474,1.218),(.045,.113,2.177),'WeatherSteel','635240',bevel=.006)
            for h in (.89,1.409):
                F.box(m,(k*.139,-.553,h),(.044,.138,.034),'Bronze','b8a083',bevel=.007)
            F.tube(m,(k*.139,-.617,.89),(k*.139,-.617,1.41),.016,'Bronze','dac092',11)
        else:
            # Two short cafe curtains with brass rings over the serving hatch.
            for z in [2.259,2.177,2.04]:
                F.box(m,(k*.439,-.493,z),(.857,.049,.024),'Oiled',wood,bevel=.004)
            for j in range(8):
                F.box(m,(k*(.035+.109*j),-.492,2.15),(.02,.042,.228),'Lacquer',timber)
    X=sign*(x-.412+.882)*.5
    def display(offset,back=False):
        if i in [2,9,11]:
            books(m,here(F,(offset,-.145 if not back else 2.56,.012)),i+(3 if back else 0),1.364,i==11)
        elif i in [0,1,4,7,8,10] and not back:
            G=here(F,(offset,-.094,0.))
            ledge(m,G,(0,0,0),1.322,.589,.821,wood)
            stock(m,G,-.001,.11,.824,10+i%6,1.047,.973,.943)
            for k in [-1,0,1]:
                bowl(m,G.pt(k*.347,-.126,.823),r=.102,h=.081)
                sticks(m,G.pt(k*.347,-.123,.912),2+i,.247)
            billboard(m,G,(.0,.129,1.711),1.182,1.17,*MENU[i],(i+2)%5)
            for k in (-1,1):
                G.tube(m,(k*.472,.13,2.161),(k*.472,.13,2.572),.012,'WeatherSteel','403934',8)
        elif i in [3,5,7,8,10] and back:
            rack(m,F,(offset,2.491,.004),2,(10+i%5,13,11,15,10,14,12,10),0,.759,True)
        else:
            rack(m,F,(offset,2.51 if back else -.136,.0),2,(16+i%4,1,6,0,3,5,18),0,.733 if back else .673)
    display(X)
    display(X*.85,True)
    # Alternate tills, cooking counters and displays on the other side of each bay.
    if i in [2,9,11]:
        display(-X)
        ledge(m,F,(0,1.287,.0),1.412,.617,.868,wood)
        cashier(m,F,(-.077,1.257,.87))
        jug(m,F.pt(.473,1.265,.869))
    else:
        rack(m,F,(-X,-.109,0),2,((11,10,12,14,13,10,15) if i in [0,1,4,5,8,10] else (5,6,7,3,16,17)),0,.658,i in [0,1,4,5,8,10])
        closed=i in [3,5]
        y=.906 if closed else -.235
        ledge(m,F,(0,y,0),1.711,.547,.912,wood)
        banner(m,F,(0.,y-.302,.51),1.378,.471,sub,'ffebbc','7d1e15' if i%2==0 else '204044',2,True)
        if i in [0,1,3,5,10]:cashier(m,F,(-.421,y,.914))
        else:
            for k in (-1,1):
                F.place(w,'DimSum%d'%((i+k)%3),(-.425+.223*k,y,.914),1.,k*4.)
        if i in [0,1,4,7,8,10]:
            jug(m,F.pt(.453,y+.086,.917))
            carafe(m,F.pt(.672,y-.02,.914),angle=F.angle)
            for j in range(3):
                cup(m,F.pt(.239+j*.125,y-.136,.914))
        else:F.place(w,'DimSum%d'%(i%3),(.444,y,.914),1.174,-5.)
        billboard(m,F,(-1.006*X,2.616,1.681),1.219,1.422,*MENU[(i+3)%12],(i+3)%5)
    # A panelled kitchen door and a bright transom give a visible rear limit.
    F.box(m,(0.,2.725,1.098),(1.104,.162,2.191),'Beam',timber,bevel=.009)
    for side in [-1,1]:
        F.box(m,(side*.247,2.635,1.554),(.423,.027,.911),'Room',tone(color,.58,105))
        F.box(m,(side*.247,2.627,.574),(.406,.053,.868),'Beam',wood,bevel=.008)
        for dx in (-.099,.099):
            F.box(m,(side*.247+dx,2.616,1.554),(.022,.021,.926),'Lacquer',timber)
    for v in [-.002,1.833]:
        for k in range(4):
            F.box(m,(-1.943+1.283*k,v,2.471),(.073,1.887,.12),'Oiled',timber)
    storelight(m,F,(-.119,.507,2.38),2.36,color,327 if i%3 else 405)
    F.box(m,(.259,1.953,2.471),(2.454,.126,.032),'Tubelight',tone('ffd79b',1.,161))
    if i in (0,1,4,6,7,8,10):
        # Keep signboard inside the existing post line, above crates and pots.
        B=here(F,((-sign if i%3 else sign)*(x-.449),-.868,1.722),-8 if sign<0 else 11)
        billboard(m,B,(0,0,0),.54,1.007,*MENU[i],i%5)
    w.freeze(m)
    if glass.count:w.freeze(glass)

