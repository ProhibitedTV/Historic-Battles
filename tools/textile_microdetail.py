"""Original procedural low-contrast woven textile candidate, not an identified archaeological textile.
Periodic tile with irregular yarn pitch and low-amplitude normals. No new dependencies.
"""
import math,random,struct,zlib
SIZE=256
def png(rows,size):
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    raw=b"".join(b"\x00"+bytes(row) for row in rows)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")
def fields(size=SIZE):
    if size!=SIZE:raise ValueError("Commissioned 256px tile only")
    rng=random.Random(7183)
    # Nonuniform periodic yarn centers: 29 warp and 31 weft yarns, subtly
    # different spacings and thicknesses, so the relief is not a sine grating.
    def yarns(count):
        widths=[rng.uniform(.75,1.25) for _ in range(count)]
        total=sum(widths);centers=[];p=0.
        for width in widths:
            step=width*size/total
            centers.append((p+step*.5,rng.uniform(1.25,2.1),rng.uniform(.8,1.2)))
            p+=step
        return centers
    warp,weft=yarns(29),yarns(31)
    def profile(v,centers):
        i=min(range(len(centers)),key=lambda i:abs((v-centers[i][0]+size*.5)%size-size*.5))
        c,s,a=centers[i];d=(v-c+size*.5)%size-size*.5
        return i,a*math.exp(-.5*(d/s)**2)
    # Periodic lateral yarn irregularity; fabric structure has unequal yarn
    # pitch, alternating over/under relief and no high contrast grid lines.
    height=[];color=[]
    for y in range(size):
        hr=[];cr=[]
        for x in range(size):
            i,u=profile(x+.6*math.sin(math.tau*y/size*3)+.3*math.sin(math.tau*y/size*11),warp)
            j,v=profile(y+.5*math.sin(math.tau*x/size*5),weft)
            h=.65*(u if (i+j)%2 else v)+.35*(v if (i+j)%2 else u)
            variation=.008*math.sin(math.tau*(x+y)/size*7)+.005*math.cos(math.tau*(3*x-y)/size)
            hr.append(h)
            cr.append(.96+.035*(h-.5)+variation)
        height.append(hr);color.append(cr)
    albedo=[];normal=[]
    for y in range(size):
        a=[];n=[]
        for x in range(size):
            a.extend(round(255*c*color[y][x]) for c in (.55,.46,.33))
            dx=(height[y][(x+1)%size]-height[y][(x-1)%size])*.06
            dy=(height[(y+1)%size][x]-height[(y-1)%size][x])*.06
            length=math.sqrt(1+dx*dx+dy*dy)
            n.extend(round(255*(v/length*.5+.5)) for v in (-dx,dy,1.))
        albedo.append(a);normal.append(n)
    return albedo,normal
def maps():
    a,n=fields()
    return png(a,SIZE),png(n,SIZE)
