"""Fixtures referenced against the oblique and frontal studies (N04/N08/D14/D16).
Building extents, storeys, paths and the ground-floor shop sequence do not change."""
from craft import *
from lettering import plaque,shops
def fascia(m,F,x,y,z,width,ht,word,font,hot):
    # Recessed enamel tray with a projecting frame, rim light on two edges
    # and a pair of bent support bars returning to the existing timber wall.
    hue=['74221a','77291d','841c09','321419','5b160b'][hot%5]
    for i in [-1,1]:
        u=x+i*width*.398
        F.box(m,(u,(y-.09)*.5,z+.026),(.063,abs(y+.09)+.019,.082),'Metal','35221e',omit='BD')
        F.box(m,(u,y+.007,z-.026),(.085,.239,.328),'Metal','50362e',omit='BD')
    F.box(m,(x,y+.055,z),(width+.08,.086,ht+.08),'Lacquer','a47c53',omit='B')
    plaque(m,F.pt(x,y,z),width,ht,word,font,F.angle,hue,'ffd28b' if hot%3 else 'ff882f','d57230',False,False)
    F.quad(m,x-width*.49,x+width*.49,z-ht*.47,z+ht*.47,y-.069,'Diffuse',tone('fa2706' if hot%4!=3 else 'd65111',1.,209))
    for sign in (-1,1):
        F.box(m,(x,y-.082,z+sign*(ht/2-.028)),(width-.042,.038,.027),'Lamps',tone('ff8924' if hot%2 else 'ffd34b',1.,129),omit='B')
        F.box(m,(x+sign*(width/2-.025),y-.084,z),(.038,.035,ht-.088),'NightSconce','ffab49',omit='B')

def nightwork(w,m,F,code,seed,mx,z0,pitch,n,d):
    if code in ('F01','F02','F03','F04','F05','F07','F09','F10','F12','F13','F14','F15','F17','M01','M02','M05','M09','M13','U02'):
        # Tier entries matched to the photos. Dark wood remains visible between the lit sign bands.
        groups={'F02':[(1,-.31,18),(1,.114,26),(2,.204,2)],'F03':[(1,-.277,16),(1,.222,7),(2,-.19,4),(2,.23,10)],
         'F04':[(1,.037,5),(2,.215,21)],'F05':[(1,-.238,24)],'F07':[(2,-.05,31)],'F09':[(1,.241,0),(1,-.224,6)],
         'F10':[(1,.241,29)],'F12':[(1,-.234,17),(1,.226,19)],'F13':[(2,.011,9)],'F14':[(1,.126,11)],
         'F15':[(1,.227,20)],'F17':[(1,.201,23)],'M01':[(1,-.176,12)],'M02':[(1,.041,22),(2,.241,30)],
         'M05':[(1,-.12,21)],'M09':[(1,-.251,14)],'M13':[(1,-.201,23)],'U02':[(1,.256,0)]}
        for floor,position,recipe in groups.get(code,[]):
            n0=seed*31+recipe*23+floor*11
            ht=.527 if code[0]=='F' else .714
            width=min(mx*.383,2.27+ht*(.27+(n0%6)*.074))
            z=z0+pitch*(floor+.714 if code[0]=='F' else floor+.661)
            y=-.521 if code[0]=='F' else -.65
            word,font=shops[recipe][0],shops[recipe][2]
            fascia(m,F,mx*position,y,z,width,ht,word,font,n0)
            if code in ('F02','F03','F04','F09','F12'):
                w.light(F.pt(mx*position,y-.362,z+.24),'ff5625',126,2.02,F.pt(mx*position,-.044,z-.51),inner=46,outer=72,source=.32,group='Retail')
    # Lantern rows at the second and fourth floors. Each lamp is a separate
    # ribbed assembly with a yoke and cord from the actual projecting beam.
    if code in ('F02','F03','F05','F10','F15'):
        z=z0+pitch*(2. if code!='F05' else 3.)-.358
        F.box(m,(0,-.789,z),(mx-.069,.182,.168),'Lacquer','8c512e',omit='B')
        count=round(mx/1.11)
        for k in range(count):
            u=mx*((k+.5)/count-.5)
            F.place(w,'Lantern_1' if code=='F10' else 'Lantern_0',(u,-.826,z-.052),1.047+.061*sin(k*23.24))
            if k%3==0:F.box(m,(u,-.39,z),(.104,.764,.109),'Beam','a37046',omit='B')
    if code in ('F02','F03','F05','F07','F09','F10','F12','F14','F15','M13'):
        for s in [-1.,1.]:
            xx=mx*s*.289
            z0s=z0+pitch+.38
            w.light(F.pt(xx,-1.82,z0s),'ffb148',1397 if code in ('F02','F03') else 1058,
                6.97,F.pt(xx,-.125,z0s+2.77),inner=21,outer=47,source=.16,group='Arch')
    if code in ('F02','F03','F04','F15','M11','U02'):
        z=z0+pitch*n-.39
        for x1 in [-.328,0,.328]:
            w.light(F.pt(mx*x1,-1.03,z),'ffb758',838,5.14,F.pt(mx*x1,-.123,z-2.27),inner=31,outer=61,source=.149,group='Arch')
    if code in ('F04','F09','F11','M08','M11'):
        # D14/D16 stepped parapet and roof ornaments.
        v=z0+n*pitch
        for s in (-1,1):
            x=s*(mx*.5-.19)
            F.box(m,(x,-.382,v-.419),(.241,.266,.267),'Bronze','785123',omit='B')
            F.box(m,(x,-.443,v-.321),(.126,.232,.143),'Warm','ffc84c',omit='B')
            if code in ('F11','M11'):
                for k in range(3):
                    F.place(w,'Lantern_1',(x,-.681,v-.436-.64*k),1.106)

