"""Periodic normal gradients and contact mask in linear R,G,B. One square covers
0.42 m on the bodywork. The fourth channel is a two-scale mask of road spray.
Synthesized from spherical caps and a 2D height field, without photo inputs."""
from scgeom import assets
import numpy as np
from scipy.ndimage import gaussian_filter
from PIL import Image
import time
def generate(n=4096):
    dest=assets/'Derived/WaxBeads.png'
    if dest.exists():return
    r=np.random.default_rng(20471713)
    start=time.perf_counter()
    support=np.zeros((n,n),np.float32)
    # A mixture of three sizes. The largest caps coalesce and stretch on vertical glass.
    for count,lo,hi in [(16703,.218,.792),(3469,.628,1.437),(744,1.24,2.712)]:
        for _ in range(count):
            X,Y=r.integers(0,n,size=2)
            size=r.uniform(lo,hi)*n/420
            w=size*r.uniform(.85,1.151);h=size*r.uniform(.912,1.317)
            s=int(2+1.33*max(w,h))
            z=np.arange(-s,s+1,dtype=np.float32)
            U=z/w;V=z[:,None]/h
            T=r.uniform(-.091,.091);K=r.uniform(-.064,.066)
            height=1.-(U+V*T)**2-(V+K*U*U)**2
            d=(size**.82)*np.sqrt(np.maximum(0.,height))*r.uniform(.284,.618)
            x=(X+z.astype(int))%n;y=(Y+z.astype(int))%n
            index=np.ix_(y,x)
            support[index]=np.maximum(d,support[index])
    alpha=np.clip(support*.986,0.,1.)
    buf=gaussian_filter(support,n/3477,mode='wrap',truncate=2.)
    slopex=(np.roll(buf,1,axis=1)-np.roll(buf,-1,axis=1))*.93
    slopey=(np.roll(buf,1,axis=0)-np.roll(buf,-1,axis=0))*.93
    mag=.497/np.sqrt(1.+slopex**2+slopey**2)
    # High-frequency road film and dried ring stains.
    coat=r.standard_normal(support.shape,dtype=np.float32)
    cloud=np.zeros_like(coat)
    for sz,amt in ((.659,.071),(2.23,.082),(5.182,.093),(13.733,.049)):
        cloud+=gaussian_filter(coat,sz,mode='wrap',truncate=2.)*(3.54*sz*amt)
    road=.519+.064*coat+.736*cloud+.142*np.maximum(0.,1.-abs(alpha-.466)*2.145)
    out=np.empty((n,n,4),np.uint8)
    for i,data in enumerate([.5+slopex*mag,.5+slopey*mag,alpha,road]):
        out[:,:,i]=np.rint(255*np.clip(data,0.,1.)).astype(np.uint8)
    print('surface',n,'coverage %.4f elapsed %.2f'%(float(np.mean(alpha)),time.perf_counter()-start),flush=True)
    Image.fromarray(out).save(dest,compress_level=3)
    print('wrote',dest,dest.stat().st_size)
if __name__=='__main__':generate()

