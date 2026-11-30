"""Native survey-grid import fixture using synthetic data, not a historical location."""
import argparse,shutil,subprocess,tempfile
from pathlib import Path
import numpy as np
import rasterio
from rasterio.transform import from_origin
import studio,terrain

def execute(godot,out):
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as temp:
        root=Path(temp);src=root/"test.tif"
        y,x=np.indices((65,65))
        with rasterio.open(src,"w",driver="GTiff",width=65,height=65,count=1,dtype="float32",crs="EPSG:25832",transform=from_origin(400000,5800000,1,1),nodata=-9999) as ds:
            ds.write((80+x*0.1-y*0.2).astype("float32"),1)
        project=root/"project";shutil.copytree(studio.ROOT/"engine",project,ignore=shutil.ignore_patterns(".godot"))
        terrain.build([src],project/"survey",2026,1,32)
        shutil.copy2(studio.ROOT/"tests"/"survey_import.gd",project/"survey_import.gd")
        commands=[[godot,"--headless","--path",project,"--editor","--import"],[godot,"--headless","--path",project,"--script","res://survey_import.gd","--","res://survey/tile-00000-00000.obj","res://survey/tile-00000-00032.obj"]]
        logs=[]
        for cmd in commands:
            run=subprocess.run(list(map(str,cmd)),capture_output=True,text=True,timeout=120)
            logs.append(run.stdout+run.stderr)
            (out/"survey-import.log").write_text("\n".join(logs),encoding="utf-8")
            if run.returncode or any(x in logs[-1] for x in ("SCRIPT ERROR","ERROR:","Parse Error")):raise RuntimeError("Native terrain import failed; inspect survey-import.log")
        if "SURVEY_IMPORT_PASS" not in logs[-1]:raise ValueError("Missing native acceptance")
        shutil.copy2(project/"survey"/"terrain.json",out/"terrain.json")
    print("Native synthetic survey import passed: scale, elevation range, seam, normals")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--godot",required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();execute(a.godot,a.out)
