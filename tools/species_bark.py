"""Independent species-directed procedural PBR bark, not photographed or historically recovered.
All generated maps share one periodic height field and metre-scale UV convention.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
import studio,produce
REFERENCES={
    "oak":"https://www.keele.ac.uk/arboretum/ourtrees/speciesaccounts/pedunculateoak/",
    "beech":"https://www.woodlandtrust.org.uk/trees-woods-and-wildlife/british-trees/a-z-of-british-trees/common-beech/"
}
def noise(size,grid_x,grid_y,rng):
    # Periodic interpolated value noise; no duplicated edge pixels.
    table=rng.random((grid_y,grid_x))
    u=np.arange(size)*grid_x/size;v=np.arange(size)*grid_y/size
    ix=np.floor(u).astype(int);iy=np.floor(v).astype(int)
    x=u-ix;y=v-iy;x=x*x*(3-2*x);y=y*y*(3-2*y)
    a=table[iy[:,None],ix[None,:]];b=table[iy[:,None],(ix[None,:]+1)%grid_x]
    c=table[(iy[:,None]+1)%grid_y,ix[None,:]];d=table[(iy[:,None]+1)%grid_y,(ix[None,:]+1)%grid_x]
    return (a*(1-x)+b*x)*(1-y[:,None])+(c*(1-x)+d*x)*y[:,None]
def fields(name,size=1024):
    if name not in REFERENCES or size not in (128,256,512,1024):raise ValueError("Uncommissioned species or map size")
    rng=np.random.default_rng(8108 if name=="oak" else 8109)
    x=np.arange(size)[None,:]/size;y=np.arange(size)[:,None]/size
    broad=noise(size,8,5,rng);fine=noise(size,79,67,rng);grain=noise(size,173,137,rng)
    if name=="oak":
        # Elongated irregular plates with interrupted vertical fissures.
        # Periodic nearest/second-nearest cellular distance, not parallel sine grooves.
        nx,ny=19,7
        u=(x+.034*(noise(size,7,8,rng)-.5))*nx
        v=(y+.052*(noise(size,6,9,rng)-.5))*ny
        ix=np.floor(u).astype(int);iy=np.floor(v).astype(int)
        offsets=rng.uniform(.13,.87,(ny,nx,2))
        first=np.full((size,size),np.inf);second=first.copy()
        for oy in (-1,0,1):
            for ox in (-1,0,1):
                gx=ix+ox;gy=iy+oy
                off=offsets[gy%ny,gx%nx]
                d=(u-gx-off[...,0])**2+(v-gy-off[...,1])**2
                second=np.minimum(second,np.maximum(first,d));first=np.minimum(first,d)
        edge=np.sqrt(second)-np.sqrt(first)
        fissure=np.exp(-edge*14)
        plate=np.clip(edge*3,0,1)
        flake=noise(size,35,28,rng)
        height=np.clip(.45+.27*plate-.37*fissure+.19*(broad-.5)+.12*(flake-.5)+.07*(fine-.5)+.035*(grain-.5),0,1)
        base=np.array([.36,.32,.27]);albedo=base[None,None,:]*(.72+.35*height+.18*broad)[...,None]
        rough=np.clip(.77+.13*(1-height)+.06*(fine-.5),.65,.97)
        relief=.014
    else:
        warp=.016*(noise(size,6,5,rng)-.5)
        etch=np.power(.5+.5*np.cos((y+warp)*np.pi*2*29),15)*np.power(noise(size,13,27,rng),3)
        height=np.clip(.50+.055*(broad-.5)+.040*(fine-.5)+.015*(grain-.5)-.025*etch,0,1)
        base=np.array([.48,.47,.44]);albedo=base[None,None,:]*(.92+.14*broad+.055*(fine-.5)-.09*etch)[...,None]
        rough=np.clip(.71+.11*(broad-.5)+.025*(fine-.5),.58,.84)
        relief=.0025
    # UV tile = one metre; central periodic gradient yields OpenGL tangent-space normal.
    dx=(np.roll(height,-1,axis=1)-np.roll(height,1,axis=1))*size*.5*relief
    dy=(np.roll(height,-1,axis=0)-np.roll(height,1,axis=0))*size*.5*relief
    normal=np.stack((-dx,dy,np.ones_like(height)),axis=-1)
    normal/=np.linalg.norm(normal,axis=-1,keepdims=True)
    return {"basecolor":albedo,"normal":normal*.5+.5,"roughness":rough,"height":height},relief
def build(out,size=1024):
    out.mkdir(parents=True)
    rows={}
    for name,url in REFERENCES.items():
        maps,relief=fields(name,size);folder=out/name;folder.mkdir()
        for key,value in maps.items():
            raw=np.rint(np.clip(value,0,1)*255).astype(np.uint8)
            Image.fromarray(raw).save(folder/(key+".png"))
        files={p.name:studio.digest(p) for p in folder.iterdir()}
        rows[name]={"files":files,"source":url,"tile_metres":1.0,"relief_range_m":relief,"height_std":float(np.std(maps["height"])),"roughness_mean":float(np.mean(maps["roughness"])),"normal_xy_rms":float(np.sqrt(np.mean((maps["normal"][...,:2]*2-1)**2)))}
    if rows["oak"]["height_std"]<=3*rows["beech"]["height_std"] or rows["oak"]["normal_xy_rms"]<=rows["beech"]["normal_xy_rms"]:raise ValueError("Bark morphology not differentiated")
    result={"status":"procedural-species-bark-candidate","size":size,"species":rows,"photographic":False,"historical_approved":False,"visual_approved":False,"production_approved":False}
    produce.write_json(out/"bark.json",result);return result
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);p.add_argument("--size",type=int,default=1024);a=p.parse_args();print(json.dumps(build(a.out,a.size)))
