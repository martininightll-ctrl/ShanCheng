from lettering import *
import re
def hud(w):
    allchars=set(chr(x) for x in range(33,127))
    allchars.update('度°印章已完成赶路委托·街坊：？！。，“”')
    def take(t):
        if isinstance(t,str):
            for c in t:
                if ord(c)>=128 and not c.isspace():allchars.add(c)
        elif isinstance(t,list):
            for x in t:take(x)
        elif isinstance(t,dict):
            for v in t.values():take(v)
    take(w.play)
    code=root/'Project/ShanCheng/Source/ShanCheng'
    for p in sorted([*code.glob('*.cpp'),code/'SCMidnightUI.inl',code/'SCLookUI.inl',code/'SCLook.inl']):
        take(p.read_text(encoding='utf8'))
    letters0=sorted(allchars)
    side=2048
    cell=next(c for c in (64,60,56,52,48) if (side//c)**2>=len(letters0))
    atlas=GlyphAtlas(side,side,cell)
    for c in letters0:atlas.cell(2,c)
    atlas.save('StreetText')
    font=rel(stage/'StreetText.png')
    if font not in w.ui:w.ui.append(font)
    table=dict(glyphs=''.join(letters0),w=side,cols=side//cell,cell=cell,file=font)
    w.play['ui']=table
    (root/'Logs/glyphs.json').write_text(json.dumps(table,ensure_ascii=False,indent=2),encoding='utf8')
    print('HUD',len(allchars),'glyphs',cell,flush=True)
if __name__=='__main__':
    w=World('overlay')
    w.play=json.loads((stage/'story/manifest.json').read_text(encoding='utf8'))['play']
    hud(w)
