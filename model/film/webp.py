"""The light, self-playing copy for the front page. Run: python3 webp.py FILM.mp4 OUT.webp [width fps quality]"""
import subprocess,sys,os
from PIL import Image
src,out=sys.argv[1:3]; w,fps,q=(int(x) for x in (sys.argv[3:6] or (640,12,40))); h=w*9//16
raw=subprocess.run(["ffmpeg","-loglevel","error","-i",src,"-vf",f"fps={fps},scale={w}:{h}:flags=lanczos,hqdn3d=2:2:4:4","-f","rawvideo","-pix_fmt","rgb24","-"],capture_output=True,check=True).stdout
n=len(raw)//(w*h*3); F=[Image.frombytes("RGB",(w,h),raw[i*w*h*3:(i+1)*w*h*3]) for i in range(n)]
F[0].save(out,save_all=True,append_images=F[1:],duration=round(1000/fps),loop=0,quality=q,method=4,kmin=23,kmax=24)
print(n,"frames",os.path.getsize(out)//1024,"KB")
