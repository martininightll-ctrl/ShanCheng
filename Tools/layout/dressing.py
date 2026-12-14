from markets import *
def details(w):
    K=Kit(w)
    markets(w,K)
    print('Vendors, stools, street detail',len(K.meta),flush=True)
    if 'shop' in sys.argv:return
    from weststairs import hillside
    hillside(w,K)
    print('Steps west',len(w.play['west_runs']),flush=True)
    if 'footway' in sys.argv:return
    from cascade import west_cliff
    west_cliff(w,K)
    for deferred in getattr(w,'apron_plants',[]):w.place(*deferred)
    if 'cliff' in sys.argv:return
    from vista import vista
    vista(w)
    from rooftop import rooftop
    rooftop(w,K)
    from eastbank import pier_landings
    pier_landings(w,K)
    from westbank import all_west
    all_west(w,K)
    from westhotel import night_trade
    night_trade(w)
    from bankscreen import west_ground
    west_ground(w,K)

