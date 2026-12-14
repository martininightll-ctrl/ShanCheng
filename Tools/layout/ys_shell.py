"""Revision to match the user's December 14 silhouette. Body, neck and face are separate pivots."""
from v01 import shell,band,section,arc,line,A,B,C,D,E
from rig import J
from scgeom import *
paint='c3c8d1';bone='d8dfe9';anod='6b737f';narrow='111620';black='090d15'
hot='ff0803';glass='09101a'
def face(m,end):
    # Cap overhangs a dark curved visor. The luminous edge and eyes share
    # surveyed local points on the visor. No floating light cards.
    p=(0.,.012,1.708)
    shell(m,p,[(-.111,.021,.024,.043),(-.107,.033,.036,.046),(-.097,.045,.049,.046),
      (-.072,.058,.061,.045),(-.032,.073,.072,.038),(.016,.084,.082,.022),
      (.054,.078,.075,.012),(.088,.043,.056,.006)],B,narrow,56,.826)
    shell(m,p,[(-.099,.022,.022,.065),(-.088,.036,.031,.066),(-.068,.048,.042,.064),
       (-.038,.059,.049,.062),(.006,.066,.055,.055),(.038,.069,.053,.049),
       (.063,.051,.047,.042)],D,'0a0f18',64,.789)
    # Double skinned crown. Cut the lower rear edge away over the neck.
    cap=add(p,(0.,-.012,.0))
    shell(m,cap,[(-.007,.078,.109,-.002),(.000,.089,.127,-.003),
       (.013,.094,.135,-.001),(.049,.089,.121,-.005),(.076,.077,.102,-.004),
       (.095,.058,.078,-.002),(.105,.041,.059,.002),(.112,.019,.024,.001),(.113,.007,.009,.001)],C,'394351',64,.887)
    shell(m,cap,[(-.009,.082,.109,-.004),(.000,.092,.132,-.001),(.01,.096,.135,-.001),
        (.016,.095,.135,-.001)],B,black,64,.88)
    band(m,cap,.012,.004,.0957,.1353,-.001,C,'566074',56)
    # A narrow, swept-back eye strip and two brighter optical centres.
    for s in (-1.,1.):
        q=[]
        for t in np.linspace(.0,1.,20):
            q.append(add(p,(s*.06*t,.112-.023*t*t*t,-.023+.0052*t*t)))
        line(m,q,.0081,B,black,10)
        line(m,[add(a,(0.,.0065,0.)) for a in q],.0041,E,'fe1105',12)
        o=add(p,(s*.029,.1163,-.021))
        m.orb(o,(.012,.0032,.0049),E,'ff5340',20,9)
        for u,v,r,ma,c in [(.066,.081,.033,B,black),(.081,.084,.026,C,'46525e'),(.084,.086,.016,D,black)]:
            m.tube(add(p,(s*u,.018,-.026)),add(p,(s*v,.018,-.026)),r,ma,c,32)
        path=[(0.,.088,-.098),(.018,.089,-.095),(.03,.094,-.089),(.046,.093,-.074),
            (.058,.085,-.048),(.068,.073,-.025),(.071,.067,-.004)]
        curve=[add(p,(x*s,y,z)) for x,y,z in path]
        line(m,curve,.007,B,black,12)
        line(m,[add(x,(0.,.00685,0.)) for x in curve],.0026,E,'ad0b04',12)
        # Slim black jaw, returning diagonally to the hinge under the crown.
        line(m,[add(p,(s*x,y,z))for x,y,z in [(0.,.079,-.104),(.029,.066,-.101),(.059,.027,-.051),(.071,.0,-.02)]],.009,C,'18202d')
    # Deep inner opening and a removable graphite filter.
    m.orb(add(p,(0.,.103,-.063)),(.027,.006,.02),D,'0c111a',32,14)
    for i in range(4):
        m.box(add(p,(0.,.107,-.055-i*.0045)),(.034-i*.003,.002,.0019),C,'343941')
    end('head')
