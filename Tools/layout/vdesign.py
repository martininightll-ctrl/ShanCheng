"""Original identity panels and workstation interfaces. Vector artwork uses
the game score waveform and local water polygons as source data. Compiled
to UE texture inputs with a texel gutter for the in-world monitors."""
from lettering import *
from xml.sax.saxutils import escape
from scipy.io import wavfile
from shapely.geometry import box,shape
import shapely
path=stage/'Vanso_Media.png'
def emit():
    r=np.random.default_rng(719)
    parts=['<svg xmlns="http://www.w3.org/2000/svg" width="4096" height="4096" viewBox="0 0 4096 4096">']
    draw=parts.append
    def line(x,y,u,v,w,c):draw(f'<path d="M{x} {y}L{u} {v}" fill="none" stroke="#{c}" stroke-width="{w}"/>')
    def rect(x,y,w,h,c,r=0):draw(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#{c}" rx="{r}"/>')
    def dot(x,y,t,c):draw(f'<circle cx="{x}" cy="{y}" r="{t}" fill="#{c}"/>')
    def typeout(x,y,h,word,c,font=2):
        draw(f'<g fill="#{c}">')
        for ch in word:
            skip=ch==' '
            adv=h*(.37 if skip else .58 if ord(ch)<128 else 1.02)
            if not skip:draw(glyph_path(font,ch,x+adv*.5-h*.5,y,h,.047))
            x+=adv
        draw('</g>')
    def water(nx,ny,mag,c,edge):
        clip=box(-4300.,-2000.,2900.,2050.)
        for f in json.loads((root/'GeoData/HYC/horizon_water.geojson').read_bytes())['features']:
            g=shape(f['geometry']).buffer(0).intersection(clip)
            for a in shapely.get_parts(g):
                if a.is_empty or a.geom_type!='Polygon':continue
                coords=list(a.simplify(3.1).exterior.coords)
                pts=' '.join(f'{nx-mag*x:.1f},{ny-mag*y:.1f}' for x,y in coords)
                draw(f'<polygon points="{pts}" fill="#{c}" stroke-width="2" stroke="#{edge}"/>')
    sample,a=wavfile.read(assets/'Audio/Jialing.wav')
    if a.ndim>1:a=a.astype(float).mean(1)
    def wave(x,y,b,d,t,n,c,e):
        pcm=a[int(sample*t):int(sample*(t+5.))]
        u=len(pcm)//n
        sound=np.abs(pcm[:u*n].reshape(n,u).astype('f4'))
        top=sound.max(1);rms=np.sqrt(np.mean(sound**2,axis=1))
        peak=max(.01,top.max())
        for j,(p,q) in enumerate(zip(top,rms)):
            s=x+(j+.5)*b/n
            for h,c0 in [(p,c),(q*1.49,e)]:
                h=max(1.8,d*h/peak)
                rect(s,y-.5*h,.781*b/n,h,c0)
    dark='0d1921';dawn='fff0cd';mint='7af5d5';fire='ff7f50';amber='f8bb6e'
    rect(0,0,4096,4096,'191b22')
    for j in range(8):
        x=j%2*2048;y=j//2*1024
        draw(f'<svg x="{x}" y="{y}" width="2048" height="1024" viewBox="0 0 2048 1024">')
        if j in (3,6):
            from vproduct import slides
            slides(j,draw,rect,line,dot,typeout)
        elif j in (0,1):
            rect(0,0,2048,1024,dark)
            for k in range(63):line(338+k*26,138,338+k*26,932,1.12,'244047')
            for k in range(18):line(338,138+k*45,1999,138+k*45,1.14,'244047')
            rect(0,0,2048,108,'172c36')
            typeout(49,9,85,'Vanso',dawn)
            typeout(417,28,51,('江与灶  /  采样混音','城市现场  /  素材索引','空间采集  /  同步检查')[j%3],mint)
            typeout(1551,28,51,('28F   AUDIO','JIALING   01','28F   AUDIO')[j%3],amber)
            for i,word in enumerate(('江畔','汽笛','雨棚','锅边','脚步')):
                y=177+149*i
                tint=[mint,fire,dawn,'81c5ef','b39af5'][i]
                rect(31,y,255,134,'203b42',12)
                rect(35,y+11,13,105,tint,6)
                typeout(70,y+19,42,word,tint)
                for k in range(11):rect(72+k*16,y+89,13,17,tint if k<r.integers(5,12) else '366160',2)
                begin=347+int(r.integers(0,9))*33
                b=1594-int(r.integers(0,21))*24
                rect(begin,y+3,b,122,'24414d',14)
                wave(begin+10,y+64,b-21,105.,4.85*i+8.3*j,409,tint,dawn)
            line(1132,121,1132,937,2.8,fire)
            draw('<path d="M1116 115h32l-16 28Z" fill="#ff7857"/>')
            typeout(42,948,42,'48 kHz    24 bit    /    02 CH',dawn)
            typeout(1482,945,45,'00  ' +str(12+j)+'  38  16',mint)
        elif j in (2,4):
            bg=['2d2433','142c34','122c2a'][(j-2)//2]
            rect(0,0,2048,1024,bg)
            for u in range(15):line(84,93+u*61,1969,93+u*61,.76,'335055')
            for v in range(30):line(81+62*v,33,81+62*v,997,.94,'3f4a51')
            water(1329,564,.464,'315661' if j!=6 else '256c5b','e3b263')
            dot(1311,513,26,fire);dot(1311,513,9,dawn)
            typeout(1473,54,83,'Vanso',dawn)
            typeout(113,94,72,'城市声音展    /    28F',amber)
            typeout(82,204,241,'江与灶',dawn,1)
            typeout(125,508,59,'从一碗小面，听见嘉陵江。',mint,1)
            wave(108,771,1763,197,4.76*j,359,amber,dawn)
            typeout(124,909,28,'水系  © OpenStreetMap 贡献者    /    ODbL',dawn)
        else:
            rect(0,0,2048,1024,'f0e9dc')
            rect(932,0,1116,1024,'193b42')
            for k in range(152):
                p=(k/151-.5)*2*3.14159
                h=332.*(1.+.347*sin(3*p))*(.61+.145*cos(27*p))
                x=956+6.827*k
                line(x,487-h,x,487+h,2.68,amber if k%2 else mint)
            typeout(83,90,101,'Vanso','173d46')
            typeout(75,274,159,'第一视角' if j==5 else '回声电台','142534',1)
            typeout(77,504,70,'一碗小面的时间' if j==5 else '请到窗前坐一坐','a16a4b')
            typeout(88,818,56,'28F     /     洪崖洞','255c57')
            typeout(1701,919,49,'重庆',dawn)
        draw('</svg>')
    draw('</svg>')
    result=resvg_py.svg_to_bytes(svg_string=''.join(parts),skip_system_fonts=True)
    if not path.exists() or hashlib.sha256(path.read_bytes()).digest()!=hashlib.sha256(result).digest():path.write_bytes(result)
    print('Vanso displays',len(result),flush=True)
def screen(m,R,p,b,h,slot,world='VMedia'):
    G=FrameAt(R,p)
    l=.5*b;r=.5*h
    u=slot%2*.5;v=slot//2*.25;g=.0034
    m.quad(G.pt(l,0.,-r),G.pt(-l,0.,-r),G.pt(-l,0.,r),G.pt(l,0.,r),world,'ffffff',
        uv=[(u+g,v+.25-g),(u+.5-g,v+.25-g),(u+.5-g,v+g),(u+g,v+g)],front=G.front())
def FrameAt(R,p):
    from craft import Frame
    return Frame(R.at(p),R.angle)
if __name__=='__main__':emit()

