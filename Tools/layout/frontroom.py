"""One-storey commercial bays. S03/S04 for lit cases, lanterns and
overlapping signage; S05 for the projecting counters and canopy clearance.
Only the architectural context comes from site photography. The businesses,
menus, goods and fixtures are original and have no affiliation with the tenants.
"""
from pantry import *
from lettering import shops
from tableware import jug,carafe,saucer
from story import pavement
def here(F,p=(0,0,0),a=0):
    return Frame(F.at(p),F.angle+a)
def clearcase(m):
    w=m.world
    n='Pane_'+m.name
    if n in w.meshes:return w.meshes[n]
    return w.mesh(n,'Markets',origin=m.org,gi=False,shadow=False,nanite=False,cull=54.)
def stock(m,F,x,y,z,k,length=.767,depth=1.,height=1.,r=0.):
    F.place(m.world,'Grocer_'+str(k),(x,y,z),(length/.739,depth,height),r)
def banner(m,F,p,b,h,word,ink='fff5db',bg='9d2116',style=2,glowing=False,vert=False,extra=''):
    G=here(F,p)
    G.box(m,(0.,0.,0.),(b,.048,h),'Metal','5d5044',bevel=.008)
    G.box(m,(0.,-.026,0.),(b-.021,.012,h-.021),'Paper' if glowing else 'Panel',bg,omit='B')
    if vert:ht=min(.756*b,.88*h/len(word));w=ht*len(word)
    else:ht=min(.68*h,.937*b/(.1+sum(.67 if ord(ch)<128 else 1. for ch in word)));w=None
    text(m,G.pt(0,-.0338,.068*h if extra else 0.),word,ht,ink,style,F.angle,vert,w,mat='FrostPrint' if glowing else 'Newsprint')
    if extra:text(m,G.pt(0,-.0341,-.316*h),extra,.19*h,ink,2,F.angle,mat='Newsprint')
def photo(m,F,p,dim,key,umin=.014,vmin=.019,umax=.986,vmax=.981,color='ffffff'):
    G=here(F,p)
    x,z=dim[0]*.5,dim[1]*.5
    assert key in m.world.mats,key
    m.quad(G.pt(x,0,-z),G.pt(-x,0,-z),G.pt(-x,0,z),G.pt(x,0,z),key,color,front=F.front(),
        uv=((umin,vmax),(umax,vmax),(umax,vmin),(umin,vmin)))
def billboard(m,F,p,b,h,key,word,price,style=0):
    G=here(F,p)
    c,d,trim=[('f6eddb','301a13','a11c0f'),('302527','fcdfb8','ed9c38'),('f7dfae','552822','8d2514'),
              ('1c4e50','fcf1d5','ffcb5a'),('852022','feecbd','e4bd64')][style%5]
    G.box(m,(0,0,0),(b,.117,h),'Metal','595046',bevel=.015)
    G.box(m,(0,-.06,0),(b-.031,.018,h-.034),'Diffuse',tone(c,1.,209),omit='B')
    for a in [-1,1]:
        G.box(m,(a*(b*.5-.02),-.063,0),(.008,.016,h-.046),'Trace',tone('ffedcf',1.,151))
    ph=min(h*.582,b*.824)
    photo(m,G,(0.,-.0705,.013*h),(b-.077,ph),key)
    text(m,G.pt(.001,-.071,.367*h),word,min(h*.183,.91*b/len(word)),d,0,G.angle,mat='FrostPrint' if style%5 in (1,3,4) else 'Newsprint')
    G.box(m,(.15*b,-.070,-.353*h),(b*.566,.004,.16*h),'Panel',trim)
    text(m,G.pt(.15*b,-.074,-.353*h),price,min(.147*h,b*.19),c,2,G.angle,mat='Print')
    text(m,G.pt(-.281*b,-.073,-.349*h),'每份',min(.062*h,.126*b),d,1,G.angle,mat='Newsprint')
