"""Deterministic original skin microdetail tiles. Not a scan or inferred identity."""
import math,random,struct,zlib,hashlib
from pathlib import Path
SIZE=512
def png(size,rows):
    def chunk(kind,data):return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(rows,9))+chunk(b"IEND",b"")
def generate(size=SIZE):
    if size<32 or size%16:raise ValueError("Expected tile size multiple of 16")
    rng=random.Random(91527)
    # Periodic submillimetre depressions with jittered locations, radii and depths.
    h=[0.0]*(size*size)
    for y in range(0,size,8):
        for x in range(0,size,8):
            cx=x+rng.randrange(8);cy=y+rng.randrange(8)
            radius=rng.uniform(.65,1.55);depth=rng.uniform(.20,.62)
            for dy in range(-4,5):
                for dx in range(-4,5):
                    h[((cy+dy)%size)*size+(cx+dx)%size]-=depth*math.exp(-(dx*dx+dy*dy)/(2*radius*radius))
    rows={k:bytearray() for k in ("skin-color.png","skin-normal.png","skin-roughness.png")}
    def q(x):return round(max(0.0,min(1.0,x))*255)
    for y in range(size):
        for row in rows.values():row.append(0)
        for x in range(size):
            i=y*size+x;u=x*math.tau/size;v=y*math.tau/size
            broad=.018*math.sin(3*u+2*v)+.012*math.cos(5*u-3*v)+.009*math.sin(13*u+7*v)
            pore=h[i]
            tone=broad+.035*pore
            # Neutral illustrative warm skin; not a historical complexion estimate.
            rows["skin-color.png"].extend(q(n+tone*t) for n,t in zip((.66,.46,.36),(1.0,.80,.62)))
            dx=(h[y*size+(x+1)%size]-h[y*size+(x-1)%size])*.33
            dy=(h[((y+1)%size)*size+x]-h[((y-1)%size)*size+x])*.33
            length=math.sqrt(1+dx*dx+dy*dy)
            rows["skin-normal.png"].extend(q(n*.5+.5) for n in (-dx/length,dy/length,1/length))
            rough=q(.58+.055*math.sin(4*u-2*v)-.065*pore)
            rows["skin-roughness.png"].extend((rough,rough,rough))
    return {name:png(size,data) for name,data in rows.items()}
def write(out):
    files={}
    for name,data in generate().items():
        path=out/name
        if path.exists():raise ValueError("Preserve existing skin candidate")
        path.write_bytes(data);files[name]=hashlib.sha256(data).hexdigest()
    return {"policy":"original-periodic-skin-microdetail-v1","resolution":[SIZE,SIZE],"files":files,"photographic_scan":False,"visual_approved":False}
