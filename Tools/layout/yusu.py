"""The midnight receiver. Original maintenance biped. Metres in Manny's bind frame.
The shell bodies and the hinges are separate rigid skin groups. No jet shoes or
V01 face LEDs are reused. Left is +X. Facing +Y. No licensed brand geometry.
"""
from v01 import shell,band,section,arc,line,matter,A,B,C,D,E
from rig import idx,J,rig_file
from scgeom import *
paint='c3c8d1'; bone='d8dfe9'; anod='747d88'; narrow='101520'; black='090d15'
brushed='949ca6'
def pivot(m,p,r,s=1.):
    # Integral harmonic-drive bearing, heat-spreader and recessed hex cap.
    m.orb(p,(r*.88,r,r),B,narrow,24,12)
    for side in (1.,-1.):
        for a,b,t,ma,c in [(.50,.86,.838,C,anod),(.86,.965,.8,A,paint),(.965,1.0,.574,B,black),
                           (1.,1.031,.437,C,brushed),(1.03,1.047,.174,B,black)]:
            f=lambda v:add(p,(side*r*v,0.,0.))
            m.tube(f(a),f(b),r*t,ma,c,28 if t>.3 else 6)
        if side==s:
            for j in range(4):
                a=pi*(.18+j*.5)
                v=(side*r*.968,r*.691*cos(a),r*.691*sin(a))
                m.tube(add(p,v),add(add(p,v),(.001*side,0.,0.)),r*.055,B,narrow,6)
from ys_shell import core
def hands(m,s,end,lr):
    base=J['hand'+lr]
    m.orb(base,.035,B,black,24,14)
    for name in ('thumb','index','middle','ring','pinky'):
        tip=J[name+'_01'+lr]
        p=add(base,(0.,.004,-.002))
        m.tube(p,tip,.017 if name!='thumb' else .014,B,narrow,12,.011)
        m.tube(mix(p,tip,.37),mix(p,tip,.88),.0185,B,narrow,12,.014)
    end('hand'+lr)
    for j,name in enumerate(('thumb','index','middle','ring','pinky')):
        for i in range(1,4):
            label=name+'_0'+str(i)+lr
            start=J[label]
            stop=J[name+'_0'+str(i+1)+lr] if i<3 else add(start,mul(sub(start,J[name+'_02'+lr]),.762))
            r=(.011 if j==0 else .0098 if j<=2 else .0088)*(1.-.066*(i-1))
            m.orb(start,r,B,black,12,8)
            m.tube(mix(start,stop,.179),mix(start,stop,.806),r*1.08,B,narrow,12,r*.99)
            m.tube(mix(start,stop,.77),stop,r*.98,B,black,12,r*.89)
            if i==3:m.orb(stop,r*.781,B,narrow,12,6)
            end(label)
def arm(m,s,end):
    lr='_l' if s>0 else '_r'
    a,b,c=[J[k+lr] for k in ('upperarm','lowerarm','hand')]
    m.tube((.078*s,.0,1.427),a,.052,B,narrow,24,.044)
    m.tube((.114*s,-.015,1.436),a,.057,C,brushed,28,.052)
    end('clavicle'+lr)
    pivot(m,a,.071,s)
    # Pearlescent shoulder cup with a rolled edge.
    m.orb(add(a,(s*.011,.0,.012)),(.076,.078,.076),A,bone,38,23)
    m.tube(add(a,(s*.069,0.,.018)),add(a,(s*.089,0.,.018)),.042,C,paint,36,.029)
    m.tube(add(a,(s*.089,0.,.018)),add(a,(s*.091,0.,.018)),.024,C,'9fa7b2',36)
    section(m,a,b,[(.104,.041),(.914,.032)],B,black,26)
    section(m,a,b,[(.17,.046),(.235,.054),(.302,.058),(.493,.054),(.614,.042),(.637,.036)],A,bone,28)
    section(m,a,b,[(.258,.0565),(.279,.0579)],C,anod)
    section(m,a,b,[(.481,.055),(.528,.053)],C,anod)
    section(m,a,b,[(.688,.04),(.793,.037)],C,brushed)
    for t in (.69,.75):section(m,a,b,[(t,.041),(t+.019,.041)],B,narrow)
    end('upperarm'+lr)
    pivot(m,b,.052,s)
    m.tube(b,c,.029,B,black,20,.024)
    section(m,b,c,[(.095,.033),(.174,.044),(.214,.045),(.324,.041),(.397,.035)],C,brushed)
    section(m,b,c,[(.747,.036),(.786,.04),(.87,.032),(.888,.029)],A,paint)
    section(m,b,c,[(.801,.039),(.84,.036)],B,narrow)
    section(m,b,c,[(.334,.042),(.408,.049),(.59,.042),(.748,.038),(.799,.031)],A,bone,28)
    section(m,b,c,[(.417,.050),(.448,.048)],B,narrow,28)
    end('lowerarm'+lr)
    hands(m,s,end,lr)