def rack(m,F,p,n=2,shelves=(0,4,2,19),angle=0.,b=.79,cool=False,height=.039):
    # Facing both partition walls prevents the empty-cavity look at grazing angles.
    w=m.world;G=here(F,p,angle);length=b*n;gap=.292 if not cool else .258
    floor=.196 if not cool else .236
    total=floor+len(shelves)*gap+.144
    depth=.382 if cool else .337
    edge='b4b8b4' if cool else '614f43';tint='acc5dc' if cool else 'e4c99f'
    lamp='b9dfff' if cool else 'ffe5b0'
    G.box(m,(0,depth*.43,total*.5),(length,.044,total),'Metal' if cool else 'Lacquer',tint,bevel=.006)
    G.box(m,(0,0.,floor*.5),(length-.022,depth,floor),'Metal' if cool else 'Beam',edge,bevel=.008)
    for dx in range(n+1):
        x=(dx-n*.5)*b
        G.box(m,(x,0,total*.5),(.044 if cool else .034,depth,total),'Enamel' if cool else 'Polished',edge,bevel=.004)
        G.box(m,(x,-depth*.51,total*.5),(.012,.017,total*.978),'Tubelight' if cool else 'Bronze',lamp)
    for a,sku in enumerate(shelves):
        z=floor+a*gap
        G.box(m,(0,0,z),(length+.015,depth+.012,.018),'Metal' if cool else 'Lacquer',edge,bevel=.004)
        G.box(m,(0,-depth*.5-.015,z),(length,.02,.038),'DeliTub','54698b' if cool else 'a8150a')
        if a in (0,2,len(shelves)-1) or cool:
            G.box(m,(0,-depth*.5+.011,z+gap-.022),(length-.04,.024,.018),'Tubelight',tone(lamp,.994,87 if cool else 110))
        for j in range(n):
            x=(j+.5-.5*n)*b
            code=sku if j==0 else (10+((sku-10+j*2)%6) if cool else ((sku+3*j)%8 if sku<8 else (16+(sku+j-16)%4)))
            stock(m,G,x,-.029,z+.009,code,b-.054,1.,.944 if cool else 1.)
            for side in [-1,1]:
                ui=x+side*b*.211
                G.box(m,(ui,-depth*.5-.028,z),(.083,.007,.036),'Panel','ece5c8' if j%2 else 'ffe26a')
                text(m,G.pt(ui,-depth*.5-.033,z),str((a+j)%4+3)+'.00',.025,'3a1614',2,G.angle,mat='Newsprint')
    G.box(m,(0,-.024,total-.079),(length+.027,depth+.053,.177),'Metal' if cool else 'Lacquer',edge,bevel=.016)
    if cool:
        banner(m,G,(0.,-depth*.5-.062,total-.082),length-.023,.158,'冰镇饮料   清凉畅饮','e5ffff','1b5c7e',3,True)
        for j in range(n):
            x=(j+.5-.5*n)*b
            G.quad(clearcase(m),x-.473*b,x+.473*b,.239,total-.168,-depth*.5-.021,'Vitrine',tone('a2bcc6',1.,39))
            hx=x-.36*b
            for z in [.787,1.24]:
                G.box(m,(hx,-depth*.5-.047,z),(.039,.106,.033),'Enamel','bfcbd1',bevel=.008)
            G.tube(m,(hx,-depth*.5-.091,.786),(hx,-depth*.5-.091,1.24),.016,'Metal','d4d5cd',14)
            for a in range(4):
                G.box(m,(x,-depth*.5-.003,.048+a*.037),(.66*b,.016,.014),'Matte','202525',omit='B')
        if n==1:
            for side in [-1,1]:
                H=here(G,(side*(length*.5+.009),0,0.),90*side)
                label(m,H,(0,-.001,1.17),depth*.88,.863,25 if side==-1 else 31)
                for level in range(7):
                    H.box(m,(0,-.002,.115+level*.028),(depth*.78,.013,.014),'Matte','4b5557',bevel=.003)
                H.box(m,(0,-.003,.578),(.222,.013,.189),'Enamel','fff6d4')
                H.box(m,(0,-.015,.608),(.201,.013,.027),'Enamel','d43925')
                for i in range(4):
                    H.box(m,(-.02 if i==3 else 0,-.014,.571-.021*i),(.124 if i==3 else .169,.008,.009),'Matte','544c42')
        if n>=1:
            w.light(G.pt(.012,-.38,1.63),'d5eeff',81*n,2.384,G.pt(0,-.15,.551),source=.047,type='rect',size=[.61*n,.047],group='Kitchen',shadow=True)
    else:
        G.box(m,(0,-depth*.5-.02,total-.169),(length-.09,.018,.012),'Tubelight',tone(lamp,1.,163))
    w.collide(G.pt(0,0,total*.5),(length+.02,depth+.026,total),G.angle)
    return total
def ledge(m,F,p,b,d,h,colr='c7956e',mat='Lacquer',slats=True):
    G=here(F,p)
    G.box(m,(0,.021,h*.497),(b-.04,d-.065,h-.018),mat,colr,bevel=.012)
    G.box(m,(0,0,h-.033),(b,d,.066),'Polished' if mat!='Metal' else 'Metal','efddbe',bevel=.009)
    G.box(m,(0,-d*.5+.036,.065),(b-.038,.05,.128),'WeatherSteel','665344',bevel=.006)
    if slats:
        n=round((b-.06)/.053)
        for j in range(n):
            x=((j+.5)/n-.5)*(b-.062)
            G.box(m,(x,-d*.5+.029,h*.5+.017),(.036,.044,h-.188),'Oiled',tone(colr,.895+.114*sin(j*3.87)),omit='BTD')
    G.box(m,(0,-d*.5+.006,h-.098),(b-.075,.029,.035),'Trace',tone('ffd589',1.,147))
    m.world.collide(G.pt(0,0,h*.5),(b-.036,d-.034,h),G.angle)
def storelight(m,F,p,width,c='ffdfad',power=371,bl=0):
    G=here(F,p)
    G.box(m,(0,0,.036),(width+.089,.286,.083),'Metal','564640',bevel=.014)
    for s in [-1,1]:
        G.tube(m,(-width*.5,s*.065,0),(width*.5,s*.065,0),.022,'Lamps',tone(c,1.,179),14)
        G.box(m,(s*.5*width,0,-.006),(.038,.254,.072),'Metal','978d7e',bevel=.009)
        G.tube(m,(s*.452*width,0,.063),(s*.452*width,0,.56),.0062,'Matte','251b13',7)
    m.world.light(G.pt(0,-.016,-.083),c,power,4.08,G.pt(0,.11+bl,-1.891),source=.082,type='rect',size=[width-.038,.191],group='Retail',shadow=True)


def cornerposts(m,F,width,top=3.039):
    for sign in [-1,1]:
        x=sign*(width/2-.36)
        F.box(m,(x,-.077,top*.496),(.112,.262,top-.014),'Oiled','b28a65',bevel=.008)
        F.tube(m,(x,-.256,.074),(x,-.256,top-.03),.018,'Metal','686659',12)
        for j in [0,1,2,3]:
            F.box(m,(x,-.208,.32+j*.74),(.068,.161,.022),'Metal','94836a',bevel=.002)
        # Rolled security shutters in deep tracks above the lights.
        F.box(m,(x+.087*sign,-.067,1.502),(.054,.194,2.981),'Oxide','a99885')
    for a in range(5):
        F.box(m,(0,-.103,top-.145+a*.053),(width-.64,.045,.046),'WeatherSteel','ada288',bevel=.008)
    for a in range(8):
        z=3.31+a*.106
        F.box(m,(0,.081,z),(width-.4,.16,.086),'Oiled','9b7957',bevel=.005)
