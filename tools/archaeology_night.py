"""Evidence-driven art batch. Isolated candidates only, no model downloads or VAT work."""
import argparse,datetime,hashlib,json,os,shutil,subprocess,sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
RESEARCH=ROOT/"battles/rome/009-teutoburg-forest/research"
FROZEN="038e42bf15f10cf9f0514a168108fb8dbaff5a54"

def digest(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()
def stage_bytes(source,dest):
    """Stage bytes on DrvFS/SMB without chmod, utime, xattrs or copystat."""
    if source.is_symlink() or not source.is_dir():raise ValueError("Invalid staging source")
    dest.mkdir(parents=True,exist_ok=False)
    for item in sorted(source.iterdir()):
        if item.is_symlink():raise ValueError("Unexpected staging symlink: "+str(item))
        target=dest/item.name
        if item.is_dir():stage_bytes(item,target)
        elif item.is_file():
            shutil.copyfile(item,target)
            if digest(item)!=digest(target):raise ValueError("Staging checksum mismatch: "+str(item))
        else:raise ValueError("Unexpected staging entry: "+str(item))
def write(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(data,indent=2)+"\n",encoding="utf-8")
    tmp.replace(p)
def revision():
    return subprocess.check_output(["git","-C",str(ROOT),"rev-parse","HEAD"],text=True).strip()
def verify_checkout(expected):
    if revision()!=expected or expected==FROZEN:raise ValueError("Wrong candidate revision")
    if subprocess.check_output(["git","-C",str(ROOT),"status","--porcelain","--untracked-files=no"],text=True).strip():raise ValueError("Tracked checkout modified")
def generate_wool(out,record):
    import numpy as np
    from PIL import Image
    out.mkdir(parents=True,exist_ok=False)
    # 128 mm square swatches; choose integer yarn counts divisible by four
    # for a periodic 2/2 twill. Each selected pitch must fit the published range.
    size=2048;span=128.
    def choose(bounds):
        low,high=bounds
        candidates=[n for n in range(4,256,4) if low-1e-9<=span/n<=high+1e-9]
        if not candidates:
            # Exactly reported ordinary weft pitch may not tile at 128 mm.
            # Choose an integer multiple-of-four yarn count using a separate physical span.
            pitch=(low+high)/2
            n=round(span/pitch/4)*4
            return n,n*pitch
        n=min(candidates,key=lambda n:abs(span/n-(low+high)/2));return n,span
    nx,sx=choose(record["warp_pitch_mm"]);ny,sy=choose(record["weft_pitch_mm"])
    yy,xx=np.mgrid[0:size,0:size].astype(np.float32)
    x=(xx+.5)*nx/size;y=(yy+.5)*ny/size
    ix=np.floor(x);iy=np.floor(y)
    fx=x-ix-.5;fy=y-iy-.5
    warp=(np.mod(ix-iy,4)<2)
    diameter=record["yarn_diameter_mm"]
    def ridge(f,pitch):return np.sqrt(np.clip(1-(2*f*pitch/diameter)**2,0,1))
    w=ridge(fx,sx/nx);v=ridge(fy,sy/ny)
    height=(np.maximum(w*.65,v*.65)+np.where(warp,w,v)*.35)*diameter*.5
    twist=np.sin(2*np.pi*(x*3+y*5))*.012
    height+=twist*np.maximum(w,v)
    # Illustrative undyed-brown palette, not a recovered dye identification.
    base=np.array([127,101,79],dtype=np.float32)
    lum=np.clip(.68+.30*np.maximum(w,v)+.035*np.sin(x*2*np.pi)*np.sin(y*2*np.pi),0,1)
    color=np.clip(lum[...,None]*base,0,255).astype(np.uint8)
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))/(2*sx/size)
    dy=(np.roll(height,-1,0)-np.roll(height,1,0))/(2*sy/size)
    normals=np.stack([-dx,dy,np.ones_like(dx)],axis=-1)
    normals/=np.linalg.norm(normals,axis=-1,keepdims=True)
    Image.fromarray(color).save(out/"basecolor.png")
    Image.fromarray(np.uint8(np.clip((normals*.5+.5)*255,0,255))).save(out/"normal.png")
    Image.fromarray(np.uint8(np.clip(218+12*np.maximum(w,v),0,255))).save(out/"roughness.png")
    Image.fromarray(np.uint16(np.clip(height/diameter,0,1)*65535)).save(out/"height.png")
    receipt={"source":record,"size_px":size,"physical_span_mm":[sx,sy],"yarn_counts":[nx,ny],"pitch_mm":[sx/nx,sy/ny],"palette":"illustrative brown; no dye claim","files":{p.name:digest(p) for p in out.glob("*.png")},"visual_approved":False,"historical_approved":False}
    write(out/"material.json",receipt)
    return receipt
