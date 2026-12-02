"""Original photographic-scale bronze material maps, not scans or ancient alloy measurements."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
SIZE=2048
def generate(out):
    out.mkdir(parents=True,exist_ok=False)
    rng=np.random.default_rng(198928187)
    def noise(n):
        a=rng.integers(0,256,(n,n),dtype=np.uint8)
        return np.asarray(Image.fromarray(a).resize((SIZE,SIZE),Image.Resampling.BICUBIC),dtype=np.float32)/255
    broad=noise(16);medium=noise(128);micro=noise(1024)
    yy,xx=np.mgrid[0:SIZE,0:SIZE].astype(np.float32)
    # Fine use marks and subtle uneven reflectance, not excavated corrosion.
    r=np.hypot(xx-SIZE/2,yy-SIZE/2)
    turn=(.5+.5*np.sin(r*.31+medium*1.5))**12
    scratch=np.zeros((SIZE,SIZE),dtype=np.float32)
    from PIL import ImageDraw,ImageFilter
    im=Image.new("L",(SIZE,SIZE));draw=ImageDraw.Draw(im)
    for i in range(720):
        x,y=rng.integers(0,SIZE,2);length=rng.integers(8,125)
        a=rng.uniform(0,6.2831853)
        draw.line((int(x),int(y),int(x+length*np.cos(a)),int(y+length*np.sin(a))),fill=int(rng.integers(30,160)),width=1)
    scratch=np.asarray(im.filter(ImageFilter.GaussianBlur(.45)),dtype=np.float32)/255
    stain=np.clip((broad-.43)*1.4,0,.55)*(.5+medium*.5)
    color=np.stack([.66-.22*stain+.022*micro,.45-.15*stain+.018*micro,.25-.075*stain+.012*micro],axis=-1)
    rough=np.clip(.34+.30*stain+.10*medium+.09*scratch+.025*turn,.25,.76)
    # Micro-height only. Avoid physically implausible deep gouges.
    h=.10*medium+.025*micro-.15*scratch+.035*turn
    dy,dx=np.gradient(h)
    normal=np.stack([-dx*1.8,dy*1.8,np.ones_like(h)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    mr=np.stack([np.ones_like(rough),rough,np.full_like(rough,.96)],axis=-1)
    maps={"basecolor.png":color,"normal.png":normal*.5+.5,"metalrough.png":mr}
    hashes={}
    for name,a in maps.items():
        p=out/name;Image.fromarray(np.uint8(np.clip(a,0,1)*255+.5)).save(p);hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    (out/"maps.json").write_text(json.dumps({"size":SIZE,"seed":198928187,"files":hashes,"visual_approved":False,"historical_approved":False,"publication_approved":False},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);generate(p.parse_args().out)