def oven(m,G):
    G.box(m,(0,0,1.028),(1.284,.836,2.057),'Metal','807d75',bevel=.029)
    for i in range(3):
        z=.417+i*.566
        G.box(m,(0,-.422,z),(1.22,.06,.526),'Metal','cec0af',bevel=.013)
        G.box(m,(-.076,-.461,z),(.924,.056,.383),'Enamel','231c17',bevel=.037)
        G.box(m,(-.076,-.494,z),(.839,.011,.237),'Glass','3b241c',omit='B')
        for k in range(3):
            G.box(m,(-.076,-.503,z-.1+.095*k),(.796,.011,.008),'Trace',tone('ff973d',1.,32+28*i))
        G.tube(m,(-.469,-.552,z+.127),(.318,-.552,z+.127),.02,'Metal','cfc1b8',14)
        for x in [-.445,.291]:
            G.box(m,(x,-.518,z+.129),(.029,.084,.033),'Metal','79756c',bevel=.004)
        for u in [-1,1]:
            G.tube(m,(.488,-.447,z+.107*u),(.488,-.502,z+.107*u),.056,'Enamel','392822',16)
        G.box(m,(.494,-.459,z),(.14,.019,.079),'Matte','181817')
        text(m,G.pt(.49,-.471,z),['159','175','180'][i],.061,'ff310c',3,G.angle,mat='FrostPrint')
    G.box(m,(0,-.424,1.948),(1.237,.042,.176),'Enamel','d6d2c7')
    for j in range(26):
        G.box(m,((j-12.5)*.043,-.451,1.945),(.02,.016,.118),'Matte','241d19',omit='B')
    m.world.collide(G.pt(0,0,1.076),(1.278,.88,2.14),G.angle)
def pastry(w,K,F,m):
    forms(w,F)
    # Glass bakery case. Warm trays on three staggered levels with individual price tickets.
    ledge(m,F,(1.342,.015,0),1.865,.816,.762)
    G=here(F,(1.342,.015,.762));gm=clearcase(m)
    for sign in [-1,1]:
        for side in [-1,1]:
            G.box(m,(sign*.905,.349*side,.382),(.031,.034,.764),'Metal','c2a376',bevel=.006)
        side=here(G,(.91*sign,0,.381),sign*90)
        side.quad(gm,-.36,.36,-.375,.369,0.,'Vitrine',tone('acc3bb',1.,30))
    for tier in range(3):
        z=.021+tier*.245
        G.box(m,(0,.018,z),(1.792,.715,.026),'Metal','c3b096',bevel=.005)
        G.box(m,(0,-.345,z),(1.819,.048,.042),'Metal','e5ce9a',bevel=.005)
        G.box(m,(0,-.323,z+.218),(1.752,.038,.021),'Tubelight',tone('ffdfae',1.,187))
        for k in range(4):
            x=(k-1.5)*.437
            for t in range(2):G.place(w,'DimSum'+str((k+tier+(t==1 and k==2))%3),(x,-.136+.309*t,z+.014))
            G.box(m,(x,-.3,z+.05),(.216,.017,.087),'Panel','f0dab7',bevel=.003)
            text(m,G.pt(x,-.313,z+.055),['椒盐酥','芝麻酥','红糖饼','糯米团'][(k+tier)%4]+str(4+(k%2)),.055,'62271a',2,G.angle,mat='Newsprint')
    G.quad(gm,-.887,.887,.014,.724,-.364,'Vitrine',tone('bed2cb',1.,38))
    G.box(m,(0,.003,.744),(1.869,.761,.052),'Metal','c4af8d',bevel=.014)
    G.tube(m,(-.899,-.367,.704),(.899,-.367,.704),.015,'Metal','e9cc9c',13)
    w.collide(G.pt(0,0,.377),(1.803,.699,.748),G.angle)
    w.light(G.pt(.008,-.024,.637),'ffcd85',51,1.48,G.pt(0,-.143,.13),type='rect',size=[1.59,.132],group='Kitchen')
    banner(m,G,(0.,-.406,-.32),1.472,.345,'手作糕点   趁热吃','592617','f6dab3',0,False)
    # Side wall and pass, keeping the centre route and busy server point clear.
    rack(m,F,(-2.174,1.831,.0),3,(2,6,19,7,2,6),90.,.764)
    rack(m,F,(2.147,2.589,.0),2,(3,7,2,19,2),-90.,.725)
    G=here(F,(-1.36,.076,.001))
    ledge(m,G,(0,0,0),1.696,.657,.893,'c68746')
    for t in range(2):
        stock(m,G,-.363,-.087+.233*t,.893,19,.768)
        stock(m,G,.395,-.087+.233*t,.893,6,.707)
    banner(m,G,(0,-.336,.413),1.263,.444,'今日现烤','fff1c9','983d17',1,True)
    oven(m,here(F,(1.263,3.478,0)))
    ledge(m,F,(-.994,3.596,.0),2.756,.623,.881,'92725b')
    for j in [-1,0,1]:
        stock(m,F,-1.043+j*.784,3.52,.881,[2,19,6][j+1])
    for i,key in enumerate(['MCake04','MCake07','MCake05']):
        billboard(m,F,(-1.908+i*.98,3.855,1.952),.955,1.245,key,['红糖饼','手工月饼','四季酥'][i],['6元','8元','9元'][i],i)
    rail=here(F,(-2.329,.215,1.723),90)
    billboard(m,rail,(0,0,0),.798,1.21,'MCake04','红糖饼','6元',1)
    banner(m,F,(0.,-.174,2.606),3.98,.43,'糕点出炉   香酥趁热   每日现烤','673419','ffd990',1,True)
    storelight(m,F,(1.283,-.406,2.37),1.58,'ffd394',341)
    storelight(m,F,(-1.337,.12,2.407),1.425,'ffe4b6',234)
    K.local(F,'box',(1.535,1.036,.006),14,.811,True)
    w.cams.extend([dict(id='Pastry',loc=F.pt(.434,-2.015,1.64),aim=F.pt(.824,.537,1.36),hfov=73.),
                   dict(id='Trays',loc=F.pt(.431,-.947,1.346),aim=F.pt(1.071,-.228,1.129),hfov=55.)])


