"""Original hand-set packaging graphics for the market counters.
Each texture tile is printed on one face of the packages, never on the
shop as a flat photograph. All designs have a type inventory.
"""
from lettering import glyph_path,stage,resvg_py,json
from math import sin,cos,pi
from pathlib import Path
import random
PRODUCTS=[
 ('桥边','老火锅','牛油底料','bc1914','ffe8b4','401711','鲜香麻辣'),
 ('椒声','油辣子','香辣脆','501712','f6c36a','b82813','慢火熬制'),
 ('梯坎记','小面','豌杂调料','eebc43','331f19','b02313','干溜风味'),
 ('过江','豆干','五香味','292528','f8d58d','b02b14','醇香厚实'),
 ('一筐','花椒','青花椒','136454','f1e7ce','962116','麻香清冽'),
 ('巷北','红油','拌面酱','ee4627','fff7e1','201f23','香辣红亮'),
 ('石板路','麻花','椒盐味','f4d498','481c16','992418','松脆可口'),
 ('南岸','米花糖','黑芝麻','645271','f9e0bc','231c14','手工切片'),
 ('青瓦','椒盐酥','芝麻花生','07606a','fff2d3','883326','现烤点心'),
 ('青瓦','桃酥','酥脆原味','762623','efd599','49402b','慢焙酥香'),
 ('青瓦','红糖饼','糯米馅','d98042','421311','8b211d','烘焙点心'),
 ('青瓦','鲜花饼','玫瑰馅','d7a7aa','432a38','814138','层层起酥'),
 ('石门','桂花茶','桂花乌龙','e7e5c8','374b30','b87730','清香馥郁'),
 ('照江','春茶','高山绿茶','214f44','ead9a6','863c26','山间新茶'),
 ('云隙','茉莉','茉莉花茶','23667b','ecf1dd','20353c','一盏清香'),
 ('江边边','陈皮','橘皮茶','e39e29','2a271b','71402a','开水冲泡'),
 ('涟漪','苏打水','柠檬味','93cdc9','192936','de5539','清爽气泡'),
 ('大河','可乐','汽水','b22118','fbefd4','632623','冰镇畅饮'),
 ('花涧','果茶','青梅味','807735','fff7d9','275644','清甜果香'),
 ('雪峰','矿泉水','饮用水','e6e9ef','174278','3e98aa','甘甜清洌'),
 ('山雨','橘子','汽水','f58a26','fff3d3','166c5d','鲜甜橙香'),
 ('青溪','凉茶','草本饮料','223047','dfad62','ba3428','清新回甘'),
 ('旧城','酸梅汤','乌梅山楂','6d2445','ffe6cd','3f2633','酸甜甘美'),
 ('一颗','豆奶','原味豆奶','f9cf51','bc2d2b','69502a','早餐好味'),
 ('日落','江景','洪崖洞','9d4b35','ffd778','423e4e','山城留影'),
 ('小夏','夜游','嘉陵江','282d54','f0c98a','244361','山城留影'),
 ('山河','两江','山城往事','23445a','f0dab8','903832','重庆纪念'),
 ('晚风','归舟','峡江行','e2c38d','434738','a33420','渝中纪行'),
 ('崖边','山货','香菇','6b2d1f','f3daa8','312523','风干山珍'),
 ('嘉陵','小吃','麻辣味','e9ca64','401515','b91912','经典小食'),
 ('苔痕','茶点','花生酥','218673','fff0ca','ac3923','松脆甜香'),
 ('潮头','手作','糯米糕','257695','f0eddc','243c49','手工糕点')
]
def words(word,x,y,w,h,font,fill,vertical=False,spin=0):
    n=len(word)
    dx=0 if vertical else w/n;dy=h/n if vertical else 0
    a=min(w if vertical else dx,h if not vertical else dy)
    xp=x-(n-1)*dx/2-a/2;yp=y-(n-1)*dy/2-a/2
    s=''.join(glyph_path(font,c,xp+i*dx,yp+i*dy,a,.052) for i,c in enumerate(word) if not c.isspace())
    return f'<g fill="#{fill}" transform="rotate({spin} {x} {y})">{s}</g>'
def wave(col,y,i):
    shape=f'M-32 {y} C127 {y-121-i*4} 241 {y+174} 560 {y-76}'
    return f'<path d="{shape} L534 1026 H-32 Z" fill="#{col}"/>'
def sun(col,x,y,r):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="#{col}"/>'
def leaf(c,x,y,a,s=1.):
    return f'<g transform="translate({x} {y}) rotate({a}) scale({s})"><path d="M0 0 Q0 -52 77 -85 Q77 -8 0 0 Q16 -26 47 -52 Z" fill="#{c}"/></g>'
def blossom(c,x,y,r=36):
    return ''.join(sun(c,x+.78*r*cos(k*2*pi/5.),y+.78*r*sin(k*2*pi/5.),r*.558) for k in range(5))
