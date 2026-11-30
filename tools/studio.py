"""Episode-owned asset catalogs and isolated Godot build projects."""
import hashlib, json, re, shutil
from pathlib import Path, PurePosixPath

ROOT=Path(__file__).resolve().parents[1]
SLUG=re.compile(r"[a-z0-9][a-z0-9-]{0,70}\Z")
HASH=re.compile(r"[a-f0-9]{64}\Z")

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def slug(s):
    if not isinstance(s,str) or not SLUG.fullmatch(s):
        raise ValueError(f"Invalid identifier {s!r}")
    return s

def relative(s):
    if not isinstance(s,str) or "\\" in s or ":" in s or any(p in ("",".","..") for p in s.split("/")):
        raise ValueError(f"Invalid relative path: {s!r}")
    return PurePosixPath(s)

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def inventory(root, manifest, prefix=""):
    if manifest["schema"]!=1: raise ValueError("Unknown catalog schema")
    entries={}
    for row in manifest["files"]:
        path=relative(row["path"])
        if path.parts[0] not in ("assets","scenes"):
            raise ValueError("Catalog paths must be under assets/ or scenes/")
        key=prefix+path.as_posix()
        if key.casefold() in {x.casefold() for x in entries}:
            raise ValueError("Duplicate or case-conflicting asset: "+key)
        if not HASH.fullmatch(row["sha256"]) or any(not row[k].strip() for k in ("source","license","role","reviewer")) or row["status"]!="approved":
            raise ValueError("Incomplete asset review: "+key)
        src=root.joinpath(*path.parts)
        if not src.is_file() or not src.resolve().is_relative_to(root.resolve()) or any(p.is_symlink() for p in [src,*src.parents] if p!=root.parent):
            raise ValueError("Missing or unsafe asset: "+str(src))
        if digest(src)!=row["sha256"]: raise ValueError("Asset hash mismatch: "+key)
        entries[key]=(src,row)
    return entries

def episode_folder(ident, root=ROOT):
    slug(ident)
    paths=[p for p in (root/"battles").glob("*/*") if p.is_dir() and p.name==ident]
    if len(paths)!=1: raise ValueError("Episode ID missing or ambiguous: "+ident)
    return paths[0]

def catalog(folder,root=ROOT):
    manifest=read(folder/"asset_manifest.json")
    entries=inventory(folder,manifest)
    packs=manifest.get("shared_packs",[])
    seen=set()
    for selection in packs:
        pack=slug(selection["id"])
        if pack in seen: raise ValueError("Duplicate shared pack")
        seen.add(pack)
        directory=root/"library"/pack
        manifest_path=directory/"asset_manifest.json"
        if not HASH.fullmatch(selection["manifest_sha256"]) or digest(manifest_path)!=selection["manifest_sha256"]:
            raise ValueError("Shared pack revision mismatch: "+pack)
        entries.update(inventory(directory,read(manifest_path),"shared/"+pack+"/"))
    return entries

def cinematic_assets(folder, data, root=ROOT):
    entries=catalog(folder,root)
    for shot in data["shots"]:
        scene=relative(shot.get("scene","")).as_posix()
        if not scene.startswith("scenes/") or not scene.endswith(".tscn") or scene not in entries or entries[scene][1]["role"]!="scene":
            raise ValueError("Cinematic shot requires approved episode-owned scene: "+shot["id"])
    if not any(row["role"] in {"character","prop","vegetation","terrain","material","visual"} for _,row in entries.values()):
        raise ValueError("Cinematic profile requires reviewed visual assets")
    return entries

def stage_project(folder,data,work,root=ROOT):
    entries=cinematic_assets(folder,data,root)
    stage=work/"godot-project"
    # Rebuild disposable isolated staging; never modify the authored source project.
    if stage.exists(): shutil.rmtree(stage)
    stage.mkdir()
    for name in ("project.godot","stage.gd","stage.tscn","cinematic.gd","cinematic.tscn","camera_track.gd","crowd.gd","atmosphere.gd","geo_context.gd","actor_track.gd","woodland.gd","soil.gdshader","survey_terrain.gd","survey_surface.gd","survey_study.gd","editorial_light.gd"):
        shutil.copy2(root/"engine"/name,stage/name)
    for key,(src,row) in entries.items():
        dest=stage.joinpath(*PurePosixPath(key).parts)
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(src,dest)
        if digest(dest)!=row["sha256"]: raise ValueError("Copied asset mismatch")
    p=stage/"project.godot"
    text=p.read_text(encoding="utf-8").replace('run/main_scene="res://stage.tscn"','run/main_scene="res://cinematic.tscn"').replace('renderer/rendering_method="gl_compatibility"','renderer/rendering_method="forward_plus"')
    text+="\nanti_aliasing/quality/use_taa=true\nscaling_3d/scale=1.0\n"
    p.write_text(text,encoding="utf-8")
    return stage,{key:row for key,(_,row) in entries.items()}

def scaffold(era,ident,title,root=ROOT):
    slug(era);slug(ident)
    if any(p.name==ident for p in (root/"battles").glob("*/*")):
        raise ValueError("Episode ID already exists")
    folder=root/"battles"/era/ident
    folder.mkdir(parents=True)
    for name in ("assets","scenes","research","audio","art"):
        sub=folder/name
        sub.mkdir()
        (sub/"README.md").write_text("# "+name.title()+"\n\nEpisode-owned "+name+".\n",encoding="utf-8")
    (folder/"README.md").write_text("# "+title+"\n\nDraft; create episode.json after source and storyboard review.\n",encoding="utf-8")
    (folder/"asset_manifest.json").write_text(json.dumps({"schema":1,"shared_packs":[],"files":[]},indent=2)+"\n",encoding="utf-8")
    (folder/"episode.template.json").write_text(json.dumps({"schema":1,"id":ident,"title":title,"date":"","status":"draft","seed":308,"voice":{"speaker":"Ryan","language":"English","direction":"Measured documentary narration."},"sources":[],"shots":[]},indent=2)+"\n",encoding="utf-8")
    return folder