def cashier(m,F,p,ink='c92412'):
    G=here(F,p,7)
    G.box(m,(0,0,.033),(.337,.219,.061),'Enamel','302b26',bevel=.014)
    for x in [-.128,.129]:
        G.box(m,(x,0,.156),(.037,.056,.225),'Metal','494b4a',bevel=.006)
    G.box(m,(0,-.012,.219),(.427,.042,.25),'Matte','372f28',bevel=.012)
    G.box(m,(0,-.038,.219),(.385,.01,.196),'Glass','202326',omit='B')
    text(m,G.pt(0,-.044,.244),'欢迎光临',.071,'b3d0b1',2,G.angle,mat='FrostPrint')
    text(m,G.pt(-.079,-.044,.158),'0.00',.036,'dbfeff',2,G.angle,mat='FrostPrint')
    G.box(m,(.271,.063,.078),(.12,.14,.156),'Enamel','ccae8e',bevel=.008)
    for k in range(4):
        G.box(m,(.272+.002*k,.051+k*.016,.146),(.099,.001,.14+k*.016),'Silk','fff6e3')
def grocery(w,K,F,m):
    rack(m,F,(-2.146,1.69,.0),3,(1,5,7,3,2,4),90)
    rack(m,F,(2.161,1.743,.0),3,(19,3,7,0,5,18),-90)
    rack(m,F,(-1.251,3.653,.0),2,(11,12,13,14,15,10),cool=True)
    rack(m,F,(.839,3.68,.0),3,(17,18,0,5,4,16,3))
    # Cold drinks beside a fruit seller. Leave a little more than a metre
    # free from the centre stile into the interior.
    rack(m,F,(1.778,.024,0.),1,(10,14,12,13,11,15),0,.914,True)
    G=here(F,(.883,.086,0.))
    ledge(m,G,(0.,0.,0.),.8,.636,.855,'71796c','Metal',False)
    cashier(m,G,(-.023,0.,.86))
    G.box(m,(-.049,.193,.879),(.301,.154,.029),'Matte','2b3035',bevel=.005)
    for x in range(9):
        for y in range(4):G.box(m,(-.17+.029*x,.145+.032*y,.897),(.0247,.026,.009),'Enamel','bcdfc7' if x==8 else '504c45',bevel=.0015)
    G.box(m,(-.051,.017,1.079),(.345,.039,.195),'Glass','478aa4',bevel=.006)
    banner(m,G,(0.,-.339,.454),.658,.331,'收银处','fff2c5','b72418',2,True)
    G=here(F,(-1.344,.099,0.))
    ledge(m,G,(0.,0.,0.),1.717,.58,.798,'c08049')
    for j in range(2):
        stock(m,G,-.424+.811*j,-.112,.801,[0,18][j],.786,.941,1.)
        stock(m,G,-.424+.811*j,.109,.801,[4,1][j],.749,1.,1.314)
    banner(m,G,(0,-.313,.442),1.616,.406,'山城滋味  随手礼','f6de88','a02e24',0,True)
    # Old porcelain relief on the projecting flank and illustrated local spice sign.
    billboard(m,here(F,(-2.208,.278,1.703),87),(0,0,0),.792,1.369,'MOil04','山城红油','12元',4)
    billboard(m,F,(-1.486,3.741,2.76),1.263,.992,'MTea08','茉莉花茶','15元',3)
    banner(m,F,(.714,3.771,2.961),2.475,.405,'本地特产   手信礼盒','faeac9','4e2a23',0,True)
    # Suspended red price cards are lit with the adjacent tube.
    for i,(word,cost,shade) in enumerate([('火锅底料','18元','a61b0a'),('香辣豆干','5元','b12c14'),('红油辣子','12元','872110'),('山城特产','有礼盒','1f5143')]):
        G=here(F,(-1.633+.73*i,-.118+.053*sin(6.81*i),2.047+sin(i*2.47)*.058),(-4.,7.,1.,-9.)[i])
        for x in [-.197,.197]:
            G.tube(m,(x,0,.186),(x,.008,.722),.0026,'Matte','474337',6)
        banner(m,G,(0,0,0),.646,.455,word,'ffe5af',shade,2,False,False,cost)
    for j in range(2):
        banner(m,F,((-1 if j else 1)*1.098,-.212,2.623),2.117,.349,
            ('冷饮   豆奶   酸梅汤','火锅底料   小面调料')[j],('e3f5fc','fff7d7')[j],('234c66','a6281a')[j],2,True)
    storelight(m,F,(.8,-.191,2.313),.823,'d7f3ff',186,-.028)
    storelight(m,F,(-1.221,-.431,2.375),1.754,'fff1d9',258)
    storelight(m,F,(.241,2.36,2.832),2.675,'e8fafc',385,-.502)
    w.cams.extend([dict(id='Store',loc=F.pt(-.159,-2.684,1.712),aim=F.pt(.116,.912,1.303),hfov=75.),
                   dict(id='Fridge',loc=F.pt(.018,-.794,1.331),aim=F.pt(1.345,-.14,1.288),hfov=63.),
                   dict(id='Spices',loc=F.pt(-.164,.709,1.751),aim=F.pt(-2.141,2.312,1.313),hfov=68.3)])