def boot(m,s,end,lr):
    p=J['foot'+lr]; m.orb(p,.041,B,narrow,20,11)
    at=(p[0],p[1]-.013,.0)
    shell(m,at,[(.001,.043,.071,.031),(.006,.054,.078,.035),(.025,.054,.081,.036),(.035,.052,.078,.033)],B,narrow,30,.587)
    shell(m,at,[(.029,.052,.079,.036),(.04,.056,.083,.032),(.051,.055,.078,.027),
        (.071,.049,.059,.019),(.078,.036,.052,.014)],B,narrow,28,.767)
    m.box(add(at,(s*.008,.102,.035)),(.098,.091,.039),B,black,bevel=.011)
    for i in range(4):
        m.box(add(at,(s*.009,.079+.012*i,.056)),(.09,.005,.011),C,black,bevel=.002)
    m.box(add(at,(0.,-.051,.047)),(.059,.01,.019),B,narrow,bevel=.004)
    m.box(add(at,(0.,-.057,.047)),(.033,.003,.005),B,narrow)
    end('foot'+lr)
    t=J['ball'+lr]; a=(t[0]-.005*s,t[1]-.009,.0)
    shell(m,a,[(.001,.038,.05,.0),(.005,.053,.061,.0),(.02,.057,.065,.0),(.029,.057,.066,.0)],B,black,24,.69)
    shell(m,a,[(.024,.057,.063,.0),(.036,.057,.066,.0),(.047,.053,.06,-.003),
         (.055,.046,.038,-.016)],B,narrow,26,.672)
    end('ball'+lr)
def leg(m,s,end):
    lr='_l' if s>0 else '_r'
    a,b,c=[J[k+lr] for k in ('thigh','calf','foot')]
    m.orb(a,.078,B,black,30,15)
    section(m,a,b,[(.014,.05),(.965,.039)],B,narrow)
    section(m,a,b,[(.083,.065),(.138,.074),(.265,.082),(.395,.082),(.601,.077),(.805,.064),(.854,.051)],A,paint,36)
    section(m,a,b,[(.338,.083),(.352,.083)],C,'939aa5',36)
    section(m,a,b,[(.815,.062),(.896,.059),(.951,.044)],C,'aeb6c3',34)
    m.orb(mix(a,b,.887),(.057,.054,.064),A,paint,32,16)
    for j in range(3):
        v=add(mix(a,b,.487),(.071*s,.001,(j-1)*.009))
        m.box(v,(.016,.028,.003),C,'7e8790',bevel=.001)
    end('thigh'+lr)
    pivot(m,b,.063,s)
    m.tube(add(b,(s*.046,0.,0.)),add(b,(s*.069,0.,0.)),.052,C,anod,40,.051)
    m.tube(add(b,(s*.069,0.,0.)),add(b,(s*.071,0.,0.)),.042,C,'9aa3b2',40)
    section(m,b,c,[(.028,.041),(.905,.028)],B,narrow,26)
    section(m,b,c,[(.061,.051),(.14,.06),(.285,.065),(.476,.058),(.666,.047),(.817,.04),(.838,.034)],A,paint,36)
    section(m,b,c,[(.126,.0604),(.143,.0606)],C,'9ba1ae',36)
    section(m,b,c,[(.748,.044),(.819,.043),(.862,.035)],C,'a0a9b4',32)
    section(m,b,c,[(.767,.032),(.946,.033),(.989,.027)],B,black,28)
    for d in (-1.,1.):
        m.tube(add(mix(b,c,.742),(d*.024,.023,.0)),add(c,(d*.019,.017,.0)),.009,B,narrow,16)
    end('calf'+lr)
    boot(m,s,end,lr)
