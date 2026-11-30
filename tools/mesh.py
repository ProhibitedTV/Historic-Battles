"""Pinned TripoSR static candidate generation, adapted from the Afterhours worker."""
import argparse, hashlib, json, os, re, subprocess, sys, types
from pathlib import Path
import studio, art
MODEL="stabilityai/TripoSR"
SOURCE="107cefdc244c39106fa830359024f6a2f1c78871"
DINO="facebook/dino-vitb16"

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode");p.add_argument("id");p.add_argument("--out",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True,help="Existing pinned TripoSR checkout, no new clone")
    p.add_argument("--revision",required=True);p.add_argument("--dino-revision",required=True)
    p.add_argument("--mask-sha256",required=True);p.add_argument("--reviewer",required=True)
    p.add_argument("--concept-sha256",required=True)
    a=p.parse_args()
    for value in (a.revision,a.dino_revision):
        if not re.fullmatch("[a-f0-9]{40}",value):p.error("Require exact model revisions")
    folder=studio.episode_folder(a.episode)
    jobs={j["id"]:j for j in art.work_orders(folder)}
    job=jobs[studio.slug(a.id)]
    # Deliberately exclude characters/material references and landscapes from single-image static reconstruction.
    if job.get("mesh_candidate") is not True:raise ValueError("Work order is not approved for static mesh reconstruction")
    target=a.out.resolve()/a.episode/a.id
    concept=target/"concept.png";meta=studio.read(target/"concept.json")
    if studio.digest(concept)!=a.concept_sha256 or meta["sha256"]!=a.concept_sha256 or meta["spec"]["job"]!=job or not a.reviewer.strip():
        raise ValueError("Concept review or hash mismatch")
    if subprocess.check_output(["git","-C",str(a.source),"rev-parse","HEAD"],text=True).strip()!=SOURCE:
        raise ValueError("TripoSR source revision mismatch")
    if subprocess.check_output(["git","-C",str(a.source),"status","--porcelain"],text=True).strip():
        raise ValueError("TripoSR source checkout must be clean")
    os.environ["HF_HUB_OFFLINE"]="1";os.environ["TRANSFORMERS_OFFLINE"]="1"
    mask=Path(os.environ["U2NET_HOME"])/"u2net.onnx"
    if studio.digest(mask)!=a.mask_sha256:raise ValueError("Segmentation checkpoint mismatch")
    import importlib.metadata as md
    settings={"model":MODEL,"revision":a.revision,"source":SOURCE,"dino_revision":a.dino_revision,
              "mask_sha256":a.mask_sha256,"concept_sha256":a.concept_sha256,"reviewer":a.reviewer,"resolution":192,
              "code":studio.digest(Path(__file__)),"packages":{n:md.version(n) for n in ("torch","scikit-image","rembg","trimesh","transformers")}}
    dest=target/"mesh.glb";record=target/"mesh.json"
    if dest.exists() and record.exists():
        old=studio.read(record)
        if old["settings"]==settings and old["sha256"]==studio.digest(dest):
            art.glb(dest);print("Cached",dest);return
    import torch, numpy as np
    from skimage.measure import marching_cubes
    from huggingface_hub import snapshot_download,hf_hub_download
    from PIL import Image
    import rembg
    if not torch.cuda.is_available():raise RuntimeError("CUDA required")
    # Upstream requests DINO config on default ref; insist that ref resolves to the supplied pin.
    pinned=Path(hf_hub_download(DINO,"config.json",revision=a.dino_revision,local_files_only=True))
    default=Path(hf_hub_download(DINO,"config.json",local_files_only=True))
    if pinned!=default:raise RuntimeError("Cached DINO default ref does not match explicit pin")
    snapshot=snapshot_download(MODEL,revision=a.revision,allow_patterns=["config.yaml","model.ckpt"],local_files_only=True)
    adapter=types.ModuleType("torchmcubes")
    def mc(volume,level):
        vertices,faces,_,_=marching_cubes(volume.detach().cpu().numpy(),level=level)
        return torch.from_numpy(vertices[:,::-1].copy()),torch.from_numpy(faces.copy()).long()
    adapter.marching_cubes=mc;sys.modules["torchmcubes"]=adapter
    sys.path.insert(0,str(a.source.resolve()))
    from tsr.system import TSR
    from tsr.utils import remove_background,resize_foreground
    session=rembg.new_session("u2net",providers=["CPUExecutionProvider"])
    model=TSR.from_pretrained(snapshot,config_name="config.yaml",weight_name="model.ckpt")
    model.renderer.set_chunk_size(8192);model.to("cuda:0").eval()
    image=resize_foreground(remove_background(Image.open(concept).convert("RGB"),session),0.85)
    pixels=np.array(image).astype(np.float32)/255
    rgb=Image.fromarray(((pixels[:,:,:3]*pixels[:,:,3:4]+0.5*(1-pixels[:,:,3:4]))*255).astype(np.uint8))
    with torch.no_grad():
        mesh=model.extract_mesh(model([rgb],device="cuda:0"),True,resolution=192)[0]
    if len(mesh.faces)==0 or not np.isfinite(mesh.vertices).all():raise RuntimeError("Invalid geometry")
    mesh.fix_normals()
    tmp=target/"mesh.tmp.glb";mesh.export(tmp,file_type="glb");info=art.glb(tmp);tmp.replace(dest)
    art.record(record,{"settings":settings,"sha256":studio.digest(dest),"status":"candidate","structural":info,
                       "triangles":len(mesh.faces),"scale":"unresolved","pbr":"unresolved","rig":"none"})
    print("Unapproved candidate:",dest)
if __name__=="__main__":main()