def chow(m,F,p,r=.126):
    # Black earthenware noodle bowl. Overlapping strands, sauce and chopped greens.
    G=here(F,p);rg=random.Random(712)
    bowl(m,p=G.o,r=r,h=.093,ink='354051',sauce=False)
    G.tube(m,(0,0,.066),(0,0,.077),r*.891,'Enamel','89331a',32)
    for k in range(37):
        chain=[];t0=rg.uniform(0,pi*2);plus=rg.uniform(-.027,.027);q=rg.uniform(.025,r*.68)
        for j in range(16):
            yaw=t0+j*.363
            d=q+.004*sin(k+.622*j)
            chain.append((d*cos(yaw)+plus*.764,d*sin(yaw)+.006*sin(k),.079+.014*(.84-q/r)+.004*sin(j*.93+k*1.47)))
        for a,b in zip(chain,chain[1:]):
            G.tube(m,a,b,.00171,'Matte','e8b96a',5,caps=False)
    for j in range(130):
        d=rg.uniform(.002,.077);a=j*2.39996
        x=d*cos(a);y=d*sin(a)
        q=G.pt(x,y,.083+.016*(1.-d/r)+.004*sin(j))
        if j%4:m.box(q,(.009,.006,.007),'Matte',rg.choice(['387620','7f9b29','eaca6e','955327','a66a38','6f3a1b']),rot=rg.random()*180)
        else:m.orb(q,(.0068,.0057,.0054),'Enamel','a4441b' if j%3 else 'dda44c',7,4)
    for x in (-1,1):G.tube(m,(.047+.011*x,.043,.096),(.108+.013*x,.197,.202),.00284,'Lacquer','f7cb84',9,.0047)
def mobile_line(m,F,k):
    G=here(F,(0,.02,.923))
    for j in range(3):
        x=-.478+j*.233
        roller(m,G.pt(x,-.11,0),.105,.119,[(0,.076),(.016,.864),(.074,.95),(.91,.993),(.923,1.06),(.969,1.06),(1.,.943)],'Metal','a18e79',24)
        G.tube(m,(x,-.11,.096),(x,-.11,.112),.099,'Enamel',('a52913','87611a','322219')[j],23)
        r=random.Random(133+j)
        for i in range(30):
            h=.074*sqrt(r.random());y=i*2.4
            m.orb(G.pt(x+h*cos(y),-.107+h*sin(y),.113),(.005,.0024,.002),'Matte',('d46422','e0ac49','976955')[j],5,4)
        G.tube(m,(x,-.101,.112),(x+.06,-.04,.272),.0041,'Metal','d9d9ce',9,.0072)
    for i in range(7):
        bowl(m,G.pt(.332,.111,.018*i),.093,.067,'496573',False)
    if k:chow(m,G,(.586,-.078,.002))
    G.place(m.world,'Chili_Vinegar',(-.316,.234,0),.692,88)
def passwall(m,F):
    # Ivory crackle glaze, vent pipes, porcelain splashback, cooking tools.
    F.box(m,(0.,3.788,1.626),(4.404,.047,1.487),'Concrete','7b735f')
    for i in range(18):
        for j in range(10):
            x=(i-8.5)*.241
            col=['c6c8b3','cfceba','c5c6b4','d7d5c1','d8d4b9'][(5*i*j+i+3*j*j)%5] if j!=6 else '68877b'
            F.box(m,(x,3.757,1.015+j*.142),(.237,.019,.139),'Enamel',col,bevel=.004)
    for x in (-2.077,2.046,-.423):
        F.tube(m,(x,3.697,.95),(x,3.697,2.361),.018,'Metal','898577',16)
        for z in (1.116,1.253,1.97,2.15):
            F.tube(m,(x,3.697,z),(x,3.697,z+.052),.024,'Bronze','97724e',12)
            F.box(m,(x,3.729,z+.022),(.094,.043,.026),'Enamel','51423b',bevel=.005)
        F.tube(m,(x,3.589,1.141),(x,3.697,1.141),.017,'Metal','a79874')
        F.tube(m,(x-.072,3.567,1.141),(x+.068,3.567,1.141),.012,'Metal','a51512')
    F.tube(m,(-1.988,3.54,2.183),(1.99,3.54,2.183),.013,'Metal','817b73',18)
    for i in range(6):
        x=-1.917+.77*i
        F.tube(m,(x,3.54,2.183),(x,3.753,2.183),.022,'Metal','a89b89',14)
    for j,x in enumerate([-.941,-.672,-.526,-.142,.307,.737,1.024,1.171]):
        z=1.741+.024*(j%4)
        G=here(F,(x,3.543,z),j*23%37-20)
        G.tube(m,(0,0,2.159-z),(0,0,.282),.018,'Lacquer','8a5732' if j%3 else '353232',12)
        G.tube(m,(0,0,.291),(0,0,2.14-z),.01,'Metal','b2a383',10)
        G.tube(m,(0,0,.02),(0,0,.303),.01,'Metal','c9bfad',12)
        for u,v in [((0,-.028,2.154-z),(0,-.021,2.21-z)),((0,-.021,2.21-z),(0,.023,2.21-z)),((0,.023,2.21-z),(0,.017,2.16-z)),((0,0,2.155-z),(0,-.028,2.154-z))]:
            G.tube(m,u,v,.005,'Metal','c8c1ad',8)
        if j%4 in [0,3] or j==5:
            r=.173 if j==0 else .199 if j==3 else .091 if j!=5 else .133
            c='534941' if j==0 or j==5 else '28292c' if j==3 else 'b8b7ad'
            G.tube(m,(0.,.033,0.),(0.,.018,0.),r,'Metal',c,36,r*.969)
            G.tube(m,(0.,.018,0.),(0.,-.055,0.),r*.969,'Metal',c,36,r*.62)
            G.tube(m,(0.,-.055,0.),(0.,-.064,0.),r*.536,'Metal','625f59',36,r*.492)
        else:
            G.box(m,(0.,0.,-.043),(.081,.019,.116),'Metal','b0ac97',bevel=.008)
            for k in range(4):G.box(m,((k-1.5)*.015,-.013,-.056),(.006,.004,.059),'Matte','403d38',bevel=.002)
    # Shallow shelf for the chef, notes, order dockets and two condiment jars.
    F.box(m,(-1.522,3.584,1.531),(.877,.32,.035),'Metal','b5ac9d',bevel=.009)
    for j in range(6):
        G=here(F,(-1.855+j*.132,3.549,1.549))
        if j%3==1:carafe(m,G.o,'394832','陈醋',G.angle)
        else:
            G.tube(m,(0.,0.,0.),(0.,0.,.134),.057,'Enamel','982b12' if j%2 else 'd7b536',18)
            G.tube(m,(0.,0.,.129),(0.,0.,.168),.052,'Matte','491110',18)
            G.box(m,(0,-.056,.06),(.075,.006,.082),'Panel','f2ddab')
            G.box(m,(0,-.062,.077),(.061,.006,.013),'Enamel','b32513')
    for i in range(5):
        H=here(F,(1.409+i*.126,3.721,1.533+i%2*.061),6-i*4)
        H.box(m,(0,0,0),(.111,.008,.181),'Panel','eedbb0' if i%2 else 'fae9de')
        for j in range(5):
            H.box(m,(-.009,-.005,.032-j*.02),(.064+.017*(j%2),.003,.005 if j else .012),'Panel','a6251f' if j==0 else '696158')
        H.box(m,(0,-.004,.066),(.051,.015,.029),'Matte','834823',bevel=.006)

