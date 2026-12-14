"""Master dialogue and shop sound to portable signed PCM, 24 kHz."""
from hear import *
import struct,hashlib
from scipy import signal
rate=24000
game=root/'Project/ShanCheng/Content/SCData'
dest=game/'Audio';dest.mkdir(parents=True,exist_ok=True)
sfx=root/'Assets/Audio'
def pack(name,y):
    data=np.asarray(y,"f4")
    assert data.ndim in (1,2) and data.size and np.isfinite(data).all()
    channels=1 if data.ndim==1 else data.shape[1]
    guts=(np.clip(data,-.997,.997)*32767).astype('<i2').tobytes()
    (dest/(name+'.scpcm')).write_bytes(struct.pack('<4sIII',b'SC16',rate,channels,len(guts))+guts)
    return dict(clip=name,channels=channels,duration=round(len(y)/rate,3),peak=round(float(np.abs(data).max()),3),rms=round(float(np.sqrt(np.mean(data**2))),4),sha256=hashlib.sha256(guts).hexdigest())
def eq(y,f,style='lowpass',order=2):
    return signal.sosfilt(signal.butter(order,f,btype=style,fs=rate,output='sos'),y,axis=0)
def master(y,rms=.13,limit=.88):
    y=y*np.minimum(12,rms/(np.sqrt(np.mean(y**2))+1.e-7))
    return np.tanh(y/limit)*limit
def ends(y,attack=.012,release=.036):
    N=min(int(rate*attack),len(y)//2);M=min(int(rate*release),len(y)//2)
    if N:y[:N]*=np.linspace(0.,1.,N).reshape((N,)+(1,)*(y.ndim-1))
    if M:y[-M:]*=np.linspace(1.,0.,M).reshape((M,)+(1,)*(y.ndim-1))
    return y
def shorten(y):
    a=int(.01*rate)
    frame=np.pad(y,(0,(-len(y))%a)).reshape(-1,a)
    env=np.sqrt((frame**2).mean(axis=1))
    active=np.where(env>.0065)[0]
    if len(active)<2:raise ValueError('silent')
    segments=[];first=max(0,active[0]-5)
    for k in np.where(np.diff(active)>45)[0]:
        end=active[k]+15;resume=active[k+1]-14
        segments.append(ends(frame[first:end].ravel().copy(),.006,.022))
        first=resume
    segments.append(ends(frame[first:active[-1]+14].ravel().copy(),.006,.037))
    return np.concatenate(segments)
def dialogue():
    takes=[41]*len(script)
    for idx in [0,1,3,5,7,10,18,23,24,27,29,31,32,39,54,59,60,61,62,63,65]:takes[idx]=42
    for idx in [8,20,34,42,45,46,53]:takes[idx]=43
    for idx in range(67,len(takes)):takes[idx]=52 if idx in [67,69,70,71,72,77,81,85,86,90,92,97,100,103] else 51
    all_meta=[]
    sample=[]
    for i,row in enumerate(script):
        speaker=row['speaker']
        raw=read(takes[i],i)
        y=shorten(raw)
        # Intonation edit for age and characterization, preserving consonants.
        shift={0:.902,1:.981,2:.984,3:1.009,4:1.033,5:.981,6:.995,7:.94}[speaker]
        if i in (0,5):shift+=.032
        if 90<=i<=95 or i==103:shift=1.066
        y=signal.resample_poly(y,1000,int(shift*1000))
        y=eq(y,78 if speaker in (0,4,5,7) else 94,'highpass')
        presence=eq(y,(1300,4900),'bandpass')
        y=eq(y+.145*presence,9910,'lowpass')
        y=master(y,.126 if i<38 else .117,.82)
        # Subtle paired stone arcade echoes before spatialisation.
        z=np.pad(y,(660,3400))
        for delay,amount in [(.033,.063),(.057,.041),(.081,.025),(.13,.018)]:
            n=660+round(rate*delay)
            z[n:n+len(y)]+=eq(y,3250)*amount
        y=ends(z,.01,.075)
        meta=pack(row['clip'],y)
        meta.update(index=i,take=takes[i],speaker=speaker,text=row['text'])
        all_meta.append(meta)
        if i in [0,6,16,23,31]:
            sample.extend([y,np.zeros(8000)])
    (root/'Logs/voice_review.json').write_text(json.dumps(dict(raw='Assets/Speech/Script.json',dialect='重庆话指令，本地合成，未通过母语演员复核',selected=all_meta),indent=2,ensure_ascii=False),encoding='utf8')
    caption=root/'Assets/Speech/CQ/Audition.wav'
    wav(caption,np.concatenate(sample))
    print(len(all_meta),'lines',round(sum(r['duration'] for r in all_meta),1),'seconds. Peak',max(r['peak'] for r in all_meta),'RMS',min(r['rms'] for r in all_meta),max(r['rms'] for r in all_meta))
if __name__=='__main__':dialogue()
