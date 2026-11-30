"""Generate original procedural tileable forest-floor PBR starting maps.
These are candidates, not scanned materials or historical evidence."""
import argparse,math,random
from pathlib import Path
import studio,art

def generate(out,size,seed):
    from PIL import Image
    if size not in (256,512,1024,2048):raise ValueError("Unsupported tile size")
    out.mkdir(parents=True,exist_ok=True)
    manifest=out/"material.json"
    if manifest.exists():
        old=studio.read(manifest)
        if old["seed"]!=seed or old["size"]!=size or old["code"]!=studio.digest(Path(__file__)) or not all((out/name).is_file() and studio.digest(out/name)==h for name,h in old["files"].items()):
            raise ValueError("Existing material candidate mismatch; preserve output")
        print("Cached material",out);return
    if any(out.glob("*.png")):raise ValueError("Unsealed existing material; preserve and inspect")
    rng=random.Random(seed)
    layers=[]
    for n in (8,32,128):
        grid=[[rng.random() for _ in range(n)] for _ in range(n)]
        layers.append((n,grid))
    def noise(x,y,n,g):
        u=x*n/size;v=y*n/size
        i=int(u);j=int(v);a=u-i;b=v-j
        a=a*a*(3-2*a);b=b*b*(3-2*b)
        return (g[j%n][i%n]*(1-a)+g[j%n][(i+1)%n]*a)*(1-b)+(g[(j+1)%n][i%n]*(1-a)+g[(j+1)%n][(i+1)%n]*a)*b
    heights=[sum(w*noise(x,y,n,g) for w,(n,g) in zip((0.50,0.33,0.17),layers)) for y in range(size) for x in range(size)]
    images={k:Image.new("RGB" if k in ("basecolor","normal") else "L",(size,size)) for k in ("basecolor","normal","roughness","height")}
    pixels={k:im.load() for k,im in images.items()}
    for y in range(size):
        for x in range(size):
            h=heights[y*size+x]
            dx=(heights[y*size+(x+1)%size]-heights[y*size+(x-1)%size])*5
            dy=(heights[((y+1)%size)*size+x]-heights[((y-1)%size)*size+x])*5
            length=math.sqrt(dx*dx+dy*dy+1)
            pixels["basecolor"][x,y]=(int(39+66*h),int(31+49*h),int(20+32*h))
            pixels["normal"][x,y]=tuple(round((v/length*0.5+0.5)*255) for v in (-dx,dy,1))
            pixels["roughness"][x,y]=int(165+65*h)
            pixels["height"][x,y]=int(h*255)
    result={}
    for k,im in images.items():
        file=out/(k+".png");im.save(file);result[file.name]=studio.digest(file)
    art.record(out/"material.json",{"status":"candidate","seed":seed,"size":size,"code":studio.digest(Path(__file__)),"files":result,
               "note":"Tileable procedural soil base; not photogrammetry, leaf geometry, or a reviewed historical material. Normal map OpenGL convention."})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("episode");p.add_argument("--out",type=Path,required=True);p.add_argument("--size",type=int,default=1024);p.add_argument("--seed",type=int,default=308);a=p.parse_args()
    studio.episode_folder(a.episode);generate(a.out.resolve()/a.episode/"soil",a.size,a.seed)
