"""Words, counters and charts over the rendered frames. All figures come from film_data.npz.
Run: python3 film_overlay.py FRAMES OUT.mp4 [webp-frames-dir]"""
import os,sys,glob,subprocess
import numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import film_time as F
sm,pulse=F.sm,F.pulse
HERE=os.path.dirname(os.path.abspath(__file__)); D=dict(np.load(os.path.join(HERE,"film_data.npz")))
W,H=F.W,F.H; SS=1
FD=os.environ.get("FILM_FONTS","/usr/share/fonts/opentype/inter")
_f={}
def font(s,w="Medium"):
    k=(s,w)
    if k not in _f: _f[k]=ImageFont.truetype(f"{FD}/Inter{'Display' if s>=30 else ''}-{w}.otf",s)
    return _f[k]
INK,SOFT=(244,247,250),(168,182,196); BLUE,AMB,GRN,RED=(74,158,255),(255,184,74),(70,226,150),(255,112,72)
class Lay:
    def __init__(s): s.im=Image.new("RGBA",(W,H),(0,0,0,0)); s.d=ImageDraw.Draw(s.im)
    def text(s,x,y,t,size,col=INK,a=1.,w="Medium",anchor="ls",track=0):
        if a>.01: s.d.text((x,y),t,font=font(size,w),fill=(*col,int(255*a)),anchor=anchor)
    def num(s,x,y,t,size,col=INK,a=1.,w="SemiBold",right=False):
        """figures on a fixed pitch, so racing counters do not shake"""
        f=font(size,w); p=f.getlength("0"); ws=[p if c.isdigit() else f.getlength(c) for c in t]; x-=sum(ws) if right else 0
        for c,q in zip(t,ws): s.d.text((x+q/2,y),c,font=f,fill=(*col,int(255*a)),anchor="ms"); x+=q
        return x
    def line(s,p,col,a=1.,w=2): s.d.line([tuple(map(float,q)) for q in p],fill=(*col,int(255*a)),width=w)
    def bar(s,x,y,w,h,col,a=1.): s.d.rounded_rectangle((x,y,x+max(w,h),y+h),h/2,fill=(*col,int(255*a)))
def shade(im,t,parts):
    """a soft dark edge behind the words"""
    for side,a in parts:
        if a<=.01: continue
        n={"b":240,"l":560,"r":470,"t":190}[side]; g=np.linspace(1,0,n)**1.3*a*(.93 if side=='r' else .80)
        if side=="b": im[H-n:]*=(1-g[::-1])[:,None,None]
        if side=="t": im[:n]*=(1-g)[:,None,None]
        if side=="l": im[:,:n]*=(1-g)[None,:,None]
        if side=="r": im[:,W-n:]*=(1-g[::-1])[None,:,None]
CAP=[(.9,4.9,"MADANG","A 3D AI accelerator, pictured as a product"),
     (5.6,9.8,"One tray, eight modules","About 10.7 kW of chips, 40 L/min of water"),
     (11.4,14.6,"Under the cover","A one-piece water block on the package"),
     (15.6,22.8,"Cold in, warm out","4 mm in each fine channel, then straight up"),
     (27.2,31.2,"A second plate below","The memory is turned over to face it"),
     (32.2,36.3,"The whole package","8 compute dies, 9 HBM stacks, 288 GB")]
LAB=[("topduct",14.4,"Water ducts","cold beside warm"),("top",11.8,"Upper plate","one piece with its post"),("core",10.4,"8 compute dies","a ring around the post"),("sram",8.7,"SRAM layer","the shortcut between dies"),
     ("hbm",5.2,"9 HBM stacks","turned over"),("frame",1.2,"Frame","power and signals"),("low",1.2,"Lower plate","cools the memory"),("lowduct",-1.,"Water ducts","2 of 5 L/min")]
fmt=lambda v:f"{v:,.0f}"
def legend(L,x,y,w,lo,hi,a,cols,unit="°C"):
    c=np.array(cols); g=np.linspace(0,1,w); i=g*(len(c)-1); k=np.minimum(i.astype(int),len(c)-2); f=(i-k)[:,None]; q=((c[k]*(1-f)+c[k+1]*f)**(1/2.2)*255).clip(0,255)
    for j in range(w): L.d.line((x+j,y,x+j,y+9),fill=(*map(int,q[j]),int(255*a)))
    L.text(x,y+32,f"{lo} {unit}",20,SOFT,a); L.text(x+w,y+32,f"{hi} {unit}",20,SOFT,a,anchor="rs")
