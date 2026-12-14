"""CS: metric slope distribution for a short-fetch river surface.

Seamless height derivatives with a wide oblique wind lobe, two counter swells,
and ripples. Slopes are stored pre-amplified for BC5. Normals are restored in
the UE water shader, with independent moving scales in world space.
"""
from scgeom import stage,np
from scipy.fft import rfft2,irfft2,fftfreq,rfftfreq
def makefield(n=2048):
    from PIL import Image
    fp=stage/'Jialing_Slope_v1.png'
    if fp.is_file():return fp
    rng=np.random.default_rng(577918)
    kx=rfftfreq(n,d=44.7/n).astype('f4')[None,:]
    ky=fftfreq(n,d=44.7/n).astype('f4')[:,None]
    q=np.sqrt(kx*kx+ky*ky);q[0,0]=1.
    J=np.zeros_like(q,dtype='c8')
    for angle,scale,sigma,power,amp in [(1.271,2.76,.741,10.,1.),(2.08,1.88,.63,7.,.71),
                                         (.443,1.11,.76,3.,.67),(-.998,.387,.602,3.,.62),(.945,.126,.413,2.,.33)]:
        direction=np.clip(np.abs(kx*np.cos(angle)+ky*np.sin(angle))/q,0.,1.)
        profile=(.21+direction**power)*np.exp(-.531*(np.log(q*scale)/sigma)**2)
        J+=rfft2(rng.standard_normal((n,n),dtype='f4'))*(profile/q**2)*amp
    J[0,0]=0.
    s=irfft2(1j*J*kx);t=irfft2(1j*J*ky)
    adjust=.291/np.sqrt(np.mean(s*s+t*t))
    sy=s*adjust;ty=t*adjust
    # An analytic normal with exact edge continuity even after texture filtering.
    N=np.dstack((-sy,-ty,np.ones_like(s)))
    N/=np.sqrt((N*N).sum(axis=2,keepdims=True))
    c=np.clip(np.round(N*127.5+127.5),0,255).astype('u1')
    Image.fromarray(c).save(fp,compress_level=1)
    print('slope',N.shape,np.std(N,axis=(0,1)),np.min(N,axis=(0,1)),flush=True)
    return fp
if __name__=='__main__':print(makefield())