def noodle(w,K,F,m):
    passwall(m,F)
    G=here(F,(-1.324,-.061,0.))
    ledge(m,G,(0,0,0),1.711,.814,.925,'a96124')
    mobile_line(m,G,True)
    banner(m,G,(0,-.417,.443),1.464,.523,'重庆小面','fff0da','832013',0,True,False,'豌杂   干溜   红汤')
    G=here(F,(1.387,.008,0))
    ledge(m,G,(0,0,0),1.71,.807,.892,'927b5d','Metal',False)
    # Stainless steel boiling vats and a steam basket.
    for i in [0,1]:
        x=-.412+i*.767
        a=here(G,(x,.0,.905))
        roller(m,a.o,.263,.338,[(0.,.02),(.0,.943),(.19,.974),(.868,.963),(.872,1.01),(.927,1.033),(.972,.996),(.964,.954),(.747,.94)],'Anodised','938e85',96)
        a.tube(m,(0,0,.243),(0,0,.298),.247,'RollingBroth' if i==0 else 'Enamel','863819' if i==0 else '774325',112)
        for s in [-1,1]:
            a.tube(m,(s*.252,0,.299),(s*.316,0,.299),.024,'Enamel','342c28',9)
        if i==1:
            for j in range(3):
                roller(m,a.pt(0,0,.328+.105*j),.254,.106,[(0,.962),(.041,1),(.895,1),(.934,.962),(1,.978)],'Rattan','f3ce87',32)
            a.tube(m,(0,0,.631),(0,0,.656),.243,'Rattan','c68a51',32)
            a.box(m,(0,0,.676),(.121,.037,.041),'Lacquer','cf9150',bevel=.004)
        else:
            skimmer(w,a)
            from boil import nozzle_garnish
            nozzle_garnish(m,a)
            for j in range(4):
                a.tube(m,(.204,-.137+j*.079,.242),(.223,-.137+j*.079,.249),.008,'Metal','6f675c',9)
            rng=random.Random(1021)
            for j in range(28):
                ang=j*2.4
                r=rng.uniform(.16,.233)
                m.orb(a.pt(cos(ang)*r,sin(ang)*r,.298),(rng.uniform(.006,.02),.008,.006),'ChilliSkin',rng.choice(['7d1d0a','769339','c4913d']),12,7)
            for j in range(19):
                # Ginger, scallion and star anise. The centre is cleared for the strainer.
                b=rng.random()*2*pi
                d=rng.uniform(.136,.218)
                p=a.pt(cos(b)*d,sin(b)*d,.297)
                if j%4==0:
                    for petal in range(8):
                        h=petal*pi/4
                        m.tube(p,add(p,(.014*cos(h),.014*sin(h),.006)),.0052,'ChilliSkin','431c0d',12,.0013)
                else:
                    m.tube(p,add(p,(.019*cos(1.7*j),.019*sin(1.7*j),.004)),.0039,'Enamel','628628' if j%3 else 'd59c49',8)
        w.vfx.append(dict(type='steam',p=list(a.pt(0.,0.,.357 if i==0 else .694)),scale=1.06 if i==0 else .732))
    billboard(m,G,(.02,-.429,.439),1.294,.754,'MSpice01','加蛋小面','12元',0)
    mobile=here(F,(-2.284,1.297,1.415),90)
    billboard(m,mobile,(0.,0.,0.),1.269,1.712,'MSpice18','麻辣小面','8元',2)
    billboard(m,here(F,(2.298,1.255,1.458),-90),(0.,0.,0.),1.219,1.677,'MSpice20','香浓豌杂','12元',4)
    # Steel pass, canopy and flues. Removable rim and grease baffle slats.
    ledge(m,F,(0,3.413,.003),4.334,.716,.936,'8f8982','Metal',False)
    for j in range(4):
        G=here(F,((j-1.5)*1.068,3.366,.943))
        if j<=1:
            for t in range(11):bowl(m,G.pt(-.201,.121,.019*t),.123,.082,'444474',False)
            K.local(G,'cook',(.166,0,0),67,.82)
        else:
            a=G.pt(.052,0.,.0)
            jug(m,a);carafe(m,G.pt(-.261,0,0),'193b28','陈醋',F.angle)
            K.local(G,'urn',(.317,.093,0),70,.44)
    F.box(m,(0.,3.191,2.546),(4.325,1.062,.397),'Metal','84898c',bevel=.048)
    for j in range(48):
        F.box(m,((j-23.5)*.084,2.653,2.529),(.054,.038,.277),'Matte','292628',bevel=.007)
    for x in [-1.37,1.32]:
        F.box(m,(x,3.339,3.428),(.511,.608,1.423),'Metal','737577',bevel=.033)
        F.box(m,(x,3.37,3.057),(.541,.643,.07),'Metal','acaba7')
        storelight(m,F,(x,2.792,2.274),1.006,'ffefdf',173)
    for i,key in enumerate(['MSpice01','MSpice18','MSpice20','MSoup03']):
        x=(i-1.5)*.968
        billboard(m,F,(x,.103,2.495),.96,.826,key,['煎蛋面','红汤小面','杂酱面','彩色汤圆'][i],['12元','8元','10元','6元'][i],2+(i%2)*2)
    storelight(m,F,(1.377,-.253,2.029),1.618,'fff1d7',261)
    storelight(m,F,(-1.306,-.187,2.028),1.619,'ffdebc',224)
    w.cams+= [dict(id='Noodle',loc=F.pt(-.336,-1.523,1.551),aim=F.pt(-.04,.368,1.34),hfov=88.),
               dict(id='Bowl',loc=F.pt(-.322,-.584,1.29),aim=F.pt(-.721,-.114,1.023),hfov=61.)]


