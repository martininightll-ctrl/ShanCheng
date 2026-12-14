from sound_pack import *
import soundfile as sf,zipfile,io
from math import pi,sin,cos,sqrt
rng=np.random.default_rng(2066)
log=[]
def load(path,seconds=0,skip=0,stereo=False):
    with sf.SoundFile(path) as f:
        f.seek(int(skip*f.samplerate))
        y=f.read(int(seconds*f.samplerate) if seconds else -1,dtype='float32',always_2d=True)
        src=f.samplerate
    if stereo and y.shape[1]==1:y=np.tile(y,(1,2))
    if not stereo:y=y.mean(axis=1)
    return signal.resample_poly(y,rate,src,axis=0)
def save(name,y,rms=.115,loop=False,fade=None):
    if loop:
        n=int(rate*(fade or min(len(y)/rate*.11,2.22)))
        curve=np.linspace(0,pi*.5,n,endpoint=True).reshape((n,)+(1,)*(y.ndim-1))
        y=np.concatenate([y[n:-n],y[-n:]*np.cos(curve)+y[:n]*np.sin(curve)])
    else:y=ends(y.copy(),.002,.039)
    log.append(pack(name,master(y,rms,.91)))
def active(y,pre=.047,post=.13):
    ids=np.flatnonzero(abs(y)>abs(y).max()*.084)
    return y[max(0,ids[0]-round(rate*pre)):ids[-1]+round(rate*post)]
def time(n):return np.arange(round(n*rate))/rate
def tone(t,f,d=1.2,a=.006):return np.sin(t*2*pi*f)*np.exp(-t*d)*np.minimum(t/a,1)
def chime(name,chords):
    t=time(max(k[1] for k in chords)+1.45)
    y=np.zeros_like(t)
    for note,offset,weight in chords:
        z=np.maximum(0.,t-offset)
        f=440.*2.**((note-69)/12.)
        y+=weight*(tone(z,f,3.85)+tone(z,f*2.004,6.8)*.32+tone(z,f*4.021,12.2)*.075+tone(z,f*.5,9)*.212)
    save(name,y,.073)
def effects():
    chime('elevator',[(74,0,1),(70,.20,.82)])
    chime('completed',[(62,0,.77),(69,.107,.54),(76,.26,.82),(81,.532,.43)])
    chime('gate',[(74,0,1),(81,.052,.64)])
    t=time(.61)
    save('horn',sum(tone(t,n,0,.029)*(.87 if n<600 else .38) for n in [366,444,738,878,1331])*np.clip((.442-t)/.061,0.,1.),.192)
    t=time(.47);noise=rng.normal(0,1,len(t))
    for name,params in {'shutter':[(0,1980,48,.67),(.068,2050,46,1),(.176,2226,64,.14)],'stamp':[(0,360,26,1),(.116,924,37,.29)],'parcel':[(0,1385,7,.83),(.054,2531,6,.34),(.19,392,37,.23)],'unlock':[(0,490,22,.46),(.041,1994,37,.88),(.161,527,32,.54)]}.items():
        y=np.zeros_like(noise)
        for offset,freq,loss,vol in params:
            z=np.maximum(t-offset,0.)
            y+=eq(noise,[freq*.52,freq*1.9],'bandpass')*np.exp(-z*loss)*np.minimum(z/.003,1)*vol
            y+=tone(z,freq*.59,loss*1.7)*.055
        save(name,y,.092)
    t=time(1.49);noise=rng.normal(0,1,len(t))
    save('lift',(tone(t,91,1.75,.28)*.19+eq(noise,175)*2.25+eq(noise,1506)*.056)*np.sin(pi*t/1.49)**1.7,.092)
    with zipfile.ZipFile(sfx/'footsteps_0.zip') as z:
        for a in ['boots','wood','water']:
            (sfx/('license_'+a+'.txt')).write_bytes(z.read('footsteps/'+a+'/license.txt'))
            for i in range(4):
                y=active(load(io.BytesIO(z.read(f'footsteps/{a}/{i}.ogg'))))
                y=eq(y,72,'highpass');save(a+str(i),y,.108)
    save('engine',eq(load(sfx/'loop_0.wav'),36,'highpass'),.15,True,.046)
    save('rev',eq(load(sfx/'loop_3_0.wav'),56,'highpass'),.15,True,.041)
    save('ignite',active(load(sfx/'generic_car_startengine.wav')),.143)
    t=time(3.9)
    noise=rng.standard_normal(size=(len(t),2))
    y=eq(noise,(86,730),'bandpass')*.86+eq(noise,(670,2657),'bandpass')*.131+eq(noise,(2259,6100),'bandpass')*.05
    save('spin',y,.087,True)