def receiver(w):
    matter(w)
    m=w.mesh('Rig33','Wardrobe',auto=False,nanite=False)
    k=[]
    def end(name):
        k.extend([idx[name]]*(m.count-len(k)))
    core(m,end)
    for s in (-1.,1.):
        arm(m,s,end)
        leg(m,s,end)
    m.openhero=True; m.movement=[]
    K=np.zeros((len(k),4),dtype='u2');K[:,0]=k
    W=np.zeros((len(k),4),dtype='f4');W[:,0]=1.
    assert len(k)==m.count
    from collections import Counter
    bind=Counter(k)
    assert len(bind)>=49
    print('YS chassis',m.count,'verts',len(bind),'rigid weight groups')
    rig_file(w,33,m,[K],[W])
    return w.play['people'][-1]
if __name__=='__main__':
    w=World('MidnightLab')
    body=receiver(w)
    print(body['name'],body['tris'],body['scale'])
    w.save()

def transmitter(w):
    from v01 import emblem
    m=w.mesh('MidnightRelay','Inventory',auto=False,tag='Move_Midnight',nanite=False,gi=False,cull=78.)
    m.box((0.,0.,.031),(.60,.47,.062),B,black,bevel=.021)
    m.box((0.,0.,.067),(.542,.418,.028),C,anod,bevel=.013)
    m.box((0.,-.036,.551),(.326,.269,.974),C,'434e58',bevel=.037)
    for side in (-1.,1.):
        m.box((.16*side,.032,.55),(.036,.168,.946),B,narrow,bevel=.017)
        m.box((.159*side,.119,.638),(.012,.007,.695),E,'4eded2',bevel=.003)
        m.box((.21*side,-.04,.98),(.044,.165,.394),C,anod,bevel=.018)
    m.box((0.,.09,.669),(.27,.04,.521),D,black,bevel=.014)
    emblem(m,(0.,.113,.789),.102)
    for i in range(11):
        m.box((0.,.111,.515+.016*i),(.185,.011,.009),B,'202931',bevel=.004)
    m.box((0.,.004,1.189),(.536,.368,.362),C,paint,bevel=.041)
    m.box((0.,.184,1.194),(.491,.046,.298),B,black,bevel=.022)
    m.box((0.,.201,1.237),(.423,.027,.143),D,'072e38',bevel=.012)
    for j in range(31):
        x=(j-15)*.0123; h=.024+.073*(.5+.49*sin(j*1.8)*cos(j*.6))
        m.box((x,.217,1.232),(.006,.003,h),E,'6adccd' if j<24 else 'e4b983')
    for i in (-1,1):
        m.tube((i*.17,.196,1.105),(i*.17,.242,1.105),.041,B,narrow,32)
        m.tube((i*.17,.24,1.105),(i*.17,.248,1.105),.036,C,brushed,32)
    for i in range(7):m.box(((i-3)*.029,.217,1.097),(.019,.022,.019),A,bone,bevel=.004)
    m.box((0.,0.,1.384),(.41,.308,.049),C,anod,bevel=.015)
    for s in (-1.,1.):
        m.tube((s*.182,-.081,1.397),(s*.228,-.081,1.792),.009,C,anod,14,.004)
        m.orb((s*.228,-.081,1.792),.009,E,'e85939')
    m.tube((0.,.03,1.4),(0.,.09,1.52),.019,B,black,18)
    m.orb((0.,.103,1.567),(.046,.053,.083),C,brushed,28,18)
    for i in range(7):
        m.tube((-.039,.154,1.536+i*.011),(.039,.154,1.536+i*.011),.0028,B,narrow,8)
    w.place(m,(175.92,-1.526,.336),127.)
    w.freeze(m)
def midnight(w):
    body=receiver(w)
    transmitter(w)
    voices=json.loads((root/'Logs/yusu_audio.json').read_bytes())['voices']
    w.play['midnight']=[dict(role=j['role'],text=j['text'],duration=j['duration'],clip=j['clip'])for j in voices]
    assert all((root/'Project/ShanCheng/Content/SCData/Audio'/(j['clip']+'.scpcm')).exists()for j in voices if j['clip'])
    assert len(voices)==33 and len([r for r in w.play['people']if r['id']==33])==1
    print('Receiver',body['name'],body['tris'],'triangles',len(voices)-1,'lines',flush=True)