def for_sale(w,K,F,m,i,S):
    # More compact shop fronts away from the hero shops. Merchandise is
    # flush to an existing half-door, and never covers a full-width path.
    l=S['length'];depth=S['depth'];edge=.5*l
    preset={1:('MHot01','小火锅','48元'),2:('MTea08','茉莉香茶','15元'),
        3:('MCake05','手作酥饼','9元'),4:('MSoup03','酒酿汤圆','6元'),
        5:('MHot02','牛油火锅','58元'),6:('MOil04','香辣红油','15元'),
        8:('MSoup03','彩色汤圆','7元'),9:('MSpice18','麻辣小面','8元'),
        10:('MOil07','红油辣子','16元'),13:('MHot01','双人小锅','58元'),
        14:('MSoup03','汤圆','6元'),15:('MSpice01','煎蛋小面','12元'),
        18:('MTea08','夏日花茶','13元'),23:('MSpice20','豌杂面','12元'),
        24:('MHot02','鲜毛肚锅','68元'),27:('MCake04','糯米饼','6元'),
        28:('MHot01','双人餐','58元'),29:('MSpice01','煎蛋面','12元'),
        30:('MSpice20','豌杂面','12元')}
    if i in preset:
        side=1 if i in (2,4,9,10,15,24,29) else -1 if i%2 else 1
        B=here(F,(side*(edge-.206),-.234,1.67),side*-16)
        billboard(m,B,(0.,0.,0.),min(.708,.14*l),1.217,*preset[i],i%5)
        if depth>1.61:
            side=-1 if i in (9,24) else 1
            G=here(F,((edge-.144)*side,.521,1.71),-90.*side)
            billboard(m,G,(0,0,0),.776,1.03,*preset[i],(i+3)%5)
    if i in (2,3,4,6,15,16,25,29):
        side=1 if i in (3,15,25) else -1
        x=side*(edge-1.117)
        # Existing benches are retained and the shelves occupy the sill.
        stock(m,F,x,.161,.723,{2:7,3:19,4:15,6:5,15:13,16:16,25:16,29:1}[i],min(.904,l*.19))
        F.box(m,(x,.092,.691),(.993,.29,.052),'Lacquer','c68858',bevel=.004)
        F.box(m,(x,.036,.552),(.893,.116,.261),'Beam','b68e67')
    if i in (1,5,7,8,11,12,13,14,17,18,23,26,27,28,30,31):
        x=(1 if i%3 else -1)*(edge-.972)
        if i in (11,13,18):
            rack(m,F,(x,-.332,.005),1,(15,12,11,14,10),0,.847,True)
        else:
            code={7:16,17:16,31:17,26:16,12:16,23:5,30:18,27:19,28:0,5:4,14:7,8:18,1:4}[i]
            G=here(F,(x,-.396,.004))
            ledge(m,G,(0.,0.,0.),1.282,.489,.865,'af754c')
            stock(m,G,0.,.057,.866,code,1.01,1.13,1.11)
            stock(m,G,.0,-.136,.868,code if code>3 else 4,.936,.73,.762)
            banner(m,G,(.0,-.263,.452),1.073,.387,shops[S['id']][1],'fff0ba','76221c' if i%2 else '1a3a3a',1,True)
    if i in (2,3,4,5,6,8,9,10,12,13,15,16,17,18,23,24,25,28,29,30):
        G=here(F,(0.,-.374,2.39 if i in [9,10,15,16] else 2.469))
        word=shops[S['id']][1]
        c,d=[('faf2e8','6d0804'),('e5ffff','124346'),('fbdb86','411d14'),('731907','ffe2a4'),('ffffff','751b11')][i%5]
        banner(m,G,(0.,0.,0.),min(2.102,l*.476),.357,word,c,d,i%4,True)
        for sign in [-1,1]:
            G.tube(m,(sign*.621,0,.142),(sign*.621,.0,.531),.009,'Metal','86644b',6)