def core(m,end):
    p=(0.,.017,0.)
    # Compact hip shell. A clear gap of exposed carbon and bearings at the waist.
    shell(m,p,[(.857,.038,.04,.0),(.87,.057,.059,.004),(.921,.091,.082,.007),(.969,.118,.09,.006),
        (.998,.112,.085,.0),(1.014,.096,.076,.0)],A,paint,44,.73)
    band(m,p,.998,.015,.113,.088,.0,C,'777f87')
    for s in (-1.,1.):
        m.tube((s*.056,.021,.936),(s*.131,.021,.936),.07,B,black,28,.058)
    end('pelvis')
    band(m,p,.996,.079,.068,.053,.005,B,black)
    for j in range(3):band(m,p,1.026+.011*j,.005,.063,.057,.006,C,'414a55')
    end('spine_01')
    m.tube(J['spine_02'],J['spine_03'],.036,B,narrow,28,.047)
    for s in (-1.,1.):
        m.tube((.044*s,.021,1.049),(.054*s,.019,1.129),.014,C,anod,16)
        m.tube((.039*s,.042,1.055),(.053*s,.047,1.112),.009,B,narrow,14)
    band(m,p,1.064,.033,.063,.059,.002,C,'49505d')
    end('spine_02')
    band(m,p,1.09,.077,.079,.067,.002,B,narrow)
    band(m,p,1.124,.022,.097,.073,.0,C,anod)
    end('spine_03')
    # Lower section interlocks behind a thin satin seam under the breastplate.
    shell(m,p,[(1.139,.087,.073,-.003),(1.149,.107,.079,.0),(1.169,.122,.088,.001),
          (1.245,.139,.094,-.001),(1.316,.143,.085,-.009)],C,paint,48,.734)
    band(m,p,1.146,.006,.108,.08,.0,B,narrow)
    end('spine_04')
    shell(m,p,[(1.211,.127,.091,-.002),(1.23,.139,.098,-.002),
        (1.295,.151,.104,-.005),(1.357,.159,.109,-.011),(1.406,.166,.106,-.015),
        (1.434,.17,.097,-.021),(1.471,.165,.085,-.027),(1.499,.135,.077,-.032),
        (1.522,.08,.064,-.033),(1.532,.046,.046,-.032)],A,paint,64,.715)
    # Catch light along the ridge of a shallow ovoid breastplate.
    shell(m,p,[(1.357,.156,.108,-.011),(1.362,.16,.11,-.011),
        (1.371,.163,.112,-.011),(1.42,.17,.107,-.016),(1.462,.169,.094,-.024),
        (1.478,.164,.087,-.028),(1.505,.129,.074,-.031),(1.53,.065,.055,-.032),
        (1.536,.052,.05,-.032)],C,'cbd2de',64,.709)
    # Shoulder access ports. The serial is recessed in the side housing.
    for s in (-1.,1.):
        m.box((s*.145,-.001,1.302),(.033,.13,.132),C,anod,bevel=.014)
        m.box((s*.163,-.002,1.307),(.006,.101,.101),B,'1f2732',bevel=.003)
        m.box((s*.1663,.006,1.327),(.003,.061,.016),D,'18222c',bevel=.001)
        for j in range(5):
            m.box((s*.1655,0.,1.269+.006*j),(.0035,.078,.0033),C,'687888')
        m.box((s*.1666,.008,1.306),(.003,.045,.021),B,black,bevel=.001)
        for j in range(3):
            y=(1-j)*.013*s
            for side in ([-1,1] if j<2 else [-1]):
                m.box((s*.169,y+.004*side*s,1.306),(.001,.0018,.014),A,bone)
            if j<2:
                for z in [-.007,.007]:m.box((s*.169,y,1.306+z),(.001,.008,.0016),A,bone)
        m.box((s*.169,.022,1.329),(.001,.012,.0021),E,'e2200a')
    for i in range(7):
        z=1.267+i*.008
        m.box((0.,-.094,z),(.112,.014,.004),B,narrow,bevel=.002)
    m.box((0.,-.108,1.419),(.123,.016,.037),C,anod,bevel=.008)
    m.box((0.,-.116,1.42),(.069,.004,.004),E,'cf1204')
    end('spine_05')
    band(m,(0.,-.014,0),1.506,.087,.052,.051,.001,B,black)
    band(m,(0.,-.014,0),1.531,.009,.057,.055,.001,C,'35434c')
    end('neck_01')
    m.orb(J['neck_02'],.045,B,narrow,24,16)
    m.tube(J['neck_02'],J['head'],.039,B,'101725',24,.046)
    end('neck_02')
    face(m,end)
