"""Visible return of U02 faces the bridge. Register to the crop of N08
(3140,500)–(4334,1542), N09 and D10. The gabled shop, lantern walk
and lit terrace use custom names rather than the real signs."""
from facades import *
from routes import fseq

def along(m,F):
    w=m.world
    r=random.Random(72473)
    # The exposed side has a deep recess at the first two levels, a dark
    # timber corner with square windows and a gabled wing above the plaza.
    F.box(m,(0,-.076,44.046),(24.602,.161,20.113),'Beam','665145')
    for j,(floor,top) in enumerate([(34.,37.68),(37.68,40.572),(40.572,44.805),(44.805,48.412),(48.412,51.287),(51.287,54.05)]):
        ht=top-floor
        start=-12.23
        for k,end in enumerate([-9.46,-6.44,-3.55,-1.668,.099,2.468,5.503,8.841,12.19]):
            width=end-start;x=(start+end)*.5
            sill=floor+.33*ht if j!=2 else floor+.593
            warm=r.choice(['e1b872','b9864c','edba77','a78863','b88354','ba805a'])
            heat=r.choice([29,17,21,36,11,26])
            bright=(k>4 and j in (2,3,4)) or j==3 and k in (0,1,2)
            F.box(m,(x,-.154,(floor+top)*.5),(width-.023,.042,ht),'Beam',warm,omit='B')
            h=top-sill-.287
            F.box(m,(x,-.235,floor+.088),(width,.217,.196),'Lacquer',VARNISH)
            F.box(m,(start,-.237,(top+floor)*.5),(.232,.198,ht),'Lacquer',PINE)
            if k<4 or j<2 or j==5:
                for dv in [-.353,.353]:
                    F.box(m,(x+width*dv,-.207,floor+.489*ht),(.072,.109,ht-.157),'Lacquer','bc8367')
                if j in (1,4,5) and k not in (1,3):
                    F.box(m,(x,-.214,floor+.488*ht),(width*.633,.082,.686*ht),'StuccoLight',tone(warm,.835,heat*.61))
                    for p in (.103,.457,.844):
                        F.box(m,(x,-.27,floor+ht*p),(width-.038,.126,.092),'Lacquer','8c623e')
                else:
                    room_window(m,F,x,-.245,sill,width*.726,h,82073+k+j*73,'U',False)
                if not bright and j>0 and k in (0,2,4) and j%2==1:
                    ascender(m,F,start,-.345,floor+.184,.213,ht-.384,.687,'Uplight',True)
            if bright:
                tint=r.choice(['f7dbad','f4cd97','b2cbef','ffaf79','ebeedf','ffdda4'])
                low=tone(tint,.261,31 if k%3 else 22)
                high=tone(tint,.93,157 if k%4 else 88)
                F.quad(m,x-.426*width,x+.426*width,sill,top-.339,-.354,'CoolInterior',high,colors=[low,low,high,high])
                for line in (-.422,-.183,.151,.422):
                    F.box(m,(x+line*width,-.378,sill+h*.5),(.063,.104,h),'Metal','766a59')
                F.box(m,(x,-.389,sill+.682*h),(.847*width,.058,.068),'Lacquer','625040')
                F.box(m,(x,-.414,top-.54),(.48*width,.077,.073),'CoolOpal',tone('fdf0d6',1.,134))
                if j==2 and k>4:
                    F.box(m,(x,-.297,41.11),(width-.294,.541,1.06),'Lacquer',warm,bevel=.052)
                    w.collide(F.pt(x,-.29,41.12),(width-.286,.544,1.06),F.angle)
                    for slot in range(3):
                        u=x+(slot-1)*width*.249
                        F.box(m,(u,-.522,41.647),(.245,.106,.044),'Metal','614033',bevel=.014)
                        for l in range(3):
                            F.tube(m,(u-.084+.075*l,-.493,41.669),(u-.084+.075*l,-.493,41.902+.048*sin(slot*8+l)),.026,'BottleGlass','7d3925',10)
                    F.box(m,(x,-.318,41.64),(width-.169,.694,.051),'Polished','eece99')
            if j in [3,4] and k in [3,4]:
                for p in (-.243,.243):F.place(w,'Carving_2',(x+width*p,-.248,floor+ht*.536),(.338*width,.816,ht*.622))
            start=end
    # Deep balcony along the return. It stops short of the mapped public path.
    for k,(z,a,b) in enumerate([(40.589,-12.416,6.18),(44.821,1.866,12.184),(48.162,2.029,12.042)]):
        balcony(m,F,(a+b)*.5,-1.151,z,b-a,1.286,h=1.053,pattern=k%3,rich=True)
        for i,x in enumerate(fseq(a,b,2.964)):
            F.box(m,(x,-.973,z+1.655),(.226,.198,3.361),'Lacquer',OAK)
            if k<2:
                ascender(m,F,x,-1.088,z+.123,.173,2.076,.898 if i%3 else .477,'TimberLight',True)
            if i in (1,3,6):
                lampstring(w,F.pt(x+.242,-1.17,z+3.06),2 if i==1 else 1,1,.857)
        glow_line(m,F.pt(a,-1.269,z-.163),F.pt(b,-1.269,z-.163),.033,173,'ffab30','Lamps')
    # Timber infill on the narrow dark gable alongside the lettered tower.
    # Ridge and fascia are separate, with a small air gap below the dry verge.
    g=Frame((32.442,34.261,53.854))
    roof(m,g.o,7.851,13.046,3.987,'long',seed=253,detail=1,accent=.092)
    for side in (-1,1):
        a=g.pt(3.995,side*6.478,.017);b=g.pt(3.995,0,3.981)
        m.tri(g.pt(3.992,0,.011),a,b,'Beam','744c34',front=(1.,0.,0.))
        m.beam(a,b,.242,'Lacquer',PINE,.195)
        glow_line(m,add(a,(.147,0,.029)),add(b,(.147,0,.029)),.058,213,'ffe39c','Lamps')
        for j in range(4):
            y=side*(.689+1.628*j);ht=3.85*(1.-abs(y)/6.48)
            g.box(m,(4.017,y,ht*.479),(.1,.13,ht),'Beam','b88a48')
            if j<2:g.box(m,(4.008,y,.657),(.029,1.436,.876),'StuccoLight',tone('c49771',.84,12))
    g.box(m,(3.985,0,-.071),(.293,13.371,.279),'Lacquer','96664d')
    g.box(m,(2.511,0,-.037),(3.181,12.893,.156),'Beam',PINE)
    for dy in (-6.193,6.193):
        g.box(m,(3.711,dy,-2.921),(.343,.317,5.821),'Lacquer',ROSY)
        g.beam(m,(3.687,dy,-1.475),(1.071,dy,-3.741),.206,'Lacquer',VARNISH,.256)
    # Light-box fascia, a two-storey awning, and dangling vertical sign.
    canopy(m,F.pt(-6.798,-.293,44.052),11.416,2.591,1.216,F.angle,240,1.416,True)
    canopy(m,F.pt(6.78,-.32,48.661),10.86,2.004,1.035,F.angle,91,1.167,True)
    boards=[
        (7.262,-2.162,50.14,9.351,1.777,'鲜椒渡江边火锅','542427','fdf8ef',False),
        (6.843,-1.434,44.776,9.841,1.126,'行船馄饨','3b1714','ffc68d',False),
        (11.626,-1.857,46.42,1.833,6.694,'老火锅','921609','fff0c5',True),
        (-8.88,-.757,50.371,6.44,2.896,'山城夜色','382619','ffd32e',False),
        (-4.603,-.601,50.384,1.412,2.903,'江','64272e','ffd09c',False)]
    for i,(x,y,z,wid,h,word,c,t,vertical) in enumerate(boards):
        F.box(m,(x,y,z),(wid,.198,h),'Enamel',c,bevel=.036)
        for s in (-1,1):
            F.box(m,(x+(.5*wid-.049)*s,y-.119,z),(.041,.071,h),'CoolOpal',tone('e9e6c7',1.,221))
            F.box(m,(x,y-.119,z+s*(h*.5-.046)),(wid,.071,.041),'CoolOpal',tone('f8c98d',1.,169))
        text(m,F.pt(x,y-.127,z),word,min(.884*wid,h/len(word)*.83) if vertical else min(h*.79,wid/len(word)*.966),
            t,0 if i in (3,4) else 2,F.angle,vertical,mat='PaperLetters' if i<3 else 'Signs')
        if i in (0,1,2):
            for s in (-1,1):
                F.box(m,(x+wid*.411*s,y*.5,z),(.091,-y,.209),'Metal','444441')
    for x in [3.674,7.123,10.543]:
        F.box(m,(x,-1.063,43.847),(1.277,.263,.247),'CoolOpal',tone('fff7bc',1.,217),bevel=.04)
        w.light(F.pt(x,-1.078,43.621),'ffdeb8',600,5.54,F.pt(x-.049,-1.16,40.56),outer=61,inner=24,source=.172,group='Terrace',type='rect',size=[1.178,.21])


