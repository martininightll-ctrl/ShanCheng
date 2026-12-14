"""Ground floor tea rooms, lighting and front-of-house detail.
Coordinates from the surveyed shop bays. Furniture arrangements and menus are original."""
from siteprops import Kit
from tableware import cafe,carafe,bowl,saucer,jug,roller,sticks,cup,chilli
from streets import *
from story import pavement,bank,upper
def complete_meal(w,K,p,angle=0,places=(0,1,2,3),light=True):
    w.place('Dining_Nine',p,angle)
    F=Frame(p,angle)
    w.collide(F.pt(0,0,.403),(1.174,1.166,.78),angle)
    for j in places:
        yaw=angle+j*90
        T=Frame(p,yaw)
        # The carved stools face along positive X in the source.
        K.place('seat',T.pt(.049,-.827,.002),yaw+94-j*5,.701,True)
    w.vfx.append(dict(type='steam',p=list(F.pt(.037,.015,.947)),scale=.693))
    if light:
        w.light(F.pt(.045,-.057,2.26),'ffdeb6',153,3.7,F.pt(0,0,.84),outer=39,inner=19,source=.078,shadow=True,group='Kitchen')
def book(w):
    m=w.mesh('Tally','Kitchen',auto=False,cull=60.)
    # A folding pavement menu and its brass hinge.
    for d in [-1,1]:
        for s in [-1,1]:
            m.beam((s*.26,d*.283,.021),(s*.26,d*.031,1.209),.043,'Oiled','e5ba8c',.062,bevel=.006)
            m.box((s*.26,d*.271,.031),(.058,.075,.061),'Metal','574437',bevel=.008)
        m.tube((-.292,d*.022,1.206),(.292,d*.022,1.206),.017,'Bronze','d9b983',12)
        m.box((0,d*.107,.779),(.47,.025,.765),'Beam','dbb48e')
    m.box((0,-.158,.707),(.517,.041,.958),'Matte','192524',bevel=.012)
    for z in [.231,1.182]:
        m.box((0,-.186,z),(.577,.041,.036),'Oiled','c6a074',bevel=.004)
    for d in [-1,1]:
        m.tube((d*.246,-.256,.36),(d*.246,.256,.36),.006,'Metal','725035',8)
        m.box((d*.253,-.191,.71),(.027,.061,.94),'Oiled','d7b285',bevel=.003)
    def sign(word,x,z,h,c='f1e8d5',f=0):
        text(m,(x,-.182,z),word,h,c,f,0,mat='Print')
    sign('今日有味',0,1.066,.108,'ffc46e')
    for j,(title,b) in enumerate([('老麻抄手','16'),('红糖糍粑','12'),('山城小面','10'),('盖碗茶','8'),('冰粉','6')]):
        v=.886-.121*j;sign(title,.049,v,.078);sign(b,-.157,v,.082,'ffe3b1',1)
    for level in [.96,.339]:m.box((0,-.184,level),(.391,.004,.003),'Panel','d1b47c')
    sign('堂食  打包',0,.297,.046,'f3d7ab',2)
    w.freeze(m)
