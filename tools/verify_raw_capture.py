"""Verify completed experimental raw capture against a complete PNG reference sequence."""
import argparse,hashlib,struct
from pathlib import Path

def verify(raw,reference,count):
    from PIL import Image
    if type(count) is not int or count<=0:raise ValueError("Positive expected frame count required")
    marker=Path(str(raw)+".complete")
    if not marker.is_file() or marker.read_text().strip()!=str(count):raise ValueError("Missing or inconsistent completion marker")
    paths=sorted(reference.glob("frame*.png"))
    if [p.name for p in paths]!=[f"frame{i:08d}.png" for i in range(count)]:raise ValueError("Reference frame sequence mismatch")
    with raw.open("rb") as f:
        header=f.read(24)
        if len(header)!=24:raise ValueError("Truncated header")
        magic,w,h,fps,bpp=struct.unpack("<8sIIII",header)
        if magic!=b"HBRGBA01" or not 1<=w<=8192 or not 1<=h<=8192 or (fps,bpp)!=(30,4):raise ValueError("Invalid raw format")
        size=w*h*bpp
        if raw.stat().st_size!=24+count*size:raise ValueError("Raw size mismatch")
        hashes=[]
        for i,path in enumerate(paths):
            with Image.open(path) as im:
                if im.size!=(w,h):raise ValueError("Reference dimension mismatch")
                expected=im.convert("RGBA").tobytes()
            data=f.read(size)
            if data!=expected:raise ValueError(f"Pixel mismatch at frame {i}")
            hashes.append(hashlib.sha256(data).hexdigest())
        if f.read(1):raise ValueError("Unexpected raw trailing data")
    return {"frames":count,"resolution":[w,h],"pixel_exact":True,"fps":fps,"rgba_sha256":hashes,"native_audio":False}
if __name__=="__main__":
    import json
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw",type=Path,required=True);p.add_argument("--reference",type=Path,required=True);p.add_argument("--count",type=int,required=True)
    a=p.parse_args();print(json.dumps(verify(a.raw,a.reference,a.count),indent=2))