WC=[(.01,.10,1.),(.03,.45,1.),(.35,.55,.95),(1.,.35,.08),(1.,.08,.02)]; HC=[(.02,.03,.16),(.06,.12,.55),(.32,.08,.62),(.80,.10,.32),(1.,.36,.05),(1.,.82,.25)]
def stat(L,x,y,big,unit,small,a,col=INK,size=54,right=False):
    if right: L.text(x,y,unit,24,SOFT,a,anchor="rs"); e=x-font(24).getlength(unit)-8; L.num(e,y,big,size,col,a,right=True); L.text(x,y+30,small,21,SOFT,a,anchor="rs")
    else: e=L.num(x,y,big,size,col,a); L.text(e+8,y,unit,24,SOFT,a); L.text(x,y+30,small,21,SOFT,a)
def overlay(t):
    L=Lay(); sh=[]
    for a,b,h,s in CAP:
        k=pulse(t,a,a+.6,b-.5,b)
        if k>.01:
            y=H-112-14*(1-sm(t,a,a+.7)); L.text(56,y,h,56 if h!="MADANG" else 76,INK,k,"SemiBold"); L.text(58,y+40,s,27,(214,223,232),k); sh.append(("b",k))
    k=pulse(t,16.6,17.4,22.3,22.9)                                       # water
    if k>.01:
        u=float(sm(t,16.8,20.4)); q=1+4*u; stat(L,W-56,96,f"{q:.1f}","L/min","water through one package",k,right=True)
        stat(L,W-56,190,f"{np.interp(q,D['Q'],D['q_out']):.1f}","°C","leaving, from 40.0 °C in",k,right=True); stat(L,W-56,284,f"{np.interp(q,D['Q'],D['q_dp']):.1f}","kPa","pressure needed",k,right=True); legend(L,W-316,344,260,40,45,k,WC); L.text(W-56,402,"water colours at 5 L/min",19,SOFT,k,anchor="rs"); sh.append(("r",k*.95))
    if 37.<t<47.6:                                                       # layer names, following the camera
        o=F.offsets(t); wide=sm(t,44.6,46.2); out=1-sm(t,46.9,47.5)
        for i,(l,z,h,s) in enumerate(LAB):
            side=1 if i%2==0 else -1; e,r,u,f,_=F.basis(t); r2=r[:2]/np.linalg.norm(r[:2]); q=F.project(t,[*(r2*side*20.5),z+o[l]])[0]; vis=float(sm(q[1],60,150)*(1-sm(q[1],H-190,H-100))); vis=max(vis*(1-wide),float(wide))*out*float(sm(t,37.6+.1*i,38.4+.1*i))
            if vis<.02: continue
            x=q[0]+side*(46+30*(1-wide)); y=q[1]; L.line([(q[0],y),(x,y)],SOFT,vis*.9); L.d.ellipse((q[0]-4,y-4,q[0]+4,y+4),fill=(*INK,int(255*vis))); an="ls" if side>0 else "rs"; x+=side*12
            if wide<.5: L.text(x,y+4,h,38,INK,vis*(1-2*wide),"SemiBold",an); L.text(x,y+38,s,25,(205,215,225),vis*(1-2*wide),anchor=an)
            else: L.text(x,y+10,h,30,INK,vis*(2*wide-1),"SemiBold",an)
    k=pulse(t,48.2,48.8,55.0,55.6)                                       # the solver at work
    if k>.01:
        n=len(D["conv"]); i=float(sm(t,48.6,53.8)*(n-1)); q=int(i); q1=min(q+1,n-1); m=D["conv"][q]*(1-i+q)+D["conv"][q1]*(i-q); done=sm(t,53.5,54.0)
        L.text(56,H-112,"Solving the heat",56,INK,k,"SemiBold"); L.text(58,H-72,"Every cell of the package, until the numbers settle",27,(214,223,232),k); sh+=[("b",k),("r",k),("t",k)]
        rows=m[4:-4:6,4:-4:8]; 
        for a in range(min(12,rows.shape[0])):
            for b in range(5): v=rows[a,(b*2)%rows.shape[1]]; c=np.clip((v-40)/40,0,1); L.num(W-56-(4-b)*72,64+a*27,f"{v:.1f}",21,(int(120+135*c),int(170-60*abs(c-.4)),int(255-190*c)),k*(.45+.45*c)*(1-.0*done),"Medium",right=True)
        stat(L,W-56,456,f"{m.max():.1f}","°C","hottest memory cell",k,right=True,col=INK if done<.5 else GRN); L.num(W-56,528,f"{D['step'][q]}",34,INK,k,right=True); L.text(W-56,555,"step of the solver",21,SOFT,k,anchor="rs"); L.num(W-56,612,f"{D['res'][q]:.1e}",34,INK,k,right=True); L.text(W-56,639,"error left",21,SOFT,k,anchor="rs"); legend(L,58,64,300,40,80,k,HC)
    k=pulse(t,57.2,57.9,61.9,62.5)
    if k>.01:
        L.text(56,H-112,"Heat leaves both ways",56,INK,k,"SemiBold"); L.text(58,H-72,"Cores into the upper plate, memory into the lower one",27,(214,223,232),k); u=float(sm(t,57.6,59.6)); stat(L,W-56,210,f"{40+17.6*u:.1f}","°C","hottest core",k,right=True); stat(L,W-56,420,f"{40+26.3*u:.1f}","°C","hottest memory",k,right=True); L.text(W-56,484,"limit 85 °C",21,SOFT,k,anchor="rs"); stat(L,W-56,112,f"{100*u:.0f}","%","load, water at 40 °C",k,right=True,col=AMB); sh+=[("b",k*.7)]
    k=pulse(t,64.4,65.0,73.4,74.)                                        # language model
    if k>.01:
        v=int(1+63*float(sm(t,65.0,70.6))+1e-6); i=min(int(v)-1,63); f=lambda c:np.interp(v,D["users"],D[c]); ms=f("mem_ms"); done=sm(t,70.4,71.)
        L.text(56,H-112,"Running a 70B language model",56,INK,k,"SemiBold"); x=58
        for col,s in((BLUE,"memory to core"),(GRN,"core to core"),(AMB,"results out")): L.d.ellipse((x,H-87,x+14,H-73),fill=(*col,int(255*k))); L.text(x+22,H-72,s,25,(214,223,232),k); x+=48+font(25).getlength(s)
        stat(L,W-56,112,fmt(f("tok_u")),"tokens/s","all users together",k,right=True,size=72,col=INK if done<.5 else AMB); stat(L,W-56,216,f"{int(v)}","users" if v>=2 else "user","at the same time",k,right=True); stat(L,W-56,310,"36.0","TB/s","memory speed, full rate",k,right=True); sh+=[("b",k),("r",k)]
        for r in range(9):                                               # the sweep itself, line by line
            j=i-r
            if j<0: break
            a=k*(1-r/9)*.75; y=384+r*26; L.num(W-330,y,f"{D['users'][j]:d}",20,SOFT,a,"Medium",right=True); L.num(W-190,y,fmt(D["tok_u"][j]),20,(205,215,225),a,"Medium",right=True); L.num(W-88,y,f"{D['mem_ms'][j]:.2f}",20,SOFT,a,"Medium",right=True); L.text(W-56,y,"ms",18,SOFT,a,anchor="rs")
    k=pulse(t,75.6,76.4,86.9,87.5)                                       # water classes
    if k>.01:
        T=F.water_T(t); f=lambda c:float(np.interp(T,D["F"],D[c])); now=[c for c in F.CLS if t>=c[0]-.5]; name=(now or F.CLS[:1])[-1][2]; sh+=[("t",k*.6),("b",k)]
        L.text(W/2,66,f"ASHRAE {name}",46,INK,k,"SemiBold","ms"); s=f"{T:.0f} °C water at the chip"; L.text(W/2,102,s,26,(214,223,232),k,anchor="ms")
        for i,(_,_,n) in enumerate(F.CLS): L.bar(W/2-140+i*58,120,48,5,INK if n==name else (90,104,118),k)
        for x,h,d,col in((330,"Published design","base",AMB),(W-330,"Improved version","new",BLUE)):
            L.text(x,H-150,h,30,INK,k,"SemiBold","ms"); s=f(d+"_sum"); w=470; L.bar(x-w/2,H-134,w,9,(58,68,80),k); L.bar(x-w/2,H-134,w*s/36,9,col,k)
            L.num(x-w/2,H-84,f"{s:.1f}",42,INK,k); L.text(x-w/2+104,H-84,"TB/s",22,SOFT,k); L.num(x+w/2-62,H-84,fmt(f(d+"_tok")),42,INK,k,right=True); L.text(x+w/2,H-84,"tok/s",22,SOFT,k,anchor="rs"); hb=f(d+"_hbm"); L.text(x,H-52,f"memory {hb:.0f} °C"+(", held at its limit" if hb>84.5 else ", full speed"),24,(214,223,232),k,anchor="ms")
    k=pulse(t,91.2,92.,99,100)                                           # the end card
    if k>.01:
        L.text(56,108,"MADANG",76,INK,k,"SemiBold"); L.text(60,148,"Improved version, 40 °C water at the chip",26,(214,223,232),k); u=float(sm(t,91.4,93.2)); sh+=[("b",k),("b",k*.6),("t",k)]
        for x,b,un,s in((58,"36.0","TB/s","memory speed"),(360,fmt(D['tok_u'][-1]),"tok/s","64 users, 70B model"),(740,f"{D['new_map'][8].max():.1f}","°C","hottest memory")): stat(L,x,H-104,b,un,s,k,size=60)
        L.text(W-56,H-40,"github.com/tak2-08/madang-3d-accelerator",20,(200,210,220),k,anchor="rs")
    L.text(56,H-22,"Concept, paper estimates. Not a real product, not to scale.",19,(150,163,176),float(sm(t,.6,1.4)))
    return L.im,sh
