"""Benchmark Godot PNG vs uncompressed RGBA writes on a representative existing frame."""
import argparse,json,os,re,shutil,statistics,tempfile
from pathlib import Path
import studio,survey_cinematic,produce

def run(config,frame,scratch,out):
    if out.exists():raise ValueError("Preserve earlier benchmark")
    c=studio.read(config)
    if c.get("windows_godot"):os.environ["HISTORIC_BATTLES_WINDOWS_GODOT"]=c["windows_godot"]
    if not scratch.is_dir():raise ValueError("Existing local scratch directory required")
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory(dir=scratch) as d:
        project=Path(d)/"project";project.mkdir()
        shutil.copyfile(studio.ROOT/"engine/project.godot",project/"project.godot")
        shutil.copyfile(studio.ROOT/"engine/capture_io_benchmark.gd",project/"capture_io_benchmark.gd")
        shutil.copyfile(frame,project/"capture-source.png")
        stdout=survey_cinematic.run([c["godot"],"--headless","--path",project,"--script","res://capture_io_benchmark.gd"],out/"native.log")
        m=re.search(r"NATIVE_CAPTURE_IO (\{[^\n]+\})",stdout)
        if not m:raise ValueError("Missing native benchmark receipt")
        report=json.loads(m[1])
        if report["pixel_exact"] is not True or any(len(report[k])!=3 or min(report[k])<=0 for k in ("png_ms","raw_ms")):raise ValueError("Invalid benchmark")
        report["median_png_ms"]=statistics.median(report["png_ms"])
        report["median_raw_ms"]=statistics.median(report["raw_ms"])
        report["source_sha256"]=studio.digest(frame)
        produce.write_json(out/"benchmark.json",report)
        print(json.dumps(report))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("config","frame","scratch","out"):p.add_argument("--"+name,type=Path,required=True)
    a=p.parse_args();run(a.config,a.frame,a.scratch,a.out)
