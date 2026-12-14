"""Local game line audition, no external audio service."""
from pathlib import Path
import json,wave,sys
import numpy as np
root=Path(__file__).resolve().parents[1]
base=root/'Assets/Speech'
script=json.loads((base/'Script.json').read_text(encoding='utf8'))['voices']
def read(take,i):
    path=base/'CQ'/str(take)/(script[i]['clip']+'.wav')
    with wave.open(str(path),'rb') as src:
        assert src.getframerate()==24000 and src.getsampwidth()==2
        y=np.frombuffer(src.readframes(src.getnframes()),dtype='<i2').astype('float32')/32768.
    return y
def wav(path,y):
    with wave.open(str(path),'wb') as dest:
        dest.setparams([1,2,24000,0,'NONE','not compressed'])
        dest.writeframes((np.clip(y,-.99,.99)*32767).astype('<i2').tobytes())
def audition(take,idx):
    items=[];parts=[];length=0
    def flush():
        nonlocal items,parts,length
        name='listen_%s_%02d'%(take,parts[0][0])
        folder=root/'Cache/Dialect'
        wav(folder/(name+'.wav'),np.concatenate(items))
        (folder/(name+'.txt')).write_text('\n'.join('%02d [%.2fs] %s'%(i,d,s) for i,d,s in parts),encoding='utf8')
        print(name,len(parts),'%.2fs'%length)
        items=[];parts=[];length=0
    for i in idx:
        y=read(take,i)
        span=len(y)/24000
        if length+span+.29>21 and parts:flush()
        items.append(y);items.append(np.zeros(6960))
        parts.append((i,span,script[i]['text']));length+=span+.29
    if parts:flush()
if __name__=='__main__':
    audition(sys.argv[1] if len(sys.argv)>1 else 41,range(len(script)) if len(sys.argv)<3 else list(map(int,sys.argv[2].split(','))))
