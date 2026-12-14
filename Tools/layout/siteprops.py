"""Stock intake for Hongyadong, with a shared material set for each scan.
All locations expressed in metres. Large landscape elements use metre-scale
roots and all small props have a contact pivot on the lowest vertex."""
from canopy import tree,source
from scans import *
from craft import *
class Kit:
    def __init__(self,w):
        self.w=w;self.meta={};self.assets={}
    def register(self,key):
        if key in self.meta:return self.meta[key][0]
        w=self.w
        base=key.split('_')[0]
        if key in ('fiddle','tree','plane'):
            tree(w,key);name='Tree_'+key
            self.meta[key]=(name,np.array([1.,1.,1.]))
            return name
        sub=int(key.split('_')[-1]) if '_' in key else None
        if base not in self.assets:
            if base.startswith('scoot'):
                self.assets[base]=Source(assets/'Mint/Crowd'/(cycles[int(base[-1])]+'.glb'))
            else:self.assets[base]=source(base)
        scan=self.assets[base]
        natural=base in ['bush','tuft','trail','hedge']
        land=base in ['rock','cliff']
        group='Foliage' if natural else 'Geology' if land else 'Markets'
        distant=base in ['parkbench','bush','plant','flowerbox','utility','plastic']
        small=base in ['pear','lychee','pomegranate','green','bucket','tea','box','pot','cook','lamp','cablebox','stool','urn','tuft','broom']
        far=0. if land else 154. if distant or base.startswith('scoot') else 57. if small else 96.
        name='Scan_'+key
        m,dim=assignmodel(w,scan,name,group,kind='leaves' if natural else 'prop',sub=sub,cull=far,gi=not (natural or small),nanite=True)
        for k in list(m.faces):
            key2='Scan_'+base+'_M'+k.split('_M')[-1]
            if key2!=k:
                if key2 not in w.mats:w.mat(dict(w.mats[k],name=key2))
                m.faces[key2]=m.faces.pop(k)
            if natural:w.mats[key2].update(two=True,strength=1.177,metal=0.)
            if base in ('hedge','tuft','trail','bush'):w.mats[key2].update(rough=.672)
        w.freeze(m)
        self.meta[key]=(name,dim)
        return name
    def size(self,key):
        self.register(key);return self.meta[key][1]
    def place(self,key,p,yaw=0.,scale=1.,block=False,pitch=0.,roll=0.):
        w=self.w
        mesh=self.register(key)
        w.place(mesh,p,yaw,scale,pitch,roll)
        if block:
            sx,sy,sz=self.size(key)*scale
            w.collide(add(p,(0,0,float(sz*.49))),(float(sx*.858),float(sy*.858),float(sz*.976)),yaw)
    def local(self,F,key,p,yaw=0.,scale=1.,block=False):
        self.place(key,F.at(p),yaw+F.angle,scale,block)
def study():
    w=World('PropTest');k=Kit(w)
    sets=[['tea','seat','woodchair','fold','plastic','trestle'],['lychee','pomegranate','pear','pot','cook','urn'],
          ['bin_2','bin_4','binbag','broom','bucket','ladder'],['crate','box','basket','plant','green','flowerbox'],
          ['cablebox','utility','flowers','lamp','parkbench','hedge'],['scoot1','scoot2','scoot3','trail','bush_1','tuft_0'],
          ['rock_0','rock_2','rock_3','rock_4','rock_5','cliff']]
    for i,row in enumerate(sets):
        dx=17.*i
        for j,key in enumerate(row):
            dims=k.size(key)
            k.place(key,(dx,(j-2.5)*1.442,0.),-28,1.12/float(max(dims)))
        w.cams.append(dict(id='P%d'%i,loc=[dx+6.42,.02,2.2],aim=[dx,0.,.456],hfov=70.))
        print('group',i,flush=True)
    w.save()
if __name__=='__main__':study()

