"""Western ravine at Hongyadong. Survey control: OSM cliff and watercourse.
D03/D22/D24 and N03 for the bands of vegetation and the two pavilions."""
from westapron import *
def west_cliff(w,K):
    wall(w,K)
    court_relics(w,K);bridge(w);upper_path(w,K)
    growth(w);verge(w,K);falls(w,K)
    apron(w,K);zigzag(w,K)
    print('From the quay to the west cliff',flush=True)
    w.cams.extend([
        dict(id='D03',loc=[-31.08,-1.876,1.95],aim=[-31.711,18.36,7.993],hfov=83.2),
        dict(id='D24',loc=[-34.34,3.834,1.994],aim=[-31.75,14.73,4.468],hfov=77.81),
        dict(id='N03',loc=[-27.724,-6.184,1.859],aim=[-28.873,28.55,32.365],hfov=75.316),
        dict(id='D05',loc=[-29.563,6.062,1.928],aim=[4.448,16.049,20.44],hfov=71.335),
        dict(id='Fringe',loc=[-66.45,-15.4,4.76],aim=[-32.44,16.88,10.136],hfov=69.83)])
if __name__=='__main__':
    from weststairs import hillside
    from access import Envelope,linear
    w=World('CliffLab')
    detail_materials(w);make_joinery(w);shop_materials(w)
    k=Kit(w)
    hillside(w,k)
    west_cliff(w,k)
    letters.save('GlyphCliff',stage/'CliffLab')
    for mat,v in w.mats.items():
        if v.get('base','').endswith('Signs.png'):v['base']='Assets/Derived/CliffLab/GlyphCliff.png'
    w.save()
    W=Envelope(w.colliders)
    for j,S in enumerate(w.play['stairs']):W.examine('Flight %d'%j,linear([S['a'],S['b']]),trim=.157)
    W.examine('Bridge',linear(w.play['hanging_bridge']),trim=.114)