def run_cmd(cmd,log,timeout):
    with log.open("a",encoding="utf-8") as f:
        f.write("\nCOMMAND "+repr(list(map(str,cmd)))+"\n");f.flush()
        p=subprocess.run(list(map(str,cmd)),stdout=f,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,timeout=timeout)
    if p.returncode:raise RuntimeError("Native process failed: "+str(log))
    text=log.read_text(encoding="utf-8",errors="replace")
    if any(x in text for x in ("SCRIPT ERROR","Parse Error","ERROR:","ObjectDB instances leaked")):raise RuntimeError("Native errors: "+str(log))
def gpu_gate(config):
    rows=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.free","--format=csv,noheader,nounits"],text=True).strip().splitlines()
    if len(rows)!=1 or "RTX 3060" not in rows[0] or int(rows[0].rsplit(",",1)[1].strip())<config["min_vram"]:
        raise ValueError("Expected dedicated RTX 3060 with sufficient VRAM")
    active=subprocess.check_output(["nvidia-smi","--query-compute-apps=pid,process_name","--format=csv,noheader"],text=True).strip()
    if active and active.lower()!="no running processes found":raise ValueError("GPU compute processes active or query unavailable: "+active)
def inventory(root):
    return {p.relative_to(root).as_posix():digest(p) for p in sorted(root.rglob("*"))
            if p.is_file() and p!=root/"complete.json"}

def reusable_attempt(root,plan):
    try:
        receipt=json.loads((root/"complete.json").read_text(encoding="utf-8"))
        status=json.loads((root/"status.json").read_text(encoding="utf-8"))
        return (receipt["plan"]==plan and receipt["publication_approved"] is False
                and status["state"]=="complete-candidate" and status["native_reviews"]==4
                and receipt["files"]==inventory(root))
    except (OSError,ValueError,KeyError,TypeError):
        return False

def parse_args():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--revision",required=True);p.add_argument("--launch",action="store_true");p.add_argument("--idle-confirmed",action="store_true")
    return p.parse_args()

