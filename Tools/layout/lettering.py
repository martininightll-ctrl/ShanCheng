"""Type from licensed Chinese outlines. Each glyph occupies a separate UV cell.
The text is actual UTF-8 at authoring time and kept in the type inventory for review.
No photographic signs or merchant marks are copied."""
from scgeom import *
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
import resvg_py
import unicodedata
faces=['mashanzheng','notoserifsc','notosanssc','zcoolqingkehuangyou','zcoolxiaowei']

@lru_cache(maxsize=5)
def face(idx):
    f=TTFont(next((assets/'Fonts'/faces[idx]).glob('*.ttf')),lazy=True)
    gl=f.getGlyphSet(location={'wght':650} if 'fvar' in f else None)
    return f.getBestCmap(),gl,f['head'].unitsPerEm
def locate(idx,c):
    for n in dict.fromkeys([idx,2,1,0,3,4]):
        t,g,em=face(n)
        if ord(c) in t:return n,g[t[ord(c)]],g,em
    raise ValueError('No licensed outline for '+repr(c))

def glyph_path(idx,c,x,y,cell,pad=.075):
    face_id,glyph,slab,units=locate(idx,c)
    b=BoundsPen(slab);glyph.draw(b)
    if b.bounds is None:return ''
    x0,y0,x1,y1=b.bounds
    pen=SVGPathPen(slab,ntos=lambda v:format(float(v),'.2f'))
    glyph.draw(pen)
    # Common type height and centre for ideographic text. Keep ASCII aligned on its baseline.
    em=((1-2*pad)*cell)
    s=em/max(x1-x0,y1-y0,units*.89)
    cx=x+cell*.5-(x0+x1)*s*.5
    cy=y+cell*.5+(y0+y1)*s*.5
    if ord(c)<128:
        sf=em/units
        s=min(sf*1.115,em/max(x1-x0,y1-y0,1))
        cx=x+cell*.5-(x0+x1)*s*.5
        cy=y+cell*.5+units*s*.34
    return f'<path transform="translate({cx:.4f} {cy:.4f}) scale({s:.7f} {-s:.7f})" d="{pen.getCommands()}"/>'

