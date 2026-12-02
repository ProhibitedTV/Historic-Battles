"""Inventory the exact official authored library without opening its scene or running scripts."""
import bpy,sys,json,hashlib
from pathlib import Path
source,out=map(Path,sys.argv[sys.argv.index("--")+1:])
with bpy.data.libraries.load(str(source),link=False) as (data_from,data_to):
    inventory={k:sorted(getattr(data_from,k)) for k in ("objects","meshes","armatures","materials","images","actions","collections")}
    # Do not append until a specific reviewed object has been selected.
if not inventory["meshes"] or not inventory["objects"]:raise ValueError("Empty authored anatomy library")
out.write_text(json.dumps({"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"blender":bpy.app.version_string,"inventory":inventory,"publication_approved":False},indent=2)+"\n")
