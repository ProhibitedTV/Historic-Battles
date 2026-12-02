"""Original greyware clay maps. Illustrative unglazed surface, not a museum scan."""
import argparse,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
SIZE=2048
def generate(out):
    out.mkdir(parents=True,exist_ok=False)
    rng=np.random.default_rng(535293)
    def noise(n):
        a=rng.integers(0,256,(n,n),dtype=np.uint8)
        # Wrap the sample before bicubic resizing so the cylindrical seam
        # does not introduce a hard color discontinuity.
        a=np.pad(a,((0,0),(1,1)),mode="wrap")
        x=np.asarray(Image.fromarray(a).resize((SIZE+2*SIZE//n,SIZE),Image.Resampling.BICUBIC),dtype=np.float32)/255
        return x[:,SIZE//n:SIZE//n+SIZE]
    broad=noise(16);grain=noise(256);fine=noise(1024)
    y,x=np.mgrid[:SIZE,:SIZE].astype(np.float32)
    striation=np.sin(y*.27+1.4*np.sin(x*2*np.pi/SIZE*3)+grain*.8)
    fleck=np.maximum(0,fine-.78)*3
    value=.35+.12*(broad-.5)+.055*(grain-.5)+.025*(fine-.5)+.014*striation+.022*fleck
    base=np.stack([value*1.035,value,value*.96],axis=-1)
    rough=np.clip(.79+.11*(grain-.5)+.06*(broad-.5)-.018*striation,.60,.93)
    h=.12*grain+.04*fine+.025*striation+.04*fleck
    dy,dx=np.gradient(h)
    normal=np.stack([-dx*1.6,dy*1.6,np.ones_like(h)],axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    mr=np.stack([np.ones_like(rough),rough,np.zeros_like(rough)],axis=-1)
    hashes={}
    for name,arr in {"basecolor.png":base,"normal.png":normal*.5+.5,"metalrough.png":mr}.items():
        p=out/name;Image.fromarray(np.uint8(np.clip(arr,0,1)*255+.5)).save(p)
        hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
    (out/"maps.json").write_text(json.dumps({"size":SIZE,"seed":535293,"files":hashes,"metallic":0,"visual_approved":False,"publication_approved":False},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);generate(p.parse_args().out)
