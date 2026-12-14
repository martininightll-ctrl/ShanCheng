"""V01 servos, startup run and the 'Jiang yu Zao' sound installation.
Only authored game stems go into these clips. No system or microphone input."""
from sound_pack import *
import json
rng=np.random.default_rng(913)
def clip(k):
    data=(dest/(k+'.scpcm')).read_bytes()
    _,sr,n,b=struct.unpack('<4sIII',data[:16]);assert sr==rate
    return np.frombuffer(data,dtype='<i2',offset=16).astype(float).reshape(-1,n).mean(1)/32768.
def tape(k,t,secs):
    return clip(k)[round(t*rate):round((t+secs)*rate)]
def axis(t):return np.arange(round(t*rate))/rate
def rise(x):
    x=np.clip(x,0.,1.)
    return x*x*(3-2*x)
def ads(t,a,b,r,d):return rise((t-a)/r)*rise((b-t)/d)
def partial(x):return np.sin(np.cumsum(np.asarray(x,float))*2*np.pi/rate)
def reverb(a,delays):
    y=a.copy()
    for sec,level in delays:
        n=int(sec*rate);y[n:]+=level*a[:-n]
    return y
def build():
    logs=[]
    def save(k,w):
        logs.append(pack(k,w))
        from scipy.io import wavfile
        wavfile.write(root/'Assets/Audio'/(k+'.wav'),rate,np.clip(w*32767,-32767,32767).astype('<i2'))
    boat=tape('water',3.,5.47)
    t=np.arange(len(boat))/rate
    def horn(at,f0):
        q=(f0+.76*np.sin(12.2*t)+.26*np.sin(34.1*t))*(.964+.036*rise((t-at)/.29)-.019*rise((t-at-1.689)/.31))
        s=sum(partial(q*j)*(1.+.058*np.sin(t*(6.+j*1.27)))*amp for j,amp in enumerate([.69,.72,.415,.16,.203,.087,.052,.023],1))
        wind=eq(rng.normal(size=len(t)),1150.)
        return (.46*s+.126*wind)*ads(t,at,at+2.01,.143,.411)
    ship=horn(.991,138.4)+.557*horn(1.037,184.98)
    echoes=reverb(ship,[(.187,.38),(.361,.24),(.72,.211),(.917,.173),(1.12,.139),(1.236,.079),(1.6,.047)])
    river=master(ends(.693*boat+.26*eq(echoes,1157.),.262,.712),.119)
    pot=master(ends(.919*tape('simmer',4.7,4.42)+.46*tape('kitchen',9.28,4.42),.17,.407),.116)
    save('vanso_jiang',river)
    save('vanso_pot',pot)
    mix=np.zeros(round(9.8*rate))
    mix[:len(pot)]=pot
    mix[round(rate*3.37):round(rate*3.37)+len(river)]+=river
    mix+=.244*ends(tape('water',10.,9.8),1.24,1.238)
    save('vanso_mix',master(mix,.131))
    t=axis(.326);y=np.pad(clip('wood1'),(0,len(t)-len(clip('wood1'))))
    shaft=np.zeros_like(t)
    for s,f in [(0.,219.),(.04,576.),(.061,1835.)]:
        ticks=partial((f+.32*f*np.exp(-t*12.7))*(1.+.023*np.sin(t*71)))
        shaft+=ticks*np.exp(-np.maximum(0.,t-s)*59.)*rise((t-s)/.005)*.106
    shaft+=ads(t,.079,.246,.084,.084)*(.014*partial(418.+177.*np.sin(t*14.))+.021*partial(1281.+361.*np.sin(t*14.)))
    save('servostep',master(ends(.47*y+shaft,.001,.028),.078))
    t=axis(1.247)
    z=np.zeros_like(t)
    for at,h in [(0.,220.),(.051,329.63),(.157,493.88),(.295,659.25),(.384,987.77)]:
        z+=(.7*partial(h+1.39*np.sin(t*41.7))+.19*partial(2*h+.593*np.sin(t*19.43)))*ads(t,at,at+.654,.032,.586)
    z+=.091*partial(119.+275.*rise(t/.38))*ads(t,0.,.42,.08,.315)
    save('v01',master(reverb(z,[(.071,.317),(.166,.15)]),.119))
    (root/'Logs/vanso_sounds.json').write_text(json.dumps(logs,indent=2))
    print([(row['clip'],row['duration']) for row in logs])
if __name__=='__main__':build()
