"""Acquire one official modern DGM1 tile and create an auditable survey preview.
Runs explicitly in CI or locally, never starts Anubis."""
import argparse,datetime,json
from pathlib import Path
import numpy as np
import rasterio
from PIL import Image
import acquire_terrain,terrain,studio

def main(out):
    rows=acquire_terrain.discover((8.10,52.39,8.15,52.43))
    out.mkdir(parents=True,exist_ok=True)
    (out/"discovery.json").write_text(json.dumps(rows,indent=2),encoding="utf-8")
    # Deterministically select one returned tile, not a claimed battlefield center.
    selected=[row for row in rows if row["id"]=="dgm1_32_438_5804_1_ni_2017"]
    if len(selected)!=1:raise ValueError("Previously accepted regional survey tile missing from catalog")
    source=out/"raw"
    records=acquire_terrain.download(selected,source)
    path=source/records[0]["filename"]
    if studio.digest(path)!="e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe":raise ValueError("Pinned official survey bytes changed")
    with rasterio.open(path) as ds:
        data=ds.read(1,masked=True)
        if np.any(np.ma.getmaskarray(data)):raise ValueError("Selected tile has missing cells")
        z=data.data.astype(np.float64)
        dy,dx=np.gradient(z)
        slope=np.sqrt(dx*dx+dy*dy)
        # Hillshade with an explicitly illustrative northwest light source.
        shade=(1+0.65*dx+0.65*dy)/np.sqrt(1+dx*dx+dy*dy)/np.sqrt(1+2*0.65**2)
        gray=np.uint8(np.clip(shade,0,1)*255)
        Image.fromarray(gray).save(out/"modern-hillshade.png")
        stats={"source":records[0],"shape":list(z.shape),"bounds":list(ds.bounds),"crs":str(ds.crs),"resolution":list(ds.res),
               "elevation_min_m":float(z.min()),"elevation_max_m":float(z.max()),"mean_slope_degrees":float(np.degrees(np.arctan(slope)).mean()),"surface":"modern bare earth, not 9 CE"}
        (out/"survey-stats.json").write_text(json.dumps(stats,indent=2),encoding="utf-8")
    terrain.build([path],out/"overview",datetime.date.today().year,stride=8,tile_cells=128,acquisition=source/"acquisition.json")
    print(json.dumps(stats))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.out.resolve())