_v=None
CUTS=(1788,2103)                                                         # the two scene changes, softened into dissolves
def frame(src,i,n=9):
    im=load(f"{src}/{i:05d}.png")
    for c in CUTS:
        if c-n<=i<c+n: o=load(f"{src}/{(c if i<c else c-1):05d}.png"); k=.5+.5*(i+.5-c)/n; k=k*k*(3-2*k); im=Image.blend(im,o,k if i<c else 1-k)
    return im
def load(p):
    im=Image.open(p).convert('RGB'); return im if im.size==(W,H) else im.resize((W,H),Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.2,55,2))
def finish(im,t):
    """glow, vignette, fades and words"""
    global _v
    a=np.asarray(im.convert("RGB"),np.float32)/255
    s=im.convert("RGB").resize((W//4,H//4),Image.BILINEAR); b=np.asarray(s,np.float32)/255; b=np.clip(b-.62,0,1)*1.6; g=Image.fromarray((np.clip(b,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)).resize((W,H),Image.BILINEAR); a=1-(1-a)*(1-.40*np.asarray(g,np.float32)/255)
    if _v is None: y,x=np.mgrid[-1:1:H*1j,-1:1:W*1j]; _v=(1-.30*np.clip((x*x*.7+y*y*.6),0,1)**1.4)[...,None].astype(np.float32)
    a=a*_v; o,sh=overlay(t); a=a.copy(); shade(a,t,sh); a*=float(sm(t,0,.8)*(1-sm(t,F.END-.7,F.END-.05)))
    q=o.getchannel('A').resize((W//2,H//2),Image.BILINEAR).filter(ImageFilter.GaussianBlur(4)).resize((W,H),Image.BILINEAR); a*=1-np.clip(np.asarray(q,np.float32)/255*1.7,0,.72)[...,None]   # a soft shadow, so words read over bright parts
    o=np.asarray(o,np.float32)/255; al=o[...,3:]*float(1-sm(t,F.END-.7,F.END-.05)); return Image.fromarray((np.clip(a*(1-al)+o[...,:3]*al,0,1)*255+.5).astype(np.uint8))
def one(a): src,i=a; return finish(frame(src,i),i/F.FPS).tobytes()
if __name__=="__main__":
    from multiprocessing import Pool
    src,out=sys.argv[1:3]; N=int(F.END*F.FPS)
    p=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(F.FPS),"-i","-","-vf","hqdn3d=1.5:1.5:3:3","-c:v","libx264","-crf","20","-preset","medium","-pix_fmt","yuv420p","-movflags","+faststart",out,
        "-vf","hqdn3d=1.5:1.5:3:3","-c:v","libsvtav1","-preset","6","-crf","43","-g","120","-pix_fmt","yuv420p","-loop","0",os.path.splitext(out)[0]+".avif"],stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(one,((src,i) for i in range(N)),chunksize=4): p.stdin.write(b)
    p.stdin.close(); p.wait()
