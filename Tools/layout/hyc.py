"""Complete metric model compiler. Runtime and review cameras consume one manifest."""
from streets import *
from math import atan,tan
from district import doc_heights
from story import add_story
from life import life
from castfit import fit_crew
from ui import hud
from ambience import river,lighting
import time
T=time.time()
def stamp(s):
    print(f'{time.time()-T:7.2f}s {s}',flush=True)
def build():
    doc_heights()
    w=World('hyc')
    detail_materials(w);make_joinery(w);w.cams=cameras()+road_cameras()
    make_streets(w)
    river(w)
    stamp('Access, highway and water')
    landmark_pass(w);make_blocks(w)
    stamp('Hongyadong')
    life(w)
    from coach import coach
    coach(w)
    stamp('Mobility')
    if 'pilot' not in sys.argv:
        from neighbour import neighbourhood
        neighbourhood(w);stamp('Context')
    if 'pilot' not in sys.argv and 'sky' not in sys.argv:
        from wharf import wharf
        wharf(w);stamp('Quay')
        if 'quay' not in sys.argv:
            from dressing import details
            details(w);stamp('Ground detail')
    if 'pilot' not in sys.argv and 'sky' not in sys.argv and 'quay' not in sys.argv:
        from clifflights import low_lanterns
        low_lanterns(w)
        from river_detail import veneer
        veneer(w)
    lighting(w)
    # Vertical film gate for 3:2 and 4:3 source photos. Identical lens centre, wider sides for television.
    for ref in w.cams[:]:
        key=ref['id']
        if key in ('N08','N04','D14'):
            src_aspect=1300/867 if key=='N08' else 4/3
            spread=degrees(2*atan(tan(radians(ref['hfov']*.5))*(16/9)/src_aspect))
            w.cams.append(dict(ref,id=key+'Full',hfov=spread))
    w.cams.extend([dict(id='StepFoot',loc=[134.435,-3.425,2.413],aim=[135.586,1.478,3.232],hfov=69.68),
       dict(id='StepTurn',loc=[139.525,3.419,6.212],aim=[133.587,3.4,8.248],hfov=71.3),
       dict(id='Kettle',loc=[119.007,-.295,2.175],aim=[120.419,1.688,1.911],hfov=59.49),
       dict(id='Pitcher',loc=[128.979,11.375,1.626],aim=[129.477,12.018,1.31],hfov=71.),
       dict(id='BlueHour',loc=[188.01,-72.877,47.275],aim=[94.084,24.729,18.926],hfov=59.02)])
    w.cams.extend([
        dict(id='HycLiftFloor',loc=[100.431,-.672,1.71],aim=[101.442,2.465,.188],hfov=71),
        dict(id='HycShopFloor',loc=[115.25,-1.625,1.67],aim=[113.526,2.17,.58],hfov=66.4),
        dict(id='HycArchFloor',loc=[128.45,3.09,14.09],aim=[122.45,3.45,12.56],hfov=73.7),
        dict(id='CangbaiPass',loc=[70.54,62.18,42.283],aim=[62.302,62.531,41.46],hfov=72),
        dict(id='VCourt',loc=[41.66,80.585,43.016],aim=[35.33,94.54,44.059],hfov=65),
        dict(id='VCity',loc=[119.,-154.,73.42],aim=[35.7,109.76,86.12],hfov=52.7),
        dict(id='TryLens',loc=[115.277,-2.316,1.551],aim=[120.336,2.246,1.393],hfov=48.6)])
    fit_crew(w)
    from castparty import wardrobe
    wardrobe(w)
    add_story(w)
    from visitors import audience
    audience(w)
    stamp('Cast')
    from vsign import atlas,street
    if 'VShade' in w.mats:
        street(w)
        from home import home
        home(w)
        from plume import jets
        jets(w)
        from yusu import midnight
        midnight(w)
        stamp('Home')
    atlas.save('Directory')
    letters.save()
    hud(w)
    w.keep.update(['Terrain','Rain','Spray','Mist'])
    o=w.save()
    assert len({row['id'] for row in o['cameras']})==len(o['cameras'])
    voice_names={item['clip'] for item in json.load((assets/'Speech/Script.json').open(encoding='utf-8'))['voices']}
    assert all((root/'Project/ShanCheng/Content/SCData/Audio'/(clip+'.scpcm')).is_file() for clip in voice_names)
    stamp('End')
if __name__=='__main__':build()