def mountain(c,y,r):
    ys=[y]
    for i in range(22):
        a=r.randrange(y-117,y+60);ys.append(a)
    s=' '.join(f'{-20+27*i},{z}' for i,z in enumerate(ys))
    return f'<polygon points="{s} 548,1036 -33,1036" fill="#{c}"/>'
def chillies(c,leafc,x,y,a=0):
    return f'<g transform="translate({x} {y}) rotate({a})"><path d="M12 1 C93 19 33 147 141 201 C64 213 -7 115 -14 53 C-20 23 -9 5 12 1" fill="#{c}"/><path d="M-14 31 Q3 -26 51 23 L25 16 L23 25 L8 16 L-2 25 Z M13 11 Q18 -34 37 -41 L45 -33 Q25 -21 21 10" fill="#{leafc}"/><path d="M-3 41 Q6 82 31 120 Q-1 101 -3 41" fill="#ffcc6c"/></g>'
def tile(i,a):
    name,item,sub,bg,fg,third,words2=a
    bx=i%8*512;by=i//8*1024
    r=random.Random(1003+i)
    g=f'<svg x="{bx}" y="{by}" width="512" height="1024" viewBox="0 0 512 1024" overflow="hidden"><rect width="512" height="1024" fill="#{bg}"/>'
    for z in range(13):
        g+=f'<circle fill="none" stroke="#{fg}" opacity=".112" stroke-width="3" cx="{397 if i%2 else 48}" cy="441" r="{51+z*17}"/>'
    if i in range(24,28) or i%4==0:
        g+=sun(fg,123,626,94)+mountain(third,773,r)
        g+=f'<path d="M 0 767 H 512 V 1024 H0 Z" fill="#{third}"/>'
        for j in range(9):
            x=31+52*j;h=r.randrange(27,141)
            g+=f'<path fill="#{third}" d="M{x} 790 V{749-h} h44 V790 Z M{x-7} {749-h} l29 -34 l29 34 Z"/>'
            for y in range(758-h,776,18):
                for u in range(3):
                    if r.random()>.49:g+=f'<rect fill="#{fg}" x="{x+u*12+5}" y="{y}" width="7" height="9"/>'
        for j in range(4):
            g+=f'<path d="M-4 {808+j*11} Q118 {783+j*12} 274 {815+j*12} T556 {794+j*11}" fill="none" stroke="#{fg}" stroke-width="3"/>'
    else:
        g+=wave(third,771,i)
        if i<6 or i in (29,28):
            g+=chillies('94190e' if i%2==0 else 'e73219','195336',167,572,-11)+chillies('ee5120','31591c',244,580,31)
            g+=leaf('467539',158,587,-112,.57)+leaf('347443',229,568,52,.777)
        else:
            g+=sun(fg,252,692,121)
            for q in range(5):
                g+=leaf('48774c',262,717+q*4,q*51+28,.91)
            g+=blossom('e9b35c' if i%2 else third,230,697,70)
            g+=sun(bg,230,697,16)+blossom(bg,356,649,31)
    pad=(i%4)*4+22
    g+=f'<rect x="{pad}" y="52" width="{512-2*pad}" height="921" fill="none" stroke="#dbac5e" stroke-width="4"/>'
    g+=f'<rect x="{pad+9}" y="61" width="{494-2*pad}" height="903" fill="none" stroke="#dbac5e" stroke-width="2"/>'
    if i%3==2:
        g+=sun(fg,257,313,197)+words(item,257,319,175,326,0,bg,True)
        g+=f'<rect x="116" y="531" width="280" height="69" rx="19" fill="#{bg}"/>'
        g+=words(sub,256,567,257,59,2,fg)
        g+=words(name,443,154,39,124,1,fg,True)
    elif i%3==0:
        g+=words(item,221,326,204,469,0,fg,True)+words(name,391,202,61,149,1,fg,True)
        g+=f'<rect x="355" y="336" width="82" height="220" rx="22" fill="#{third}"/>'
        g+=words(sub,396,449,54,194,2,'ffe5b5',True)
    else:
        g+=words(name,256,148,221,71,4,fg)+words(item,256,313,397,192,0,fg,spin=-7)
        g+=f'<rect x="108" y="447" width="296" height="85" rx="41" fill="#{third}"/>'
        g+=words(sub,256,492,231,66,2,'ffedc4')
    g+=words(words2,256,906,317,64,2,'f8db9e')
    for y in [11,20,29,38,989,998,1007,1016]:
        g+=f'<path d="M-2 {y} H514" fill="none" stroke="#201b17" opacity=".3" stroke-width="3"/>'
    return g+'</svg>'
def build():
    assert len(PRODUCTS)==32
    svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 4096 4096" width="4096" height="4096">'
    svg+=''.join(tile(i,a) for i,a in enumerate(PRODUCTS))+'</svg>'
    (stage/'Pantry.png').write_bytes(resvg_py.svg_to_bytes(svg_string=svg,skip_system_fonts=True))
    (stage/'Pantry.json').write_text(json.dumps(PRODUCTS,ensure_ascii=False,indent=1),encoding='utf-8')
    print('32 original package designs',flush=True)
if __name__=='__main__':build()

