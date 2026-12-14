"""Casting variants, no independent art. Each uses the game rig, textures and expression tracks."""
from pathlib import Path
# Source topologies, interpolation, groom, brow, optical centre, head contour, hair, shirt band
CAST={
'A':('Cameron','Mikel',.417,'S_SweptUp','M_Messy',(.107,1.689),(.964,1.,1.018),'251e1b','18222d'),
'B':('Victor','Mateo',.401,'S_Clean','M_Natural',(.107,1.689),(.963,.987,.988),'19181a','18222d'),
'C':('Kelvin','Mikel',.498,'S_BrushCut','L_Shaded',(.107,1.689),(.988,.998,.984),'181417','18222d'),
'D':('Mateo','Aoi',.398,'S_Casual','M_Messy',(.107,1.689),(.948,1.,1.003),'261f1d','18222d'),
'E':('Trey','Cameron',.447,'S_SweptUp','M_Natural',(.107,1.689),(.948,1.,.992),'4b3428','18222d'),
'F':('Bruce','Mikel',.583,'S_Clean','L_Shaded',(.107,1.689),(.942,1.,1.002),'211a17','18222d'),
'G':('Aoi','Lorenzo',.565,'S_SweptUp','M_Natural',(.107,1.689),(.956,.986,1.009),'1c191c','18222d'),
'H':('Lorenzo','Cameron',.372,'S_Casual','L_Shaded',(.107,1.689),(.947,.988,.985),'30231f','18222d')}
def sculpt(x,y,z,key):
    import numpy as np
    # Stronger chin, straight bridge and defined cheek rather than a round silhouette.
    def s(a):
        a=np.clip(a,0,1);return a*a*(3.-2.*a)
    def g(q):return np.exp(-q*q)
    a=abs(x)
    m=s((y+.078)/.052)
    x*=1.+.076*m*s((-z-.043)/.057)+m*g((z+.078)/.011)*.023
    y+=m*g((z+.103)/.018)*g(x/.037)*.0046
    y+=s((y-.013)/.021)*g(x/.009)*g((z+.017)/.033)*.00224
    if key in (0,6,7,8):
        y+=s((y+.015)/.017)*g((z-.015)/.011)*g((a-.034)/.027)*.00147
        y-=g((z+.053)/.02)*g((a-.055)/.016)*.0021
        lid=g((a-.031)/.017)*s((y+.003)/.011)
        z+=lid*(.00044*g((z-.010)/.004)-.00117*g((z-.0005)/.005)*s((.006-z)/.004))
def build(codes):
    import json,hashlib
    from castfit import FITS,replace_face
    from scancloth import outfit
    from rig import World,stage,rig_file
    from levels import lods
    units=[];mats={}
    out=stage/'CastRoom'
    for code in codes:
        FITS[1]=CAST[code]
        w=World('CastRoom/'+code)
        m,K,W=outfit(w,1)
        replace_face(w,m,K,W,1)
        skin='ComplexionTrial'+code
        m.faces[skin]=m.faces.pop('Complexion01')
        w.mat(dict(w.mats['Complexion01'],name=skin))
        low=lods(w,1,m,K,W)
        rig_file(w,1,m,K,W)
        info=w.play['people'][-1]
        info.update(expressions=m.movement,lods=low,name='Portrait'+code)
        for slot in info['slots']:mats[slot['name']]=w.mats[slot['name']]
        units.append(info)
        print('Candidate',code,CAST[code][:4],m.count,flush=True)
    data=json.loads((stage/'hyc'/'manifest.json').read_bytes())
    data['materials']=list(mats.values())
    data['play']['people']=units
    data['meshes']=[]
    (out/'manifest.json').write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),encoding='utf8')
if __name__=='__main__':
    import sys
    build(sys.argv[1] if len(sys.argv)>1 else 'ABCDEFGH')

