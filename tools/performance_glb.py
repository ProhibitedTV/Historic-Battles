"""Normalize Blender's generic active-action name without touching binary data."""
import json,struct,hashlib
from pathlib import Path

def name_animation(path,name):
    raw=path.read_bytes()
    magic,version,size=struct.unpack_from("<4sII",raw)
    if (magic,version,size)!=(b"glTF",2,len(raw)):raise ValueError("Invalid GLB header")
    n,kind=struct.unpack_from("<I4s",raw,12)
    if kind!=b"JSON" or n%4 or 20+n>len(raw):raise ValueError("Invalid GLB JSON chunk")
    doc=json.loads(raw[20:20+n])
    animations=doc.get("animations",[])
    if len(animations)!=1 or animations[0].get("name") not in ("Animation",name):raise ValueError("Unexpected action inventory")
    if not animations[0].get("channels") or [len(s["joints"]) for s in doc.get("skins",[])]!=[163]:raise ValueError("Unexpected rig or animation channels")
    if animations[0]["name"]==name:return
    animations[0]["name"]=name
    encoded=json.dumps(doc,ensure_ascii=False,separators=(",",":")).encode("utf-8")
    encoded+=b" "*(-len(encoded)%4)
    tail=raw[20+n:]
    out=struct.pack("<4sII",b"glTF",2,20+len(encoded)+len(tail))+struct.pack("<I4s",len(encoded),b"JSON")+encoded+tail
    tmp=path.with_suffix(".tmp");tmp.write_bytes(out);tmp.replace(path)

if __name__=="__main__":
    import sys
    root=Path(sys.argv[1])
    pins={"AttentiveGlance":"3d3ea609a595498e8942039059fd1451b87e6a662094fa9c9db530bcb8cef1a2","QuietBreathing":"2ec79672f7ea538d05bddb0883a6292392cbbaf4b10d33b36fc00b5dbb59bae5","QuietListening":"d02eec902f32c37a257c8aeb553cc29a2af48d11bc28877fc2653119504c2d3e"}
    receipt=json.loads((root/"performance-review.json").read_text())
    rows={r["name"]:r for r in receipt["clips"]}
    if set(rows)!=set(pins):raise ValueError("Unexpected review inventory")
    for name,pin in pins.items():
        p=root/(name+".glb");r=rows[name]
        if hashlib.sha256(p.read_bytes()).hexdigest()!=pin or r["output_sha256"]!=pin or not r["technical_pass"]:raise ValueError("Unverified source clip")
        name_animation(p,name)
        r["pre_metadata_repair_sha256"]=pin;r["output_sha256"]=hashlib.sha256(p.read_bytes()).hexdigest()
    receipt["metadata_repair_only"]=True
    (root/"performance-review.json").write_text(json.dumps(receipt,indent=2)+"\n")