def scenery():
    sources={}
    rows=json.loads((sfx/'field_selected.json').read_text(encoding='utf-8'))
    def field(i,n=0,a=0,stereo=False):
        path=sfx/f'field_{i}.mp3'
        sources[str(i)]=rows[str(i)]
        return load(path,n,a,stereo)
    save('latch',active(field(345066)),.167)
    y=eq(active(field(471192)),80,'highpass')
    t=time(len(y)/rate)
    y=y+.287*np.sin(2*pi*(102*t-47*t*t))*np.exp(-t*9.85)
    save('impact',y,.177)
    save('skid',field(675283,2.53,3.34),.122,True)
    y=field(337156,31,4,True);save('traffic',eq(eq(y,46,'highpass'),4750),.089,True)
    y=field(577323,37,6,True);save('water',eq(y,98,'highpass'),.102,True)
    y=field(454143,28,2.83,True);save('rain',eq(y,93,'highpass'),.112,True)
    # Cut the exposed scooter horns and the whistle out of the market bed.
    # All voices play forwards. Keep shop implements and pedestrians in separate channels.
    def overlap(a,b,span=1.55):
        n=int(rate*span);fade=np.linspace(0,pi*.5,n)[:,None]
        return np.concatenate([a[:-n],a[-n:]*np.cos(fade)+b[:n]*np.sin(fade),b[n:]])
    y=overlap(field(452404,20.2,34.78,True),field(452404,18.4,70.03,True))
    y=overlap(y,field(452404,9.13,94.12,True))
    bed=master(eq(eq(y,137,'highpass'),2530),.108)
    low=master(eq(eq(field(615587,len(y)/rate+1,8.,True)[:len(y)],117,'highpass'),1430),.086)
    layer=bed+.387*np.roll(bed[:,::-1],134181,axis=0)+low*.469
    save('market',layer,.091,True)
    # Steam, simmer and utensil clatter localized to two actual counters.
    y=field(615587,32.4,6.9,True)
    cook=master(eq(y,1063,'highpass').mean(1),.062,.39)
    t=time(len(y)/rate)
    steam=eq(rng.normal(size=len(t)),(2600,7480),'bandpass',3)
    steam*=.047*(.74+.13*np.sin(t*3.55)+.18*np.cos(2.5*t+np.sin(2.75*t)))
    save('kitchen',cook+.98*steam,.084,True)
    n=rate*18
    a=np.zeros(n)
    for when in rng.integers(0,n-2800,2466):
        # Small overlapping droplets with a rising pitch and damping.
        freq=rng.uniform(380.,1690.); t=time(.074)
        b=np.exp(-t*rng.uniform(51.,155.))*np.sin(2*pi*(freq*t+freq*t*t*rng.uniform(1.36,8.18)))
        a[when:when+len(t)]+=b*rng.uniform(.023,.181)
    a+=eq(rng.normal(0,.037,size=n),(419,5822),'bandpass')
    save('simmer',a,.071,True)
    y=field(433589,25,5,True);save('cascade',eq(y,112,'highpass'),.108,True)
    (sfx/'field_used.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2),encoding='utf-8')
    (root/'Logs/environment_sources.md').write_text('# 环境声来源\n\n'+''.join("- [{}]({}) · {} · Freesound {} · CC0 1.0\n".format(v['title'],v['foreign_landing_url'],v['creator'],n) for n,v in sources.items()),encoding='utf8')
if __name__=='__main__':
    effects()
    print('effects',len(log),flush=True)
    scenery()
    (root/'Logs/sound_bank.json').write_text(json.dumps(log,indent=2),encoding='utf8')
    print(len(log),'streams',sum(r['duration'] for r in log))
