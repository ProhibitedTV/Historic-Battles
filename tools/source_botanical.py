"""Acquire explicit CC0 botanical candidates via Poly Haven metadata.
Powered by Poly Haven (https://polyhaven.com/). No historical ecology claim.
First intake records provider MD5 and local SHA-256; reuse requires exact recorded bytes.
"""
import argparse,hashlib,json,re,urllib.request,urllib.parse,tempfile
from pathlib import Path,PurePosixPath
import studio,produce
ASSETS={"fern_02","shrub_04","shrub_03","grass_medium_02"}
MAX_TOTAL=64*1024**2
def relative(name):
    p=PurePosixPath(name)
    if p.is_absolute() or not p.parts or any(x in ("..",".") for x in p.parts) or "\\" in name or ":" in name:raise ValueError("Unsafe botanical file name")
    return p.as_posix()
def trusted(url):
    p=urllib.parse.urlparse(url)
    if p.scheme!="https" or p.hostname!="dl.polyhaven.org" or p.username or p.password:raise ValueError("Unexpected botanical download origin")
    return url
def request(url,limit):
    req=urllib.request.Request(url,headers={"User-Agent":"HistoricBattles/1.0 (CC0 art intake; powered by Poly Haven)"})
    with urllib.request.urlopen(req,timeout=120) as response:
        data=response.read(limit+1)
    if len(data)>limit:raise ValueError("Botanical download exceeds budget")
    return data
def model_files(metadata):
    main=metadata["gltf"]["2k"]["gltf"]
    # Poly Haven includes external buffer and maps in the glTF entry's include dictionary.
    url=trusted(main["url"])
    name=relative(urllib.parse.unquote(urllib.parse.urlparse(url).path.rsplit("/",1)[-1]))
    files={name:main}
    for path,row in main.get("include",{}).items():
        path=relative(path)
        if path in files:raise ValueError("Duplicate botanical dependency")
        files[path]=row
    for path,row in files.items():
        trusted(row["url"])
        if not re.fullmatch("[0-9a-fA-F]{32}",row.get("md5","")) or type(row.get("size")) is not int or row["size"]<=0:raise ValueError("Provider file lacks integrity fields: "+path)
    if sum(row["size"] for row in files.values())>MAX_TOTAL:raise ValueError("Botanical asset too large")
    return name,files
def validate_gltf(path,files):
    doc=studio.read(path)
    if doc["asset"]["version"]!="2.0" or not doc.get("meshes") or not doc.get("materials"):raise ValueError("Missing glTF botanical meshes/materials")
    for row in doc.get("buffers",[])+doc.get("images",[]):
        uri=row.get("uri")
        if uri is not None and relative(urllib.parse.unquote(uri)) not in files:raise ValueError("Unsealed external glTF dependency")
    triangles=0
    for mesh in doc["meshes"]:
        for primitive in mesh["primitives"]:
            if primitive.get("mode",4)!=4 or "TEXCOORD_0" not in primitive["attributes"]:raise ValueError("Expected textured triangle geometry")
            count=doc["accessors"][primitive.get("indices",primitive["attributes"]["POSITION"])]["count"]
            if count%3:raise ValueError("Invalid triangle count")
            triangles+=count//3
    if not 100<=triangles<=100000 or not doc.get("images"):raise ValueError("Botanical geometry or textures outside budget")
    return {"triangles":triangles,"meshes":len(doc["meshes"]),"materials":len(doc["materials"]),"images":len(doc["images"])}
def verify(out):
    r=studio.read(out/"source.json")
    if r["asset"] not in ASSETS or r["license"]!="CC0-1.0" or r["publication_approved"] is not False:raise ValueError("Unexpected botanical source")
    if studio.digest(out/"provider.json")!=r["metadata_sha256"]:raise ValueError("Provider metadata changed")
    entry,expected=model_files(studio.read(out/"provider.json"))
    if entry!=r["entry"] or set(expected)!=set(r["files"]):raise ValueError("Botanical inventory differs from provider")
    for name,row in r["files"].items():
        path=out/relative(name)
        pin=expected[name]
        if path.is_symlink() or any(p.is_symlink() for p in path.parents if p!=out and out in p.parents):raise ValueError("Symlink in botanical source")
        if row["md5"]!=pin["md5"].lower() or row["size"]!=pin["size"] or row["url"]!=pin["url"] or hashlib.md5(path.read_bytes()).hexdigest()!=row["md5"]:raise ValueError("Provider pin mismatch")
        if studio.digest(path)!=row["sha256"] or path.stat().st_size!=row["size"]:raise ValueError("Changed botanical file: "+name)
    if studio.digest(out/"provider.json")!=r["metadata_sha256"]:raise ValueError("Provider metadata changed")
    if validate_gltf(out/relative(r["entry"]),r["files"])!=r["geometry"]:raise ValueError("Changed botanical geometry")
    return r
def acquire(out,asset):
    if asset not in ASSETS:raise ValueError("Unreviewed botanical source ID")
    if out.exists():
        r=verify(out)
        if r["asset"]!=asset:raise ValueError("Existing source is a different botanical asset")
        return r
    out.parent.mkdir(parents=True,exist_ok=True)
    metadata=json.loads(request("https://api.polyhaven.com/files/"+asset,2*1024**2))
    name,files=model_files(metadata)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage=Path(temp)/"asset";stage.mkdir();records={}
        for path,row in files.items():
            raw=request(row["url"],row["size"])
            if len(raw)!=row["size"] or hashlib.md5(raw).hexdigest()!=row["md5"].lower():raise ValueError("Provider checksum mismatch: "+path)
            dest=stage/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
            records[path]={"url":row["url"],"md5":row["md5"].lower(),"size":len(raw),"sha256":studio.digest(dest)}
        produce.write_json(stage/"provider.json",metadata)
        info={"asset":asset,"entry":name,"license":"CC0-1.0","source":"https://polyhaven.com/a/"+asset,"credit":"Powered by Poly Haven","files":records,"metadata_sha256":studio.digest(stage/"provider.json"),"geometry":validate_gltf(stage/name,records),"publication_approved":False}
        produce.write_json(stage/"source.json",info)
        verify(stage);stage.rename(out)
    return verify(out)
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--asset",choices=sorted(ASSETS),default="fern_02");p.add_argument("--out",type=Path,required=True);p.add_argument("--download",action="store_true");a=p.parse_args()
    print(json.dumps(acquire(a.out,a.asset) if a.download else verify(a.out),indent=2))
