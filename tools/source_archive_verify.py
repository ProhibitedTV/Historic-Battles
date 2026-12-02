"""Verify previously acquired artifacts against committed original source pins."""
import argparse,shutil,zipfile
from pathlib import Path
import studio
import external_source_acquisition as ext

def cast(root,extract=None):
    ledger=studio.read(ext.CAT.with_name("cast-source-orders.json"))
    for row in ledger["orders"]:
        path=root/row["id"]/row["file"]
        if path.is_symlink() or studio.digest(path)!=row["sha256"]:raise ValueError("Changed source: "+row["id"])
        receipt=studio.read(path.parent/"receipt.json")
        if receipt.get("sha256")!=row["sha256"]:raise ValueError("Changed source receipt")
        if extract and row["id"]=="blender-human-bases":
            with zipfile.ZipFile(path) as z:
                names=[i for i in z.infolist() if i.filename.endswith("/human_base_meshes_bundle.blend")]
                if len(names)!=1 or not 0<names[0].file_size<96*1024**2:raise ValueError("Unexpected library inventory")
                with z.open(names[0]) as src,extract.open("xb") as dst:shutil.copyfileobj(src,dst)
def woodland(root):
    pins=studio.read(ext.PINS)["assets"]
    for row in studio.read(ext.CAT)["environment"]:
        ident=row["id"];directory=root/ident
        if ext.inventory(directory)!=pins[ident]:raise ValueError("Changed pinned woodland archive: "+ident)
        receipt=studio.read(directory/"receipt.json")
        if receipt["files"]!=pins[ident]:raise ValueError("Changed woodland receipt")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--cast",type=Path);p.add_argument("--woodland",type=Path);p.add_argument("--extract-blend",type=Path);a=p.parse_args()
    if bool(a.cast)==bool(a.woodland):raise ValueError("Choose one source family")
    if a.cast:cast(a.cast,a.extract_blend)
    else:woodland(a.woodland)
