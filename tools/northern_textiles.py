"""Original textile material auditions from the dated northern evidence ledger.
No sampled museum pixels, no claim to measured dye colors or exact garment.
Uses the existing PNG writer. Does not modify any sealed garment or VAT.
"""
import argparse,hashlib,json,math,random
from pathlib import Path
import textile_microdetail as base

SIZE=512
def maps(order):
    if order["weave"] not in ("plain","twill","basket"):raise ValueError("Unknown weave")
    warp, weft=order["warp_srgb"], order["weft_srgb"]
    for color in (warp,weft):
        if len(color)!=3 or any(type(x)!=int or not 0<=x<=255 for x in color):raise ValueError("Invalid color")
    rng=random.Random(7234)
    # 32 x 32 yarns, integer twill repeat. A tile spans 32 mm in
    # the shader; this is a design assumption, not a measured artifact.
    count=32;pitch=SIZE/count
    variation=[rng.uniform(.94,1.06) for _ in range(count)]
    height=[];albedo=[]
    checked=order["id"]=="wool-red-blue-check" or order.get("pattern")=="checked"
    striped=order.get("pattern")=="weft-stripes"
    accent=order.get("accent_srgb",weft)
    if len(accent)!=3 or any(type(x)!=int or not 0<=x<=255 for x in accent):raise ValueError("Invalid accent color")
    def color(i,primary,secondary):
        return secondary if checked and (i//8)%2 else primary
    for y in range(SIZE):
        hr=[];ar=[]
        for x in range(SIZE):
            u=(x+.65*math.sin(2*math.pi*3*y/SIZE))%SIZE
            v=(y+.55*math.sin(2*math.pi*5*x/SIZE))%SIZE
            i,j=int(u/pitch),int(v/pitch)
            if order["weave"]=="plain":warp_top=(i+j)%2==0
            elif order["weave"]=="twill":warp_top=(i-j)%4<2
            else:warp_top=(i//2+j//2)%2==0
            a=math.exp(-((u%pitch-pitch/2)/(pitch*.36))**2)*variation[i]
            b=math.exp(-((v%pitch-pitch/2)/(pitch*.36))**2)*variation[j]
            upper,lower=(a,b) if warp_top else (b,a)
            # Continuous yarn envelopes, with crossing relief localized to
            # the overlap rather than a discontinuous square cell.
            overlap=min(a,b)
            h=max(a,b)+.12*overlap+.10*(upper-lower)*overlap
            hr.append(h)
            ca=color(i,warp,weft);cb=color(j,weft,warp)
            if striped and j%32 in (3,4,18,19):cb=accent
            # At a crossing, the upper yarn occludes the lower. Fade the
            # preference through the yarn gaps to avoid checkerboard steps.
            mix=max(0.,min(1.,(a+.12)/(a+b+.24)+(.18 if warp_top else -.18)*overlap))
            mod=.96+.045*h+.012*math.sin(math.tau*(x*7+y*3)/SIZE)
            ar.extend(max(0,min(255,round((mix*c+(1-mix)*d)*mod))) for c,d in zip(ca,cb))
        height.append(hr);albedo.append(ar)
    normal=[];rough=[]
    for y in range(SIZE):
        nr=[];rr=[]
        for x in range(SIZE):
            dx=.14*(height[y][(x+1)%SIZE]-height[y][(x-1)%SIZE])
            dy=.14*(height[(y+1)%SIZE][x]-height[(y-1)%SIZE][x])
            length=math.sqrt(1+dx*dx+dy*dy)
            nr.extend(round(255*(a/length*.5+.5)) for a in (-dx,dy,1))
            value=round(255*(.87+.035*height[y][x]));rr.extend([value]*3)
        normal.append(nr);rough.append(rr)
    return {"albedo.png":base.png(albedo,SIZE),"normal.png":base.png(normal,SIZE),"roughness.png":base.png(rough,SIZE)}

def generate(evidence,out):
    doc=json.loads(evidence.read_text(encoding="utf-8"));out.mkdir(parents=True,exist_ok=False)
    sources={s["id"]:s for s in doc["sources"]}
    rows=[]
    for order in doc["candidates"]:
        if not set(order["source_ids"])<=sources.keys():raise ValueError("Unresolved source")
        if not order["id"].startswith("wool-") or "/" in order["id"]:raise ValueError("Invalid candidate id")
        target=out/order["id"];target.mkdir()
        files={}
        for name,data in maps(order).items():
            (target/name).write_bytes(data);files[name]=hashlib.sha256(data).hexdigest()
        rows.append({"id":order["id"],"weave":order["weave"],"source_ids":order["source_ids"],"tile_m":.032,"resolution":SIZE,"files":files,"historical_approved":False,"visual_approved":False})
    (out/"receipt.json").write_text(json.dumps({"evidence_sha256":hashlib.sha256(evidence.read_bytes()).hexdigest(),"candidates":rows,"publication_approved":False},indent=2)+"\n")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--evidence",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();generate(a.evidence,a.out)