def night_trade(w):
    """A diner seen at arm's length on the upper plaza (N08/N09,
    D19). Shallow working shelves, condiments, slatted shades, glass
    cases and suspended menu panels. Keep the accessible route clear."""
    from frontroom import billboard,stock,here,clearcase,banner,cashier
    from tableware import bowl,carafe,cup,sticks,jug
    F=Frame((33.65,35.35,0),90)
    m=w.mesh('WestTop_Diner','Markets',origin=(33.881,43.44,45.36),cull=290.)
    glass=clearcase(m)
    util=random.Random(26332)
    menu=[('MSpice01','煎蛋面','12元'),('MSpice18','麻辣小面','8元'),('MOil04','香辣红油','15元'),('MHot02','鲜毛肚锅','68元'),('MHot01','小火锅','48元'),('MSpice20','豌杂面','12元')]
    for i,(u,v) in enumerate([(2.468,5.503),(5.503,8.841),(8.841,12.19)]):
        x=(u+v)*.5;p=v-u
        G=here(F,(x,0,40.56))
        # Short pendants either side of the window. A slim blade fixes the shade to the bank.
        for s in (-1.,1.):
            G.box(m,(s*p*.432,-.566,1.847),(.179,.541,3.692),'Lacquer','ad7441',bevel=.016)
            for h in (.119,1.192,3.021):
                G.box(m,(s*p*.432,-.566,h),(.195,.563,.041),'Bronze','bea16d')
        G.box(m,(0.,-.524,.538),(.858*p,.304,1.069),'Beam','b37853',bevel=.012)
        G.box(m,(0.,-.686,1.074),(.932*p,.374,.072),'Polished','ebcfab',bevel=.012)
        for j in range(19):
            xx=(j-9)*p*.042
            G.box(m,(xx,-.684,.544),(.057,.066,.831),'Oiled','915f41',bevel=.006)
        banner(m,G,(0.,-.738,.533),1.781,.47,['手磨豆花','老火锅','江湖菜'][i],'efcf7c','57211b',2,True)
        for row in range(2):
            index=i*2+row
            H=here(G,((row-.5)*1.049,-.599,2.688),-3.+row*6.)
            billboard(m,H,(0,0,0),.94,1.182,*menu[index],index%5)
            for rod in (-.359,.359):
                H.tube(m,(rod,0,.563),(rod,0,.974),.014,'Metal','776e61',10)
        G.box(m,(0.,-.632,3.604),(.862*p,.761,.218),'Beam','9c6442',bevel=.015)
        G.box(m,(0.,-.76,3.489),(.716*p,.197,.056),'Strip',tone('fff1cf',1.,114))
        for j in range(13):
            a=-.398*p+j*.0646*p
            G.box(m,(a,-.866,3.388),(.132,.08,.332+util.uniform(-.074,.084)),'Lacquer','b88352',bevel=.008)
        for n,z in enumerate((1.129,1.434)):
            G.box(m,(0,-.521,z-.016),(.757*p,.278,.032),'Metal','8e6c4d',bevel=.006)
            G.box(m,(0,-.646,z-.034),(.76*p,.044,.059),'Lacquer','855130')
            for j in (-1,0,1):
                if i==1 and n==1 and j==0:continue
                stock(m,G,j*.239*p,-.508,z,(i*4+n+j+11)%6+10 if n else (i+n+j+5)%8,p*.226,.772,.91)
        for uu in (-.393,.393):
            G.box(m,(uu*p,-.542,1.43),(.03,.288,.682),'Metal','ceb895')
        G.quad(glass,-.394*p,.394*p,1.097,1.827,-.681,'Vitrine',tone('9fbccd',1.,61))
        G.box(m,(0,-.544,1.786),(.798*p,.325,.056),'Metal','9c9387',bevel=.009)
        for j in range(6):
            xx=(j-2.5)*.286
            if j==0 or j==5:
                carafe(m,G.pt(xx,-.794,1.114),'844221',angle=G.angle+util.uniform(-21,16))
            elif j==2 or i==0:cup(m,G.pt(xx,-.791,1.114))
            else:
                bowl(m,G.pt(xx,-.794,1.114),r=.079,h=.08)
                sticks(m,G.pt(xx,-.789,1.195),G.angle+6.,.191)
        # Deep horizontal frames divide the upper strips of light. A few shelves are closed.
        for j,z in enumerate([45.474,48.924]):
            G=here(F,(x,-.475,z))
            for side in [-1.,1.]:
                G.box(m,(side*.392*p,0,.731),(.077,.257,2.198),'Beam','cc9b54')
            for h in (.04,.619):
                G.box(m,(0,-.077,h),(.786*p,.22,.072),'Oiled','805235')
            for t in range(14):
                xx=(t-6.5)*p*.0535
                ht=util.uniform(.174,.384)
                G.box(m,(xx,-.025,.084+ht*.5),(.094,.168,ht),'BottleGlass' if t%4 else 'Panel',util.choice(['3b3636','906044','fcd88d','351c12','94613e','cc4515']),bevel=.007)
            length=util.randint(4,12) if i!=2 else 5
            for k in range(length):
                G.box(m,(0,-.109,1.95-k*.088),(.763*p,.106,.038),'Lacquer','b37339')
    w.freeze(m)
    w.freeze(glass)

