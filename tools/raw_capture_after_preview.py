"""After-preview, isolated RTX capture experiment. Never promotes production capture."""
import argparse,os,shutil,json
from pathlib import Path
import studio,produce,film_pipeline as fp,narrated_preview as preview,raw_native_fixture as fixture
import supplemental_campaign as stages
def run(a):
    if not a.idle_confirmed:raise ValueError("Explicit GPU idle confirmation required")
    c=studio.read(a.config)
    receipt=a.campaign/"preview/complete.json"
    r=studio.read(receipt)
    if r["state"]!="complete-candidate":raise ValueError("Complete first narrated video")
    for name,h in r["files"].items():
        if studio.digest(receipt.parent/name)!=h:raise ValueError("Preview seal changed")
    root=a.out.resolve();scratch=a.scratch.resolve();dll=a.library.resolve();godot=Path(c["windows_godot"]).resolve()
    if dll.suffix.lower()!=".dll" or not dll.is_file() or studio.digest(dll)!=a.library_sha256:raise ValueError("Exact compiled Windows library required")
    if any(p==q or p in q.parents or q in p.parents for p,q in ((root,scratch),(root,a.campaign.resolve()),(scratch,a.campaign.resolve()),(root,dll),(scratch,dll))):raise ValueError("Separate scratch/archive/source")
    revision=fp.tracked_revision()
    lock=Path.home()/".historic-battles-anubis.lock"
    fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY);os.write(fd,str(os.getpid()).encode());os.close(fd)
    try:
        root.mkdir(exist_ok=True);scratch.mkdir(exist_ok=True)
        key=produce.fingerprint([revision,studio.digest(receipt),studio.digest(godot),a.library_sha256,3840,2160,12])
        def experiment(path):
            if shutil.disk_usage(scratch).free<4*1024**3 or shutil.disk_usage(root).free<8*1024**3:raise ValueError("Insufficient comparison storage")
            preview.gpu_gate(c)
            fixture.run(godot,path,"forward_plus",dll,3840,2160)
            for kind in ("png","raw"):
                log=(path/kind/"native-1.log").read_text(errors="replace")
                if "RTX 3060" not in log or "Forward+" not in log or "4.7.2" not in log:raise ValueError("Unexpected renderer, GPU or engine")
                # Keep captured media and logs; remove import caches before sealing.
                shutil.rmtree(path/kind/".godot",ignore_errors=True)
            if fp.tracked_revision()!=revision:raise ValueError("Checkout changed")
        stages.stage(root,scratch,"windows-rtx-4k-equivalence",key,experiment)
    finally:lock.unlink()
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","campaign","out","scratch","library"):p.add_argument("--"+name,type=Path,required=True)
    p.add_argument("--library-sha256",required=True);p.add_argument("--idle-confirmed",action="store_true");run(p.parse_args())