class GlyphAtlas:
    def __init__(self,width=4096,height=4096,cell=144):
        self.glyphs={};self.W=width;self.H=height;self.S=cell;self.nx=width//cell;self.ny=height//cell;self.strings={}
    def cell(self,font,ch):
        f,*_=locate(font,ch)
        key=(f,ch)
        if key not in self.glyphs:
            if len(self.glyphs)>=self.nx*self.ny:raise ValueError(f'Atlas full {len(self.glyphs)} at {ch}')
            self.glyphs[key]=len(self.glyphs)
        i=self.glyphs[key]
        return (i%self.nx)*self.S,(i//self.nx)*self.S
    def uv(self,font,ch):
        x,y=self.cell(font,ch)
        return [((x+u*self.S)/self.W,(y+v*self.S)/self.H) for u,v in [(0,1),(1,1),(1,0),(0,0)]]
    def save(self,name='Signs',folder=stage):
        table=dict(w=self.W,h=self.H,cell=self.S,cols=self.nx,chars=[dict(face=f,char=c) for f,c in self.glyphs],strings=self.strings)
        data=json.dumps(table,ensure_ascii=False,indent=1)
        metadata=folder/(name+'.json')
        dest=folder/(name+'.png')
        if metadata.exists() and dest.exists() and metadata.read_text(encoding='utf8')==data:return
        print('typeset',name,len(self.glyphs),'glyphs',len(self.strings),'legends',flush=True)
        pathlist=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.W} {self.H}" width="{self.W}" height="{self.H}"><g fill="#fff">']
        for f,c in self.glyphs:
            x,y=self.cell(f,c);pathlist.append(glyph_path(f,c,x,y,self.S))
        pathlist.append('</g></svg>')
        svg=''.join(pathlist)
        dest.write_bytes(resvg_py.svg_to_bytes(svg_string=svg,skip_system_fonts=True))
        metadata.write_text(data,encoding='utf8')
    def text(self,m,p,word,h,c='ffd487',font=0,angle=0,vertical=False,width=None,spacing=.96,mat='Signs',tilt=0.):
        if not word:return
        self.strings[word]=faces[font]
        d=radians(angle)
        X=(-cos(d),-sin(d),0)
        normal=(sin(d),-cos(d),0.)
        Z=add((0,0,cos(radians(tilt))),mul(normal,sin(radians(tilt))))
        normal=norm(cross(Z,X))
        def offset(u,v):
            return add(add(p,mul(X,u)),mul(Z,v))
        adv=[.4 if ch.isspace() else .6 if ord(ch)<128 and not vertical else 1. for ch in word]
        total=sum(adv)*spacing
        step=h if width is None else width/total
        s=-.5*total
        for ch,b in zip(word,adv):
            k=(s+.5*b*spacing)*step;s+=b*spacing
            if ch.isspace():continue
            if vertical:u,v=0,-k;hw,hh=.5*h,.5*step
            else:u,v=k,0;hw,hh=.5*step,.5*h
            a,bp,cp,dp=[offset(u+i*hw,v+j*hh) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
            m.quad(a,bp,cp,dp,mat,c,uv=self.uv(font,ch),front=normal)
letters=GlyphAtlas()
text=letters.text
# Names devised for the scene. Food and place descriptors are common nouns.
shops=[
 ('雾渡茶楼','盖碗茶',0),('岭上红汤','老火锅',1),('老梯坎面馆','牛肉小面',4),('江风照相馆','人像摄影',3),
 ('半山豆花','手磨豆花',0),('巷北小馆','家常菜',2),('渡口书房','旧书新刊',1),('青瓦酥铺','现烤点心',4),
 ('炭火夜摊','烤鱼烧烤',3),('山里来信','手工明信片',1),('朝雾小食','酸辣粉',0),('柏枝巷','江湖菜',4),
 ('岩岚客栈','住宿',1),('椒声沸','花椒鲜锅',0),('两江小卖部','饮料零食',2),('江边边','豌杂面',4),
 ('灯火里','手工皮具',3),('渝岸点心','糍粑冰粉',0),('白雾缆车','重庆小吃',1),('行船馄饨','老麻抄手',4),
 ('桥影酒肆','江景夜宵',0),('瓦檐下','小炒饭馆',4),('山回路转','手绘地图',1),('江雾茶摊','凉茶甜水',3),
 ('靠岸百货','烟火人家',2),('晚渡烧菜','家常烧菜',0),('桐花汤铺','滋补炖汤',1),('长街灯社','手作花灯',0),
 ('旧檐绣坊','蜀绣布艺',1),('阿婆手作','凉糕',2),('雾巷米线','砂锅米线',4),('藤椅茶社','茶水棋牌',0),
 ('石阶下','砂锅小吃',0),('临崖面坊','红油抄手',3),('九重梯','山城烧烤',4),('鲜椒渡','江边火锅',0)]
def plaque(m,p,w,h,word,font=0,angle=0,board='371d19',ink='ffd786',rim='af7533',vertical=False,trim=True,emit=True,edge=False):
    a=radians(angle);normal=(sin(a),-cos(a),0)
    def pp(f):return add(p,mul(normal,f))
    m.box(p,(w,.135,h),'Enamel',board,rot=angle,bevel=min(.025,h*.07))
    if trim:
        b=min(h,w)*.069
        sides=[mul((cos(a),sin(a),0),s*(w*.5-b)) for s in [-1,1]]
        for s,i in zip([-1,1],sides):
            for k,q in [((0,0,s*(h*.5-b)),(w-1.75*b,.026,.034)),(i,(.034,.026,h-1.75*b))]:
                m.box(add(pp(.079),k),q,'Lamps' if edge else 'Bronze',rim,rot=angle)
    if vertical:text(m,pp(.09),word,w*.85,ink,font,angle,True,width=min(h*.92,len(word)*w*.96),mat='Signs' if emit else 'Print')
    else:text(m,pp(.09),word,min(h*.86,w/len(word)*1.04),ink,font,angle,width=min(w*.94,h*len(word)*.97),mat='Signs' if emit else 'Print')
if __name__=='__main__':
    for word,subline,font in shops:
        for f,st in ((font,word),(2,subline)):
            for c in st:letters.cell(f,c)
    for c in '洪崖洞山城夜行嘉陵江滨江路重庆民俗风貌区':letters.cell(0,c)
    letters.save('TypeStudy',root/'Cache')

