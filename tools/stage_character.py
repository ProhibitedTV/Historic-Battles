"""Derive a texture-free character GLB and explicit cloth map from verified source.
Preserve binary geometry, animation accessors, skins, and every node transform."""
import argparse,struct,json,copy
from pathlib import Path
import studio,produce,art,skin_microdetail

def weave_normal(size=256):
    """Original periodic tangent-space normal map, matched to eight-texel weave."""
    import math,zlib
    def chunk(kind,data):
        return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    rows=bytearray()
    for y in range(size):
        rows.append(0)
        for x in range(size):
            nx=.16*math.sin(x*math.tau/8);ny=.16*math.sin(y*math.tau/8)
            nz=math.sqrt(1-nx*nx-ny*ny)
            rows.extend(round((v*.5+.5)*255) for v in (nx,ny,nz))
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(rows,9))+chunk(b"IEND",b"")

def split(source,out,*,fine_textile=False):
    report=studio.read(source.with_suffix(".json"))
    if report["output_sha256"]!=studio.digest(source) or not report["cloth_witness"]:raise ValueError("Expected verified clothed candidate")
    raw=source.read_bytes();magic,version,total=struct.unpack_from("<4sII",raw)
    if (magic,version,total)!=(b"glTF",2,len(raw)):raise ValueError("Invalid GLB")
    n,kind=struct.unpack_from("<I4s",raw,12)
    if kind!=b"JSON":raise ValueError("Missing GLB JSON")
    doc=json.loads(raw[20:20+n]);binary=raw[20+n:]
    length,kind=struct.unpack_from("<I4s",binary)
    if kind!=b"BIN\x00" or length!=len(binary)-8:raise ValueError("Invalid GLB binary")
    original=copy.deepcopy(doc)
    materials=[m for m in doc["materials"] if "Woven cloth engineering study" in m.get("name","")]
    if len(materials)!=1:raise ValueError("Expected single cloth material")
    material=materials[0];pbr=material["pbrMetallicRoughness"]
    idx=pbr.pop("baseColorTexture")["index"];image=doc["images"][doc["textures"][idx]["source"]]
    view=doc["bufferViews"][image["bufferView"]]
    if image["mimeType"]!="image/png" or view["buffer"]!=0:raise ValueError("Expected embedded PNG")
    start=8+view.get("byteOffset",0);png=binary[start:start+view["byteLength"]]
    if not png.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("Invalid PNG signature")
    eye_png=None;eye_material=None
    if report.get("eye_witness"):
        matches=[m for m in doc["materials"] if "Sourced brown eye candidate" in m.get("name","")]
        if len(matches)!=1:raise ValueError("Missing sourced eye material")
        eye_material=matches[0]["name"]
        eye_pbr=matches[0]["pbrMetallicRoughness"]
        eye_index=eye_pbr.pop("baseColorTexture")["index"]
        eye_image=doc["images"][doc["textures"][eye_index]["source"]]
        eye_view=doc["bufferViews"][eye_image["bufferView"]]
        if eye_index==idx or eye_image["mimeType"]!="image/png" or eye_view["buffer"]!=0:raise ValueError("Invalid embedded eye texture")
        start=8+eye_view.get("byteOffset",0)
        eye_png=binary[start:start+eye_view["byteLength"]]
        if not eye_png.startswith(b"\x89PNG\r\n\x1a\n"):raise ValueError("Invalid eye PNG")
        if len(doc["images"])!=2 or len(doc["textures"])!=2:raise ValueError("Unexpected eye texture inventory")
    elif len(doc["images"])!=1 or len(doc["textures"])!=1:raise ValueError("Unexpected additional texture maps")
    for k in ("images","textures","samplers"):doc.pop(k,None)
    pbr["baseColorFactor"]=[.55,.46,.33,1]
    # Keep all buffer views and bytes, even unreferenced image bytes, to guarantee
    # that every animation and skin accessor offset remains identical.
    for k in ("nodes","skins","animations","accessors","bufferViews","meshes"):
        if doc[k]!=original[k]:raise ValueError("Changed rig or geometry metadata")
    out.mkdir(parents=True,exist_ok=True)
    path=out/"candidate.glb";texture=out/"cloth.png"
    if path.exists() or texture.exists():raise ValueError("Preserve existing staged character")
    blob=json.dumps(doc,separators=(",",":")).encode();blob+=b" "*(-len(blob)%4)
    path.write_bytes(struct.pack("<4sII",b"glTF",2,20+len(blob)+len(binary))+struct.pack("<I4s",len(blob),b"JSON")+blob+binary)
    normal=out/"cloth-normal.png"
    if fine_textile:
        import textile_microdetail
        if report["cloth_witness"].get("pattern",{}).get("drape_policy")!="authored-gravity-inspired-v1":raise ValueError("Fine textile is commissioned only for the independent draped candidate")
        albedo,normal_map=textile_microdetail.maps()
        texture.write_bytes(albedo);normal.write_bytes(normal_map)
    else:
        texture.write_bytes(png);normal.write_bytes(weave_normal())
    native=art.glb(path)
    if native["skins"]<1 or native["animations"]<1:raise ValueError("Staged rig incomplete")
    result={"status":"technical-character-stage","original_sha256":studio.digest(source),"geometry_sha256":studio.digest(path),"cloth_sha256":studio.digest(texture),"cloth_normal_sha256":studio.digest(normal),"cloth_material":material["name"],"original_binary_sha256":__import__("hashlib").sha256(binary).hexdigest(),"publication_approved":False}
    if fine_textile:result["textile_candidate"]={"policy":"irregular-low-contrast-weave-v1","source_glb_sha256":report["output_sha256"],"visual_approved":False,"production_approved":False}
    if eye_png is not None:
        (out/"eyes.png").write_bytes(eye_png)
        result["eyes"]={"sha256":studio.digest(out/"eyes.png"),"material":eye_material,"source_witness":report["eye_witness"]}
    if report.get("hair_witness"):result["hair_witness"]=report["hair_witness"]
    if report.get("facial_pigmentation"):
        colored=[p for m in doc["meshes"] for p in m["primitives"] if "Neutral anatomical" in doc["materials"][p["material"]]["name"] and "COLOR_0" in p["attributes"]]
        if len(colored)!=1:raise ValueError("Missing exported facial vertex pigmentation")
        result["facial_pigmentation"]=report["facial_pigmentation"]
    if report.get("brow_witness"):result["brow_witness"]=report["brow_witness"]
    result["skin_microdetail"]=skin_microdetail.write(out)
    produce.write_json(out/"stage.json",result);return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);p.add_argument("--fine-textile",action="store_true");a=p.parse_args();print(json.dumps(split(a.source,a.out,fine_textile=a.fine_textile)))
