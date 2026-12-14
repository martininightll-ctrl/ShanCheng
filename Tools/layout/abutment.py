"""Stone fenestration above the western stair, checked against N03, N04 and D05.
All curtain wall returns follow consecutive WGS84 OSM exterior vertices."""
from craft import *
from facades import ascender

def terrace_bays(w,t,m,F,L,seed,c,hi):
    r=random.Random(seed)
    height=t['h'];step=t['pitch'];n=t['n']
    count=max(1,round(L/5.329));bay=L/count
    if L<.5:return
    # Broad piers frame groups of four or five narrow window lights. A narrow,
    # interrupted reflection returns under the canopy above the clerestory.
    for j in range(count+1):
        x=j*bay
        F.box(m,(x,-.185,height/2),(.794,.563,height+.233),'WashedStone',tone('eac59e',1.,87),omit='BD')
        for sign in (-1,1):
            F.box(m,(x+sign*.359,-.501,height/2),(.064,.086,height),'RibStone',tone('ffe8c9',1.,59),omit='BD')
        for i in range(n):
            F.box(m,(x,-.501,i*step+.193),(.816,.145,.312),'WashedStone',tone('ecdaaa',1.,84),omit='B')
            grade=.232 if i%2 else .492
            if L>3:ascender(m,F,x,-.553,i*step+.321,.599,step-.402,grade,'RibStone',True)
        if j==count:break
        for i in range(n):
            z=i*step; end=z+step
            F.box(m,(x+bay*.5,-.212,z+.526),(bay,.312,1.013 if i<n-1 else .756),'WashedStone',tone('d3b997',1.,65 if i%2 else 59),omit='B')
            F.box(m,(x+bay*.5,-.322,z+.838),(bay,.175,.057),'Bronze','c3ad84',omit='B')
            q=max(2,round((bay-.858)/.925))
            for k in range(q):
                a=x+.436+k*(bay-.872)/q;b=a+(bay-.872)/q
                if b-a<.145:continue
                color=r.choice(['423a43','34303e','3f3940','393640','302d39','42373a','3e3a46'])
                lit=r.random() <(.59 if i==n-1 else .163)
                if lit:color=r.choice(['cdd5cf','e4b17d','cebdac','a0a9c6'])
                lo=z+(1.016 if i<n-1 else .823)
                F.quad(m,a,b,lo,end-.17,-.105,'Office' if lit else 'Glass',tone(color,1.,r.randint(40,93)))
                F.box(m,(a,-.182,(lo+end)/2),(.054,.163,end-lo),'Metal','645444',omit='B')
                F.quad(m,a,b,end-.818,end-.746,-.179,'Enamel','79694e')
                if i==n-1:
                    F.box(m,((a+b)*.5,-.208,end-.289),((b-a)*.719,.144,.072),'Lamps',tone('ffc880',1.,154 if k%2 else 174))
        F.box(m,(x+bay*.5,-.52,height+.042),(bay,.943,.314),'WashedStone',tone('ffddac',1.,137),omit='B')
        F.box(m,(x+bay*.5,-.945,height-.182),(bay,.123,.101),'Trace',tone('ffbd78',1.,89),omit='B')
def lantern_bays(w,t,m,F,L,seed,c,hi):
    from curtainwall import inside
    # Four-bay round-headed openings on the pale western building.
    r=random.Random(seed)
    n=t['n'];h=t['h'];pitch=h/n;count=max(1,round(L/4.692));dx=L/count
    for j in range(count):
        x=(j+.5)*dx
        radius=min(dx*.301,1.297)
        for i in range(n):
            base=i*pitch
            c0=base+pitch-1.165
            spring=min(.91,radius*.84)
            inter=.144 if i<n-2 else .177
            side=radius+.14
            for orientation in (-1,1):
                F.box(m,(x+orientation*(dx*.5+radius)*.50,-.177,base+pitch*.5),
                    ((dx*.5-radius)+.06,.297,pitch+.019),'WashedStone',tone('f7e5c8',1.,93+i),omit='BTD')
            on=r.random()<.183
            inside(m,F,x-radius,x+radius,base+.459,c0+.913,-.094,16+(i*23+j*7+seed)%16,
                tone('ffe1b2' if on else 'b9b3ab',1.,138+(i+4*j)%68 if on else 16+(i*9+j*7)%21))
            F.quad(m,x-radius,x+radius,c0-.14,c0-.072,-.153,'Anodised','756a5a')
            F.box(m,(x,-.154,c0-.652),(.064,.167,1.742),'Metal','866045',omit='B')
            F.box(m,(x,-.367,base+.433),(radius*2+.145,.452,.312),'RibStone',tone('ffcf96',1.,71),omit='B')
            F.box(m,(x,-.433,base+.54),(radius*2+.183,.413,.077),'Soffit',tone('efcfac',1.,62),omit='B')
            for s in [-1.,1.]:
                ux=x+s*(radius+.014)
                F.box(m,(ux,-.332,(c0+base+.511)*.5),(.147,.218,c0-base-.51),'WashedStone',tone('edce94',1.,94),omit='B')
                ascender(m,F,ux,-.451,base+.537,.251,max(.109,c0-base-.498),.756 if i%5 else .612,'RibStone',True)
            for k in range(12):
                a=pi*k/12.;b=pi*(k+1)/12.
                xa=x+radius*cos(a);xb=x+radius*cos(b);za=c0+spring*sin(a);zb=c0+spring*sin(b)
                m.quad(F.pt(xa,-.339,za),F.pt(xb,-.339,zb),F.pt(xb,-.339,base+pitch+.066),F.pt(xa,-.339,base+pitch+.066),
                    'WashedStone',tone('ffe8c4',1.,62),front=F.front())
                F.beam(m,(xa,-.401,za),(xb,-.401,zb),.195,'WashedStone',tone('ebdfca',1.,106),inter)
                glow_line(m,F.pt(xa,-.492,za),F.pt(xb,-.492,zb),.036,r.randint(26,53),'ffedc2','Filament')
        for yy in (-.436,-.621):
            F.box(m,(x,yy,h-.116),(dx,.196,.282),'RibStone',tone('ece097',1.,121),omit='B')
    F.box(m,(L*.5,-.371,h+.163),(L+.22,.943,.273),'ColdTube',tone('c2e7eb',1.,156),omit='B')
    if L>8:
        F.box(m,(L*.5,-.175,h+1.331),(L-.568,.355,2.441),'Metal','395051',omit='B')
        text(m,F.pt(L*.5,-.428,h+1.412),'行舟客舍',1.815,'a6e6ff',2,F.angle,width=min(9.1,L-.931),mat='Signs')
        for i in range(max(1,round(L/4.7))):
            x=L*(i+.5)/max(1,round(L/4.7))
            F.box(m,(x,-.594,h+.413),(.617,.266,.243),'Anodised','ae9685')
            F.quad(m,x-.259,x+.259,h+.391,h+.516,-.738,'Lamps',tone('94bafe',1.,152))
            if i%2==0:
                w.light(F.pt(x,-1.617,h+.261),'9cc8ff',1870.,11.176,F.pt(x,.079,h-4.916),36.,18.,.369,False,'Hills')

