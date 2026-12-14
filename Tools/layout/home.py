"""Echo's private apartment in the uppermost bay of the existing 809713472.
Interior, plants and possessions are fictional. R is the surveyed street-facing edge.
All positions in the level, not a separate interior map."""
from vstudio import *
from routes import up_kerb,upfar
from math import atan2, degrees, sin, cos, pi
def home(w):
    from district import skyline
    t=next(row for row in skyline() if row['key']=='809713472')
    p,q=list(t['foot'].exterior.coords)[:2]
    ang=degrees(atan2(q[1]-p[1],q[0]-p[0]))
    z=t['z']+10*t['pitch']
    R=Frame(((p[0]+q[0])*.5,(p[1]+q[1])*.5,z),ang)
    m=w.mesh('EchoFlat_11','Public',origin=R.pt(0,3.56,1.39))
    glass=w.mesh('EchoView','Public',origin=R.pt(0,.077,1.6),nanite=False,gi=False,shadow=False,cull=91.)
    def b(x,y,h,W,D,H,M='VOak',C='beae94',r=.004,s=False,frame=R):
        box(m,(x,y,h),(W,D,H),M,C,r,s,frame)
    def obj(k,p,rot=0.,sc=1.,block=False):item(w,k,p,rot,sc,block,R)
    # Extend the top slab through all bays. There are no through paths into
    # the neighbours. The deck over the windows casts a real slab shadow.
    b(0,6.69,-.098,17.91,13.36,.196,'VParquet','cbb298',.0,True)
    b(0,6.69,2.958,17.92,13.35,.185,'VChalk','dfd9cd',.0,True)
    for sg in [-1,1]:
        b(6.583*sg,6.694,1.436,4.753,13.394,2.94,'Facing','b9b3a6',.0,True)
        b(sg*4.153,3.62,1.397,.156,7.33,2.931,'VChalk','ddd5c4' if sg<0 else '658582',.0,True)
        b(sg*4.053,3.579,.073,.047,7.24,.146,'VShade','beb498')
        b(sg*4.064,3.579,2.76,.075,7.24,.182,'VOak','a58862')
        for j in range(3):
            x=(4.961+j*1.57)*sg
            b(x,-.054,1.547,1.426,.132,1.923,'VShade','544945')
            b(x,-.127,1.547,1.334,.049,1.774,'Glass' if j%2==0 else 'VPane','445461')
            for i in range(3):b(x+(i-1)*.574,-.176,1.547,.043,.11,1.759,'Metal','957b62')
            b(x,-.107,.553,1.503,.353,.126,'Concrete','b7b4a7')
        # Two side bands of hanging walnut lattice, exterior and interior.
        for j in range(7):
            x=(2.971+.166*j)*sg
            b(x,.071,1.422,.148,.225,2.916,'VOak','83583d',.005)
    b(0,10.227,1.424,8.45,6.39,2.879,'Facing','b9ac9a',.0,True)
    b(0,7.013,1.436,8.297,.181,2.924,'VChalk','e4d0b8',.0,True)
    b(.0,6.897,.069,8.161,.067,.138,'VOak','866041')
    # Window seat, operable casements, seals and translucent glass.
    b(.0,.101,.331,8.172,.343,.662,'VOak','937855',.017,True)
    b(.0,.132,.667,8.183,.533,.061,'VShade','bf9f84',.013)
    b(.0,.051,2.723,8.171,.298,.331,'VOak','967758',.009,True)
    for i in range(6):
        x=(i-2.5)*.972
        R.box(glass,(x,.077,1.626),(.967,.012,1.889),'Vitrine','d9e6df')
        for h in (.723,2.251,2.516):
            b(x,.102,h,.971,.082,.045,'VInox','46464b')
        for j in (-1.,1.):
            b(x+j*.453,.109,1.633,.045,.111,1.872,'VInox','363639')
        b(x-.401,.176,1.252,.01,.056,.18,'VInox','615c54')
        b(x-.381,.197,1.25,.036,.018,.137,'VInox','dbc8ac')
    w.freeze(glass)
    solid(w,(0,.087,1.627),(8.16,.088,1.911),R)
    # Aluminium track and pleated curtains with both sides and a hem.
    b(0,.401,2.742,7.919,.07,.073,'VBrass','8c7151')
    for sg in [-1.,1.]:
        n=84
        def textile(i,j):
            t=i/n;u=j/12.;f=t*53.63+u*.61
            return R.pt(sg*(2.51+1.49*t+.041*sin(f*.27+u*1.9)),.573+.073*sin(f)+.031*sin(2.17*f),.072+u*2.637+.025*cos(f*.76)*(1-u))
        for j in range(12):
            for i in range(n):
                v=[textile(i,j),textile(i+1,j),textile(i+1,j+1),textile(i,j+1)]
                uv=[(i*.048,j*.61),((i+1)*.048,j*.61),((i+1)*.048,(j+1)*.61),(i*.048,(j+1)*.61)]
                m.quad(*v,'VSuede','9d6952' if j==0 else 'c6ac90',uv,front=R.y)
                m.quad(*v,'VSuede','c0ae92',uv,front=tuple(-a for a in R.y))
        for i in range(12):
            b(sg*(2.623+.117*i),.474,2.713,.027,.022,.071,'VBrass','b79461')
    # Work area. CAD and sound editors are the same displays as the real kit in HQ.
    b(.0,1.206,.762,3.546,.861,.069,'VOak','d7a976',.021)
    solid(w,(0,1.21,.402),(3.521,.813,.804),R)
    for x in (-1.517,1.517):
        b(x,1.171,.358,.403,.734,.713,'VShade','806d59',.014)
        for j in range(3):
            b(x,1.551,.141+.213*j,.37,.048,.201,'VOak','ba987a',.009)
            b(x,1.58,.173+.213*j,.139,.027,.014,'VBrass','b99b79')
    b(0,1.364,.802,1.261,.451,.008,'VHide','414248',.004)
    Front=here(R,(0,1.093,.798),180)
    display(m,Front,(0,.071,0),1.046,6)
    display(m,here(Front,(.953,-.051,0),-21.),(0,0,0),.724,0)
    speaker(m,Front,(-.839,.069,0),1.08)
    speaker(m,Front,(1.473,.096,0),1.04)
    keys(m,Front,(0,-.343,.015),'e2d4b7',1.09)
    Front.box(m,(-.378,-.358,.032),(.063,.113,.041),'VPlastic','bdc5c7',bevel=.018)
    # Twin-stick remote cradle. Two pilot lamps and a movable thumb cap.
    def console(F):
        F.box(m,(0,0,.018),(.258,.131,.036),'VPlastic','252c31',bevel=.015)
        F.box(m,(0,0,.038),(.082,.052,.005),'VLace','6ce2ed')
        for s in [-1.,1.]:
            F.box(m,(s*.104,-.036,.032),(.052,.157,.056),'VPlastic','e2d7c5',bevel=.022)
            for h,r,M,c in [(.049,.026,'VPlastic','415359'),(.058,.01,'VInox','82898e'),(.069,.018,'VPlastic','151c21')]:
                F.tube(m,(s*.075,0,h),(s*.075,0,h+.01),r,M,c,20)
            for i in (-1.,1.):F.tube(m,(s*.063+i*.013,.042,.035),(s*.063+i*.013,.042,.041),.006,'VLace','eea542' if i==1 else '57fff5',14)
    console(here(Front,(-.764,-.342,.004),16.))
    cup(m,Front,(-1.17,-.236,0),.127,'eae2d3')
    obj('Angle',(1.458,1.103,.8),141,.711)
    obj('Notes',(-1.212,1.453,.797),15,.63)
    obj('Tape',(-1.794,.164,.699),191,.764)
    obj('Flower',(1.877,.188,.699),18,.44)
    obj('Foliage',(-3.265,1.58,0.),55,.84,.53)
    # Warm reading corner, listening chair and low table. Central aisle is clear.
    obj('Soft',(-3.129,3.16,.01),109,.923,.64)
    obj('Seat',(-2.276,3.823,.01),16,.67,.65)
    obj('Bench',(3.222,3.59,.01),-90,.844,.76)
    obj('Table',(2.097,3.755,.012),-90,.76,.56)
    obj('Foliage',(3.133,1.529,0.),21,.87,.49)
    b(2.733,3.621,.006,2.359,3.516,.011,'VSuede','b77b62',.004)
    for i in range(5):
        b(2.734,2.055+i*.017,.013,2.228,.009,.003,'VSuede','ebd6a9',.0)
    # Record shelves with irregular stacks, books, equipment and cove lighting.
    ra=random.Random(47009)
    for i in range(3):
        x=1.221+i*1.047
        b(x,6.622,1.217,1.027,.485,2.433,'VShade','847462',.007,True)
        for j in range(5):
            h=.296+j*.426
            b(x,6.373,h,.949,.051,.375,'VOak','ac8056')
            b(x,6.341,h-.194,.972,.219,.041,'VOak','bf9170')
            b(x,6.346,h+.17,.868,.026,.009,'VOpal','ffbe72')
            base=x-.38
            if j==2 and i==1:
                obj('Tape',(x,6.238,h-.172),0,.89);continue
            for n in range(8+int(ra.random()*10)):
                d=ra.uniform(.021,.071);bh=ra.uniform(.217,.341)
                b(base+d*.5,6.271,h-.173+bh*.5,d,.235,bh,'VSuede',ra.choice(['c4c4ac','b9614c','544336','d5b469','365760','57483b','483843','ead2a1','5b6b57']),.002)
                b(base+d*.5,6.149,h-.133,d*.842,.006,.007,'VBrass','dfc793',.001)
                base+=d+.003
    obj('Pendant',(2.777,3.321,2.024),-11,.708)
    # Entry, private plaque, digital intercom and floor guide.
    b(-2.12,6.872,1.116,1.407,.199,2.336,'VShade','806856',.019)
    b(-2.12,6.766,1.089,1.169,.044,2.17,'VOak','a28b78',.008)
    b(-2.575,6.729,1.067,.09,.047,.272,'VInox','1f1d23',.011)
    b(-2.494,6.686,1.063,.181,.055,.028,'VInox','baaa94',.006)
    b(-2.12,6.708,1.706,.674,.051,.227,'VShade','292928',.016)
    label(m,R,(-2.12,6.678,1.712),'1103',.129,'eaddb1',lit=True)
    b(-1.17,6.901,1.232,.143,.098,.226,'VPlastic','362f2c',.008)
    b(-1.17,6.842,1.264,.111,.017,.094,'VOpal','52bdcb',.004)
    b(-2.067,6.223,.009,1.183,.765,.018,'VSuede','5e6764')
    for j in range(4):b(-.363+.222*j,6.823,1.355,.113,.193,2.711,'VOak','bc9b78',.006)
    for h in (.07,2.572):b(0,6.787,h,8.19,.067,.029,'VBrass','c7aa73')
    # Local screen bounce, cool spill from the window and directional practicals.
    lit(w,(.034,1.167,1.315),(.03,2.83,1.363),201,3.832,'83d6ff',[1.496,.42],False,R)
    lit(w,(.477,.565,2.447),(-.42,3.105,.287),399,6.94,'a3ccff',[3.55,1.35],True,R)
    lit(w,(1.432,1.152,1.504),(.51,1.46,.771),188,2.81,'ffc48a',None,True,R,46,.062)
    for x,y,v in [(-2.14,5.36,482),(-2.848,2.43,391),(2.822,3.276,425),(.63,4.75,548)]:
        R.tube(m,(x,y,2.83),(x,y,2.88),.118,'VBrass','c19e77',26)
        R.tube(m,(x,y,2.824),(x,y,2.831),.081,'VOpal','ffe9bd',28)
        lit(w,(x,y,2.71),(x-.41,y+.08,.48),v,4.91,'ffcb99',None,True,R,56,.063)
    lit(w,(-1.941,4.466,2.25),(.016,1.946,1.251),322,5.494,'ffd09b',[.76,1.631],False,R,51)
    lit(w,(2.93,2.983,2.41),(1.01,4.04,.639),349,6.012,'ffb782',[1.23,.632],True,R,55)
    w.freeze(m)
    view(w,'Home',(-2.199,5.513,1.594),(.061,1.695,1.354),69,R)
    view(w,'Pilot',(.713,2.663,1.413),(-.117,1.106,1.229),61,R)
    view(w,'Room',(1.388,1.157,1.543),(-.51,5.372,1.336),72,R)
    # Residential lobby and postboxes next to the pedestrian side of Cangbai.
    x=151.424;y=upfar(x)+3.831
    E=Frame((x,y,up_kerb(x)),-7.154)
    m=w.mesh('EchoEntry','Public',origin=E.pt(0,1.,1.6))
    def ext(x,y,z,l,d,h,mat,c,r=0.,s=False):
        box(m,(x,y,z),(l,d,h),mat,c,r,s,E)
    ext(0,4.799,-.198,7.76,13.572,.397,'VTerra','c4b69c',0,True)
    ext(0,4.222,1.695,6.981,8.167,3.39,'VChalk','b9a48f',0,True)
    ext(0,.107,1.336,1.901,.109,2.672,'VShade','4c4743',.016)
    ext(0,-.768,2.891,6.947,2.172,.181,'VShade','4d4b48',.014,True)
    ext(0,-1.851,2.858,6.961,.046,.057,'VOpal','ffce8c')
    for s in [-1.,1.]:
        ext(.447*s,.012,1.282,.873,.109,2.564,'VInox','6a6162',.01)
        ext(.447*s,-.049,1.736,.486,.044,1.048,'VPane','28343a',.004)
        ext(.17*s,-.104,1.079,.032,.041,.519,'VBrass','d5a773',.008)
        ext(3.237*s,-.298,1.462,.372,.811,2.902,'VOak','75533c',.03,True)
        for i in range(4):
            for j in range(3):
                xx=s*(1.394+i*.423)
                ext(xx,.049,.793+j*.291,.411,.204,.28,'VInox','726659',.008)
                ext(xx,-.054,.836+j*.291,.269,.018,.031,'VShade','241f21')
                ext(xx+.113,-.061,.729+j*.291,.021,.024,.023,'VBrass','ceaf7b')
    ext(1.013,-.016,1.36,.117,.139,.352,'VPlastic','181a23',.016)
    ext(1.013,-.098,1.392,.08,.027,.093,'VOpal','62cfef')
    ext(0,-1.886,3.156,4.491,.133,.523,'VOak','533627',.019)
    label(m,E,(0,-1.959,3.161),'沧白路     住宅入口',.269,'ffe2b2',lit=True)
    lit(w,(0,-1.604,2.703),(0,.073,1.06),551,4.474,'ffc887',[2.45,.295],True,E)
    w.freeze(m)
    view(w,'HomeEntry',(-.17,-7.574,1.66),(.29,.331,1.926),67,E)
    assert len(w.play['lifts'])==5
    w.play['lifts']+=[dict(id=11,title='沧白路 · 住宅入口',p=list(E.pt(0,-1.195,0)),yaw=-97.154),
                       dict(id=11,title='回声电台的家',p=list(R.pt(-2.107,5.798,0)),yaw=-69.)]
    w.play['home']=dict(p=list(R.pt(.047,2.417,0)),yaw=-90.73,terminal=list(R.pt(.0,1.216,1.141)),
        parked=[32.032,108.368,138.75405],osm='809713472')
    print('Home',w.play['home'],flush=True)

