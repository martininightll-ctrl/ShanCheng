"""Small restaurant props visible above the counter and on the working tables.
Original geometry in metres. Food portions are tied to a 48 cm hotpot and 25 cm platter."""
from craft import *
def seasoning(m,p,rng):
    z=(p[2]+.1361)
    for i in range(76):
        a=rng.random()*pi*2;d=.199*sqrt(rng.random())
        x,y=d*cos(a),d*sin(a)
        if abs(abs(x)-.076)<.01 or abs(abs(y)-.076)<.01:continue
        l=rng.uniform(.022,.059)
        t=rng.uniform(0,360)
        if min(abs(abs(x)-.076),abs(abs(y)-.076))<.023:t=90 if abs(abs(x)-.076)<abs(abs(y)-.076) else 0
        Q=Frame((p[0]+x,p[1]+y,z+rng.uniform(-.0015,.0036)),t)
        c=rng.choice(['66140b','922514','8f210b','541307','6c0f0c','b2280e','952d09','762012','8d1808'])
        turn=rng.choice([-1.,1.])
        edge=[]
        n=14
        for j,(f,r) in enumerate([(-.5,.0051),(-.439,.0068),(-.383,.0062),(-.31,.0068),(-.23,.0063),(-.13,.0065),(.01,.0051),(.14,.0058),(.23,.0045),(.324,.0039),(.421,.0033),(.487,.0012),(.522,.00043)]):
            pt=Q.pt(l*f,.017*(f*f-.043)*turn,.0026*sin(4.1*f)+.0031*f*f)
            ring=[]
            for k in range(n):
                s=pi*2*k/n
                r0=r*(1.+.108*sin(4*s+2.38*f))*(.91+.135*rng.random())
                ring.append(add(pt,(Q.y[0]*cos(s)*r0,Q.y[1]*cos(s)*r0,sin(s)*r0)))
            if edge:
                for k in range(n):
                    b=k-1
                    m.quad(edge[b],edge[k],ring[k],ring[b],'ChilliSkin',tone(c,.84+.28*rng.random()),front=sub(ring[k],pt))
            else:
                m.orb(pt,(.0048,.0048,.0038),'ChilliSkin','4b1008',10,6)
                if rng.random()<.69:
                    m.tube(pt,Q.pt(-l*.561,.004*turn,.0034),.0029,'ChilliSkin','8c6119',8,.00162)
                    m.tube(Q.pt(-l*.561,.004*turn,.0034),Q.pt(-l*.735,.001,.006),.00143,'ChilliSkin','826024',7,.00076)
            edge=ring
    # Each cell has a different ingredient, the central square boils clear.
    for x,y in [(-.129,.117),(.123,-.099),(.113,-.154),(-.045,.139),(.159,.104)]:
        b=rng.uniform(.0164,.0202)
        m.orb(add(p,(x,y,.134)),(b*1.31,b,b*.96),'ChilliSkin','dbb075',18,13)
    for x,y,a,h,cl in [(.126,.011,87,.049,'746315'),(-.116,-.101,33,.098,'813519'),(.033,-.126,103,.084,'655012'),(-.107,.034,26,.073,'8e450c')]:
        F=Frame(add(p,(x,y,.1328)),a)
        # A softened bay leaf. Curved in both directions and partly submerged.
        last=None
        for j in range(13):
            t=j/12
            r=.019*sin(t*pi)**.767+.00004
            pt=(h*(t-.5),.01*sin(t*pi),.016*sin(t*pi)-.0049)
            row=[F.pt(pt[0],pt[1]+k*r,pt[2]+r*abs(k)*(.21+.07*cos(t*14))+.002*k*sin(7*t)) for k in (-1,-.47,0,.47,1)]
            if last:
                for k in range(4):m.quad(last[k],row[k],row[k+1],last[k+1],'ChilliSkin',tone(cl,.849+.17*sin(t*pi)),front=(0,0,1))
                m.tube(last[2],row[2],.00068,'ChilliSkin','aa7931',6,caps=False)
                for k in (0,4):m.tube(last[2],row[k],.00038,'ChilliSkin','7a5321',5,caps=False)
            last=row
    # A few bean skin rolls with folded crenellations.
    for x,y,a in [(-.113,-.04,26),(-.176,-.026,11),(-.128,.022,27),(.045,.152,91),(.122,.061,178)]:
        F=Frame(add(p,(x,y,.139)),a)
        last=None
        for k in range(22):
            f=k/21
            r=.0237
            row=[F.pt((f-.5)*.061+.006*sin(j*.91),r*(j-3)/3,.0069+.0062*cos(f*19.72+.17*j)+sin(j*.83)*.003-.006*abs((j-3)/3)) for j in range(7)]
            if last:
                for j in range(6):
                    m.quad(last[j],row[j],row[j+1],last[j+1],'ChilliSkin',tone('b88036',rng.uniform(.852,1.074)),front=(0,0,1))
            last=row
    for i in range(693):
        a=rng.random()*pi*2;d=.215*sqrt(rng.random())
        q=add(p,(d*cos(a),d*sin(a),rng.uniform(.1351,.13655)))
        if i<186:
            k=rng.uniform(.00181,.00346)
            m.orb(q,(k,k,k*.68),'ChilliSkin',rng.choice(['43200d','57240f','552b0f','8c3616','301507','2f1811']),8,6)
        elif i<259:
            f=Frame(q,rng.random()*360.)
            f.tube(m,(-.0023,0,0),(.0026,.0015,.002),.00291,'ChilliSkin',rng.choice(['ddbf80','da912c','b3561c','b68f33']),7,.00204)
        else:
            b=rng.uniform(.00126,.00445)
            m.orb(q,(b,b*.87,.00142),'Broth',rng.choice(['8e2408','813508','ba4a0e','782008','b03b04']),7,4)