def main(a=None):
    a=a or parse_args();verify_checkout(a.revision)
    config=json.loads(a.config.read_text(encoding="utf-8"))
    if config.get("episode")!="009-teutoburg-forest" or config.get("min_vram",0)<6144:raise ValueError("Existing verified Teutoburg config required")
    data=json.loads((RESEARCH/"measured-art-inputs.json").read_text(encoding="utf-8"))
    inputs=[r for r in data["records"] if r["id"].startswith("textile-")]
    if len(inputs)!=2:raise ValueError("Expected two measured textiles")
    out=a.out.resolve()/("teutoburg-archaeology-"+a.revision[:12])
    plan={"revision":a.revision,"research_sha256":digest(RESEARCH/"measured-art-inputs.json"),"config_sha256":digest(a.config),"output":str(out),"stages":["measured-wool","domestic-native-review","native-wool-review"],"publication_approved":False}
    print(json.dumps(plan,indent=2),flush=True)
    if not a.launch:return
    if not a.idle_confirmed:raise ValueError("Confirm all other GPU jobs are idle")
    now=datetime.datetime.now(ZoneInfo("America/Denver"))
    if 7<=now.hour<19:raise ValueError("Launch only in the commissioned overnight window (7 PM to 7 AM Mountain)")
    if not a.out.is_dir() or not os.path.ismount("/mnt/z") or not a.out.resolve().is_relative_to(Path("/mnt/z")):raise ValueError("NAS /mnt/z must be mounted; do not write to local fallback")
    if shutil.disk_usage(a.out).free<15*1024**3:raise ValueError("At least 15 GiB free NAS space")
    if shutil.disk_usage(ROOT).free<3*1024**3:raise ValueError("At least 3 GiB free staging space")
    if not shutil.which("nvidia-smi"):raise ValueError("nvidia-smi not found")
    if not shutil.which(config["ffmpeg"]):raise ValueError("Configured FFmpeg missing")
    from render_finish import preflight
    preflight(config["ffmpeg"])
    import numpy,PIL
    if config.get("windows_godot"):
        exe=Path(config["windows_godot"])
        if not exe.is_file() or not shutil.which("wslpath"):raise ValueError("Configured Windows Godot or WSL interop unavailable")
        os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=str(exe)
        godot=[sys.executable,str(ROOT/"tools/godot_wsl_bridge.py")]
    else:
        if not shutil.which(config["godot"]):raise ValueError("Configured Godot missing")
        godot=[config["godot"]]
    ver=subprocess.check_output([*godot,"--version"],text=True).strip()
    if not ver.startswith("4.7.2.stable"):raise ValueError("Exact Godot 4.7.2 required: "+ver)
    import gpu_ownership
    token=gpu_ownership.acquire()
    try:
        # Reuse only an exact completed, byte-verified attempt. Retain failures.
        out.mkdir(exist_ok=True)
        for prior in sorted(out.glob("attempt-*")):
            if reusable_attempt(prior,plan):
                print("Reusing sealed archaeology attempt "+str(prior),flush=True)
                return prior
        i=1
        while (out/("attempt-%03d"%i)).exists():i+=1
        work=out/("attempt-%03d"%i);work.mkdir()
        write(work/"plan.json",plan)
        write(work/"status.json",{"state":"running","stage":"measured-wool"})
        try:
            maps=[generate_wool(work/"materials"/r["id"],r) for r in inputs]
            write(work/"status.json",{"state":"running","stage":"domestic-native-review"})
            gpu_gate(config)
            # Stage the minimal project on the existing Windows-backed checkout.
            # Native PNGs are written to NAS via WSL path translation.
            import tempfile
            with tempfile.TemporaryDirectory(prefix="archaeology-",dir=ROOT) as td:
                project=Path(td)/"project";project.mkdir()
                stage_bytes(ROOT/"engine/art/domestic",project/"art/domestic")
                shutil.copyfile(ROOT/"tools/archaeology_review.gd",project/"review.gd")
                stage_bytes(work/"materials",project/"materials")
                (project/"project.godot").write_text('[application]\nconfig/name="Teutoburg archaeology candidate"\n[display]\nwindow/size/viewport_width=1920\nwindow/size/viewport_height=1080\n[rendering]\nrenderer/rendering_method="forward_plus"\nanti_aliasing/quality/use_taa=true\nanti_aliasing/quality/use_debanding=true\n',encoding="utf-8")
                (project/"review.tscn").write_text('[gd_scene load_steps=2 format=3]\n[ext_resource type="Script" path="res://review.gd" id="1"]\n[node name="Review" type="Node3D"]\nscript = ExtResource("1")\n',encoding="utf-8")
                run_cmd([*godot,"--headless","--path",project,"--editor","--import","--audio-driver","Dummy"],work/"import.log",600)
                for view in ("exterior","interior","detail","wool"):
                    gpu_gate(config)
                    write(work/"status.json",{"state":"running","stage":view,"publication_approved":False})
                    frames=work/view;frames.mkdir()
                    local=Path(td)/("frames-"+view);local.mkdir()
                    # Native Windows PNG capture stays on local drive; archive
                    # exact bytes even on native failure before temp cleanup.
                    try:
                        run_cmd([*godot,"--path",project,"--rendering-method","forward_plus","--audio-driver","Dummy","--resolution","1920x1080","--write-movie",local/"frame.png","--fixed-fps","30","--quit-after","32","res://review.tscn","--",view],work/(view+".log"),900)
                    finally:
                        for image in sorted(local.glob("frame*.png")):
                            dest=frames/image.name
                            shutil.copyfile(image,dest)
                            if digest(dest)!=digest(image):raise ValueError("Native frame archive mismatch")
                    images=sorted(frames.glob("frame*.png"))
                    shutil.rmtree(local)
                    if len(images)!=32:raise ValueError("Incomplete native capture: "+view)
                    if view=="wool":
                        native=(work/(view+".log")).read_text(encoding="utf-8",errors="replace")
                        if any("NATIVE_WOOL_MAPS "+r["id"] not in native for r in inputs):raise ValueError("Missing native measured wool bindings")
                    from PIL import Image
                    import frame_audit,render_finish
                    for image in images:
                        with Image.open(image) as im:
                            if im.size!=(1920,1080):raise ValueError("Wrong native resolution")
                    # Static review shots deliberately retain the 16-frame warmup
                    # and one settled still; do not apply moving-film freeze test.
                    settled=images[16:]
                    for image in settled:
                        raw=subprocess.check_output([config["ffmpeg"],"-nostdin","-v","error","-i",str(image),"-vf","scale=160:90:flags=area","-pix_fmt","gray","-f","rawvideo","-"])
                        frame_audit.inspect(__import__("io").BytesIO(raw),1)
                    sheet=frame_audit.contact_sheet(settled,frames/"review-sheet.png")
                    write(frames/"review.json",{"last_frame":images[-1].name,"sha256":digest(images[-1]),"review_sheet":sheet,"settled_frames":len(settled),"contrast_gate":9,"static_review":True,"visual_approved":False,"production_approved":False})
            verify_checkout(a.revision)
            write(work/"status.json",{"state":"complete-candidate","publication_approved":False,"native_reviews":4,"materials":maps})
            write(work/"complete.json",{"plan":plan,"files":inventory(work),"publication_approved":False})
            print("Candidate batch complete: "+str(work),flush=True)
            return work
        except BaseException as exc:
            write(work/"status.json",{"state":"failed","error":str(exc),"publication_approved":False});raise
    finally:gpu_ownership.release(token)

if __name__=="__main__":main()
