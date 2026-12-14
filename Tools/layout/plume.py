"""Nozzle and three concentric light-emitting surfaces for the V01 remote unit.
Growth, wash, ground clearance, steering and orientation are all set by the game."""
from scgeom import *
from math import cos,sin,pi
def jets(w):
    w.mat(spec('V01Flow',kind='pulsejet',rough=.57,glow=1.0))
    m=w.mesh('V01Thruster','Inventory',auto=False,tag='Move_V01Flow',gi=False,shadow=False,nanite=False,cull=36.)
    # Longitudinal UV = time-of-flight coordinate. U is angular with lane tags for the three fields.
    for band,pairs in enumerate([
        [(0,.027),(.049,.036),(.13,.028),(.182,.036),(.227,.028),(.321,.026),(.556,.0013)],
        [(0,.038),(.082,.061),(.19,.048),(.305,.062),(.572,.047),(.89,.019),(1.,.001)],
        [(0,.049),(.08,.09),(.284,.11),(.487,.12),(.798,.112),(.998,.059)]]):
        n=24
        def pos(i,t,r):
            return cos(i*2*pi/n)*r,sin(i*2*pi/n)*r,-t
        for (t0,r0),(t1,r1) in zip(pairs,pairs[1:]):
            for i in range(n):
                a=band*2+i/n;b=a+1/n
                m.quad(pos(i,t0,r0),pos(i+1,t0,r0),pos(i+1,t1,r1),pos(i,t1,r1),'V01Flow','ffffff',
                    uv=[(a,t0),(b,t0),(b,t1),(a,t1)],front=pos(i+.5,0.,1.))
    for i in range(2):w.place(m,(153+i,102,-32.))
    w.freeze(m)
    m=w.mesh('V01Socket','Inventory',auto=False,tag='Move_V01Hub',gi=False,shadow=False,nanite=False,cull=36.)
    for z,r,h,s,mat,c in [(.026,.038,.012,.047,'VInox','535b64'),(.014,.047,.009,.048,'VBrass','906753'),(.005,.047,.007,.044,'VInox','343b47'),(-.002,.044,.005,.043,'VLace','37ebe2'),(-.007,.042,.012,.031,'VInox','374950'),(-.018,.03,.004,.028,'VLace','a0fff8')]:
        m.tube((0,0,z),(0,0,z-h),r,mat,c,32,s)
    for i in range(12):
        a=i*pi/6
        m.box((.041*cos(a),.041*sin(a),.014),(.014,.004,.018),'VInox','535357',rot=i*30,bevel=.0012)
    for i in range(2):w.place(m,(153+i,102,-32.))
    w.freeze(m)

