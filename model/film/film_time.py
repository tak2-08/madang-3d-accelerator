"""The film's clock: camera path, layer offsets and scene switches as functions of time. No renderer needed."""
import numpy as np
from scipy.interpolate import PchipInterpolator as P
FPS,W,H=24,1280,720; END=96.
sm=lambda t,a,b:(lambda u:u*u*u*(u*(6*u-15)+10))(np.clip((t-a)/(b-a),0,1))
def back(t,a,b,s=.9):                                    # ease out with a slight overshoot
    u=np.clip((t-a)/(b-a),0,1)-1; return 1+(s+1)*u**3+s*u*u
def pulse(t,a,b,c,d): return sm(t,a,b)*(1-sm(t,c,d))
# time, target x y z, azimuth, elevation, distance, lens mm, f-stop (0 = all sharp).  mm, degrees; azimuth -90 looks along +y
CAM=[
 (0.0, 150,-330,40,  -132, 6,1420,40,0),
 (3.0, 100,-300,30, -114,15,1180,40,0),
 (6.2, 70,-90,0,    -96,34, 900,40,0),
 (8.6, 30,-10,0,    -68,40, 480,42,6),
 (10.8, 0,0,8,       -58,36, 230,50,4),
 (13.6, 0,0,12,      -52,38, 175,55,4),
 (16.0, 0,0,12,      -48,44, 128,60,4),
 (18.2, -6,-6,13,    -56,33, 62,62,3),
 (21.5, -3,-5,13,      -40,29, 42,62,2.2),
 (24.0, -3,-8,14,      -30,34, 58,62,3),
 (26.6, 0,0,90,      -30,10,  124,58,6),
 (29.0, 0,0,94,      -38,-26,124,58,6),
 (31.2, 0,0,104,     -50,-4, 112,60,6),
 (33.6, 0,0,102,     -54,17, 112,62,6),
 (36.4, 0,0,104,     -46,20, 116,62,8),
 (39.4, 0,0,141,     -36,14, 205,58,10),
 (44.0, 0,0,76,     -14,12, 205,58,10),
 (46.2, 0,0,105,     -6,16,  348,58,14),
 (48.4, 0,0,94,      -14,46, 128,58,12),
 (52.0, 0,0,94,      -32,54, 114,58,14),
 (55.2, 0,0,94,     -46,42, 124,58,14),
 (57.6, 0,0,98,     -58,9, 345,58,14),
 (61.4, 0,0,98,     -74,8,  335,58,14),
 (64.2, 0,0,107,     -66,25, 140,58,9),
 (68.0, 2,-2,107,    -48,27, 122,58,8),
 (72.5, 0,-3,106,    -34,27, 150,56,9),
 (74.6, 0,0,106,     -88,24, 250,50,0),
 (76.6, 0,0,96,     -90,20, 226,50,0),
 (86.4, 0,0,96,     -90,24, 218,50,0),
 (88.4, 0,0,106,     -74,22, 230,56,12),
 (91.4, 0,0,99,     -52,21, 124,60,8),
 (96.0, 0,0,99,     -40,18, 118,60,8),
]
_c=np.array(CAM,float); _p=P(_c[:,0],np.c_[_c[:,1:6],np.log(_c[:,6]),_c[:,7:9]])
def rack_shift(t): return 600*sm(t,.7,4.8)              # the tray stays, the rack moves back
def cam(t):
    v=_p(np.clip(t,0,END)); T=v[:3].copy(); az,el,d=np.radians(v[3]),np.radians(v[4]),np.exp(v[5])
    T[1]+=0 if t>6.2 else 0
    eye=T+d*np.array([np.cos(az)*np.cos(el),np.sin(az)*np.cos(el),np.sin(el)]); return eye,T,v[6],v[7],d
def shift(t): return .12*pulse(t,47.0,49.,55.2,56.6)+.07*pulse(t,56.4,57.6,61.8,63.)+.13*pulse(t,63.6,65.4,73.2,74.4)      # subject moves left to make room for figures
def basis(t):
    e,T,lens,fs,d=cam(t); f=(T-e)/np.linalg.norm(T-e); r=np.cross(f,[0,0,1]); r/=np.linalg.norm(r); return e,r,np.cross(r,f),f,lens
def project(t,p,w=W,h=H):
    e,r,u,f,lens=basis(t); q=np.atleast_2d(p)-e; z=q@f; k=lens/36*w; return np.c_[w/2-shift(t)*w+k*(q@r)/z,h/2-k*(q@u)/z,z]
LIFT=dict(lowduct=-30,low=-19,frame=-7,cols=2,hbm=2,sram=15,core=26,top=38,topduct=48)
ORDER=["topduct","top","core","sram","hbm","cols","frame","low","lowduct"]
def lift_pkg(t): return 90*sm(t,23.6,27.4)
def offsets(t):
    """height added to every layer of the package"""
    o={}; z=lift_pkg(t)
    for i,l in enumerate(ORDER):
        a=36.6+.28*i; e=back(t,a,a+2.1)                                  # apart
        c=1-back(t,88.2+.2*(8-i),90.2+.2*(8-i),.35)                      # and together again
        x=LIFT[l]*e if t<60 else LIFT[l]
        if l in("topduct","top"): x+=95*sm(t,46.2,48.6)-95*sm(t,55.2,57.4)+110*sm(t,62.0,64.2)   # out of the way to see inside, back for the heat, away again
        if l in("low","lowduct","frame") : x-=0
        if l in("sram","core"): x+=70*sm(t,46.6,48.8)-70*sm(t,55.2,57.4)
        if t>=74.5 and t<87.6: x=LIFT_CMP[l]
        if t>=87.6: x=LIFT[l]*c
        o[l]=z+x
    return o
LIFT_CMP=dict(lowduct=-12,low=-7,frame=-200,cols=-200,hbm=0,sram=13,core=23,top=300,topduct=300)
PAIR=38.                                                  # half the distance between the two packages in the comparison
SIDE=lambda t: PAIR if 74.5<=t<87.6 else 0.
CLS=[(77.0,22.,"W17"),(79.2,32.,"W27"),(81.2,37.,"W32"),(83.2,45.,"W40"),(85.0,50.,"W45")]
def water_T(t):
    T=22.
    for (a,x,_),(b,y,_) in zip(CLS,CLS[1:]): T+=(y-x)*sm(t,b-1.0,b-.1)
    return float(T)
