"""Original V01 pair of electric turbines, compressed air ignition and bearing spin-down."""
from vanso_audio import *
from scipy.io import wavfile
def whoosh(t):
    x=rng.normal(0,1,len(t))
    return eq(x,[122,677],'bandpass')*.69+eq(x,[540,5500],'bandpass')*.16
logs=[]
def emit(name,signal0,loud):
    y=ends(master(signal0,loud),.008,.022)
    logs.append(pack(name,y))
    wavfile.write(root/'Assets/Audio'/(name+'.wav'),rate,np.clip(y*32767,-32767,32767).astype('<i2'))
t=axis(.793)
q=(82+367*rise(t/.409))*(1+.015*np.sin(t*41))
y=(partial(q)*.056+partial(q*3.012)*.022+partial(q*.501)*.047)*ads(t,.041,.721,.137,.288)
y+=whoosh(t)*ads(t,.021,.792,.069,.589)+.39*partial(63+111*np.exp(-13*t))*ads(t,0,.428,.045,.352)
y+=.211*eq(rng.normal(0,1,len(t)),[1630,8720],'bandpass')*ads(t,.066,.157,.005,.068)
emit('jetup',reverb(y,[(.028,.16),(.131,.106)]),.164)
t=axis(5.7)
rpm=233+8.2*np.sin(3.25*t)+3.42*np.sin(11.4*t)
y=whoosh(t)*(.923+.08*np.sin(7.56*t)+.024*np.sin(48.2*t))
for f,v in [(1.001,.04),(1.024,.031),(.314,.051),(3.,.011),(5.174,.0049)]:
    y+=v*partial(rpm*f)
emit('jetair',y,.126)
t=axis(.893)
y=.243*partial(126*np.exp(-t*9.31)+40)*ads(t,0,.396,.025,.294)+.094*partial(478*np.exp(-t*4.31)+102)*ads(t,0,.833,.076,.65)
y+=.7*whoosh(t)*ads(t,.07,.661,.072,.327)
for i,at in enumerate((.025,.052,.193)):
    y+=eq(rng.normal(0,1,len(t)),[723+i*45,5122],'bandpass')*ads(t,at,at+.069,.003,.055)*(.533-.111*i)
emit('jetdown',reverb(y,[(.031,.191),(.065,.096)]),.127)
(root/'Logs/jet_audio.json').write_text(json.dumps(logs,indent=2))
print(logs)