def emporium(w,K):
    shelfset(w)
    for i,S in enumerate(w.play['stores']):
        if S['entrance'] or i==0:continue
        F=Frame(S['p'],S['angle'])
        custom=i in [20,21,22]
        m=w.mesh('Trade_%02d'%i,'Markets',origin=F.pt(0,1.,1.5),cull=219. if custom else 158.,gi=custom)
        if custom:
            cornerposts(m,F,S['length'])
            (pastry,grocery,noodle)[i-20](w,K,F,m)
            if 'pedestrians' in w.play:
                model,x,y,a,chat=[(31,.96,.93,-93,0),(12,.852,.697,-90,0),(30,1.119,.741,-92,1)][i-20]
                w.play['pedestrians'].append(dict(model=model,p=list(F.pt(x,y,.008)),yaw=a+F.angle,streetRole=6+i-20,workbench=F.o,woman=chat==0,chat=14+i-20,scale=.991,name=['酥铺师傅','百货店员', '杨师傅'][i-20]))
        else:for_sale(w,K,F,m,i,S)
        if m.count:w.freeze(m)
    w.cams.extend([dict(id='Scoop',loc=[118.882,.431,1.989],aim=[120.093,2.03,1.702],hfov=48.),dict(id='Counter',loc=[113.697,.178,1.971],aim=[114.774,2.161,1.618],hfov=49.),dict(id='Wrap',loc=[108.814,1.942,1.816],aim=[109.774,2.225,1.641],hfov=65.5)])
    w.cams.extend([dict(id='Skim',loc=[118.687,1.147,1.962],aim=[120.118,2.074,1.792],hfov=47.),
                   dict(id='Skim2',loc=[119.25,2.43,1.893],aim=[120.139,1.987,1.758],hfov=61.2),
                   dict(id='Counter2',loc=[113.637,1.638,1.79],aim=[114.783,2.129,1.533],hfov=58.1)])
    print('Stocked',len(w.play['stores']),'bays,',len(w.groups),'assemblies',flush=True)
if __name__=='__main__':
    from markets import markets
    from siteprops import Kit
    from facades import make_joinery,block,detail_materials,BLOCKS
    from lettering import letters
    w=World('Parade')
    detail_materials(w);make_joinery(w)
    old=json.loads((stage/'hyc'/'manifest.json').read_bytes())
    w.play['stores']=old['play']['stores'][:20]
    w.play['interiors']=[];w.play['counters']=[]
    block(w,next(b for b in BLOCKS if b[0]=='F12'))
    K=Kit(w);markets(w,K);letters.save('StreetText')
    for c in old['cameras']:
        if c['id'] in ['Street','Stall']:w.cams.append(c)
    w.cams+=[dict(id='Start',loc=[108.49369,-3.755,2.25721],aim=[113.42,-1.351,1.486],hfov=63.)]
    w.mats['Vitrine'].update(rough=.08)
    for k in list(w.groups):
        if k.startswith('Pane_'):w.groups[k]['instances'].clear()
    w.mats['Print']['base']=w.mats['Signs']['base']=w.mats['FrostPrint']['base']=w.mats['Newsprint']['base']='Assets/Derived/StreetText.png'
    w.save()


def skimmer(w,F):
    m=w.mesh('WireSkimmer','Markets',auto=False,tag='Move_Skimmer',gi=False,cull=58.,nanite=False)
    # Pivot at the rim centre. The hand slides onto the stained beech section.
    def pt(a,r,z):return (cos(a)*r,sin(a)*r,z)
    for s in range(25):
        a=2*pi*s/24
        for j in range(4):
            r=.095*(j+.01)/4.02;q=.095*(j+1.01)/4.02
            z=-.072+.074*(r/.095)**2.34;t=-.072+.074*(q/.095)**2.34
            m.tube(pt(a,r,z),pt(a,q,t),.0011,'Metal','afb0a9',5,caps=False)
    for i in range(1,8):
        r=.095*i/7;z=-.072+.074*(r/.095)**2.34
        for j in range(24):
            m.tube(pt(pi*j/12,r,z),pt(pi*(j+1)/12,r,z),.0014 if i<7 else .004,'Metal','c2bab1',6,caps=False)
    def shaft(t):return (0.,.087+.345*t,.211*t-.008)
    m.tube(shaft(-.024),shaft(.498),.009,'Metal','888881',13,.012)
    m.tube(shaft(.421),shaft(1.026),.016,'Lacquer','b26e34',16,.019)
    for k in [.422,.479,.931,.952,1.01]:
        m.tube(shaft(k),shaft(k+.018),.0198,'Metal','d79758',16)
    R=random.Random(184)
    for n in range(25):
        a=R.uniform(-.01,6.29)
        def curve(u):
            r=R0+.0086*sin(2*pi*u+.6*n)
            return (cos(a+u*3.93)*r,.877*sin(a+u*3.93)*r,-.026+.00137*n+.011*sin(4.07*u+3.17*n))
        R0=R.uniform(.012,.068)
        for j in range(9):
            m.tube(curve(j/9),curve((j+1)/9),.0029,'Matte',tone('e3be74',R.uniform(.88,1.11)),6,caps=False)
    w.place(m,F.pt(0,.082,.319),F.angle)
    w.freeze(m)

def forms(w,F):
    m=w.mesh('BakeryWrap','Markets',auto=False,tag='Move_Packet',gi=False,cull=41.,nanite=False)
    m.box((0,0,0),(.184,.11,.153),'Matte','d7b27e',bevel=.009)
    for sgn in [-1.,1.]:
        m.tri((sgn*.069,-.053,.077),(sgn*.088,.049,.077),(sgn*.094,0,.125),'Matte','deb77d',front=(sgn,0,0))
        for k,q in [(-1.,0.),(1.,.103)]:
            m.quad((-.088,.053*k,.074),(.088,.053*k,.074),(.094,.005*k,.127),(-.094,.005*k,.127),'Matte','d3ac73',front=(0,k,.1))
    m.box((0,0,.122),(.198,.018,.025),'Matte','c89b57',bevel=.003)
    m.box((0.,-.054,.0),(.057,.004,.143),'Matte','99281d',bevel=.001)
    text(m,(0.,-.057,.0),'山城酥',.038,'fae5be',1,0,mat='Newsprint',vertical=True)
    for j in [-1,1]:
        m.tube((j*.064,-.011,.115),(j*.064,-.011,.126),.0025,'Metal','c4b9a8',8)
    w.place(m,F.pt(.769,.413,1.149),F.angle)
    w.freeze(m)