def kitchen(w,K):
    for i,shop in enumerate(w.play['stores']):
        if shop['entrance'] or i in (20,21,22):continue
        F=Frame(shop['p'],shop['angle'])
        x,y,z=F.o
        wid=shop['length']
        h=shop['h'];b=shop['depth'];sid=shop['id']
        gear=wid*.5-.48
        rng=random.Random(722+i*991)
        if b>=3.2:
            if i==0:
                complete_meal(w,K,F.pt(2.722,1.171,.003),-5,(1,2,3))
                complete_meal(w,K,F.pt(-2.632,1.323,.003),4,(0,1,2,3))
                k=F.pt(-2.232,-1.426,-.002)
                w.place('Tally',k,13.)
                w.collide(add(k,(0.,0.,.532)),(.512,.343,1.052),13)
                K.local(F,'plant',(2.876,-.585,.001),18,1.11,True)
                K.local(F,'green',(2.39,-.57,.001),-32,1.12)
                # The main aisle from the arch to the proprietor stays open.
                w.play.setdefault('dining',[]).append(dict(p=F.pt(2.722,1.171,.776),stand=F.pt(1.579,-.721,0),name='九宫格红汤',shop=0))
                w.cams+=[
                  dict(id='Feast',loc=F.pt(2.238,.399,1.459),aim=F.pt(2.72,1.133,.884),hfov=67.2),
                  dict(id='Wok',loc=F.pt(-1.623,-3.42,1.63),aim=F.pt(.604,1.575,1.32),hfov=69.1)]
            elif i in (9,10,15,24):
                p=F.pt(-1.168 if i%2 else 1.27,1.094,.002)
                complete_meal(w,K,p,rng.uniform(-6,6),(0,1,3),i in [9,24])
            elif i in (2,16,20,22,25):
                a=F.pt((-1 if i%2 else 1)*(gear-.547),1.217,.003)
                yaw=rng.uniform(-8,9)
                K.place('tea',a,yaw,1.199,True)
                w.place('Drinking_Tea',add(a,(0,0,.596)),yaw)
                for d in (-1,1):
                    K.place('fold',Frame(a,yaw).pt(.015,d*.764,0),yaw+rng.uniform(-16.,16.),.961,True)
            else:
                a=F.pt(-gear+.031,1.4,.001)
                K.place('woodchair',a,57,.72,True)
                K.local(F,'plant',(-gear,2.26,.001),rng.uniform(-170,170),1.1)
            if i not in (0,):
                K.local(F,'cablebox',(gear-.101,b-.296,1.541),-90.,.89)
                K.local(F,'broom',(-gear,.344,.003),-93.,.949)
        if b>=1.954:
            h0=.946
            # Counter positions match the previously built stalls.
            center=wid*.12 if b>=2.2 and wid>=4.0 else 0.
            iy=b-.98
            if i in (3,4,10,15,16,20,22,24):
                mid=Frame(F.pt(center,iy+.241,h0),F.angle)
                K.local(mid,'cook',(.19,0,0),81,.778)
                K.local(mid,'green',(.535,-.008,0),4,.792)
                mid.place(w,'Chili_Vinegar',(-.289,.011,0),.81,91)
            if i in (0,2,3,4,9,10,15,16,20,21,22,24,25):
                K.local(F,'plant',(-gear+.034,b-.628,.002),-67,.989)
        # Small details also on narrow, closed tenancies
        if i not in (0,9,10,15,24):
            K.local(F,'green',(gear-.153,.239,.002),rng.uniform(-91,93),1.018)
        if i in (3,6,9,14,22,25,30):
            a=F.pt(gear-.099,-.614,.001)
            w.place('Tally',a,11.+F.angle)
            w.collide(add(a,(0,0,.57)),(.551,.441,1.135),11.+F.angle)
    # Clear staging positions beside furniture for attendants and customers.
    slots={13:(125.62,12.134),5:(76.112,2.434),28:(152.526,1.893)}
    for item in w.play['interiors']:
        if item['i'] in slots:item['p']=[*slots[item['i']],.34]
    for item in w.play['counters']:
        if item['id']==19:item['p']=[49.476,4.756,.34]
        if item['id']==11:item['p']=[147.12,2.051,.34]
def service_test():
    w=World('Dinner')
    detail_materials(w);make_joinery(w);k=Kit(w)
    cafe(w);book(w)
    complete_meal(w,k,(0.,0.,0.),-4)
    w.place('Tally',(-1.03,0,0))
    w.cams.extend([dict(id='Dine',loc=[-.476,-.664,1.48],aim=[.007,.025,.846],hfov=65.4),
                   dict(id='Table',loc=[-.386,-2.318,1.774],aim=[-.325,0.,.673],hfov=64)])
    w.save()
if __name__=='__main__':service_test()