def rolled(m,F,rng):
    # Ribbons of marbled beef rolled into hollow tubes. No end caps.
    length=rng.uniform(.088,.101)
    angle=rng.random()*2*pi
    last=None
    n=58
    z=rng.uniform(.0161,.0191)
    fat=(.21+rng.random()*.4)
    for j in range(17):
        t=j/16.
        y=(t-.5)*length
        col0='a22a25' if rng.random()<.73 else '8b2420'
        row=[];colors=[]
        for i in range(n):
            u=i/(n-1)
            a=angle+u*pi*4.53
            r=(.0075+(z-.0075)*u)*(1.+.071*sin(3.*a+3.675*t)+.044*cos(6.57*a-t))
            row.append(F.pt(cos(a)*r,y+.0021*sin(4*a+t)+.00117*cos(a*2.-4.29*t),sin(a)*r))
            stripe=t+.047*cos(7.71*u+4.31*t)+.011*sin(47.1*u)
            c='d69482' if abs(stripe-fat)<.046 or abs(stripe-.84)<.057 else 'd08174' if abs(stripe-.1)<.04 else col0
            colors.append(col(tone(c,.934+.047*sin(116*u+21.*t))))
        if last:
            for i in range(n-1):
                m.quad(last[i],row[i],row[i+1],last[i+1],'Beef','ffffff',colors=[old[i],colors[i],colors[i+1],old[i+1]],front=sub(row[i],F.pt(0,y,0)))
        if j in (0,16):
            for i in range(n-1):
                m.tube(row[i],row[i+1],.00141,'Beef','bb6455' if (i//8)%3 else 'ddb395',5,caps=False)
        last=row;old=colors
def platter(m,p):
    rng=random.Random(66138+round(p[0]*1000))
    G=Frame(p,4.79 if p[0]>0 else -2.71)
    G.box(m,(0,0,.009),(.237,.141,.018),'Enamel','37312f',bevel=.0061)
    G.box(m,(0,0,.016),(.253,.157,.014),'SteelPot','61534c',bevel=.005)
    G.box(m,(0,0,.023),(.231,.134,.004),'Enamel','211d1c',bevel=.0018)
    for j in range(6):
        x=-.096+.0386*j
        rolled(m,Frame(G.pt(x,rng.uniform(-.008,.008),.041),G.angle+rng.uniform(-6.83,6.83)),rng)
    for j in range(3):
        rolled(m,Frame(G.pt(-.0778+.0386*j,-.01,.071),G.angle+rng.uniform(-3.,3.)),rng)
    for j in range(47):
        t=rng.uniform(.047,.107);v=rng.uniform(-.049,.04)
        q=G.pt(t,v,.0585-.005*(.5+.5*cos(t*15.87)))
        r=rng.uniform(.0017,.0036)
        m.tube(q,add(q,(.004,.001,.0021)),r,'ChilliSkin',rng.choice(['3a641e','6e8c2d','9ab03f','31641b']),9,r*.94,False)


def nozzle_garnish(m,F):
    """A thin film of pepper, seeds, cut scallion rings and surface bubbles.
    The inner radius leaves the moving spider and noodles room to drain."""
    rng=random.Random(30725)
    z=.298
    for i in range(22):
        a=2*pi*(i+rng.uniform(-.218,.192))/22.
        r=rng.uniform(.151,.221)
        G=Frame(F.pt(r*cos(a),r*sin(a),z),degrees(a)+rng.uniform(48,131))
        h=rng.uniform(.013,.026)
        phase=rng.uniform(0.,6.2832)
        c=rng.choice(['851608','971300','661509','801c07','882309','6d1107'])
        old=None
        for j in range(11):
            s=(j-5)/5.
            d=.00489*(.853+.187*cos(3.11*s))*(1.-.88*max(0.,s)**1.66)
            point=G.pt(s*h,.0036*sin(s*3.21+phase),.00341+.0029*cos(s*6.+phase))
            this=[]
            for k in range(10):
                alpha=k*pi*.2
                q=d*(.957+.11*sin(j*.85+k*3.))
                this.append(add(point,add(mul(G.y,q*cos(alpha)),(0.,0.,q*sin(alpha)))))
            if old:
                for k in range(10):
                    m.quad(old[k-1],old[k],this[k],this[k-1],'ChilliSkin',tone(c,rng.uniform(.87,1.06)),front=sub(this[k],point))
            else:
                m.orb(point,(.0038,.0039,.0041),'ChilliSkin','771903',9,6)
                m.tube(point,add(point,mul(G.x,-.0066)),.00163,'ChilliSkin','694917',7,.00066)
            old=this
    for j in range(107):
        a=rng.uniform(0,2*pi);r=rng.uniform(.141,.239)
        z0=z+rng.uniform(.00004,.0015)
        p=F.pt(r*cos(a),r*sin(a),z0)
        if j<41:
            theta=rng.uniform(0.,360.)
            g=Frame(p,theta)
            w=rng.uniform(.00221,.00543)
            h=rng.uniform(.0026,.0055)
            roller(m,p,w,h,[(.0,.842),(.83,1.),(1.,.964),(1.,.664),(.83,.61),(.0,.52)],'ChilliSkin',rng.choice(['688939','92a94e','345515','adbe74','84a324']),12)
        else:
            k=rng.uniform(.0012,.00314)
            m.orb(p,(k,k*.73,k*.628),'ChilliSkin',rng.choice(['c69558','bda359','47170f','33110c','864022','e4ad53']),9,5)
    for j in range(43):
        angle=rng.uniform(0.,2*pi);r=rng.uniform(.061,.237)
        for ii in range(rng.randint(4,11)):
            q=angle+rng.uniform(-.068,.074);d=min(.241,r+rng.uniform(-.011,.013))
            p=F.pt(d*cos(q),d*sin(q),z+.0003)
            k=rng.uniform(.00096,.00291)
            m.orb(p,(k,k,k*rng.uniform(.263,.732)),'Broth',rng.choice(['713609','70290e','9a3b11','992400','a54e13','bb6b19']),7,4)

