"""Survey terrain importer: native metre raster samples, tiled OBJ, explicit palaeosurface corrections.
No synthetic fill, vertical exaggeration, or implied ancient accuracy."""
import argparse, json, math, shutil, tempfile
from pathlib import Path
import studio

def mesh_tile(path, grid, r0,c0,r1,c1, transform, origin, stride):
    """Export shared edge samples and global-grid normals; coordinates x=east,y=up,z=south."""
    rows=list(range(r0,r1,stride))+[r1]
    cols=list(range(c0,c1,stride))+[c1]
    # Adjacent tiles use identical sampled positions and normals.
    ox,oy,oz=origin
    a,b,c,d,e,f=transform
    h,w=grid.shape
    with path.open("w",encoding="ascii",newline="\n") as out:
        out.write("# Modern survey or explicitly corrected reconstruction; metres, x east, z south\n")
        for r in rows:
            for k in cols:
                east=c+a*(k+0.5);north=f+e*(r+0.5)
                out.write(f"v {east-ox:.6f} {float(grid[r,k])-oz:.6f} {oy-north:.6f}\n")
        for r in rows:
            for k in cols:
                out.write(f"vt {(c+a*(k+0.5)-ox)/2:.6f} {(oy-f-e*(r+0.5))/2:.6f}\n")
        for r in rows:
            for k in cols:
                l=max(0,k-1);q=min(w-1,k+1);u=max(0,r-1);v=min(h-1,r+1)
                dx=(float(grid[r,q])-float(grid[r,l]))/((q-l)*a)
                dz=(float(grid[v,k])-float(grid[u,k]))/((v-u)*-e)
                length=math.sqrt(dx*dx+dz*dz+1)
                out.write(f"vn {-dx/length:.7f} {1/length:.7f} {-dz/length:.7f}\n")
        n=len(cols)
        for r in range(len(rows)-1):
            for k in range(n-1):
                i=r*n+k+1;j=i+1;u=i+n;v=u+1
                # Counterclockwise OBJ winding seen from above.
                for face in ((i,u,j),(j,u,v)):
                    out.write("f "+" ".join(f"{x}/{x}/{x}" for x in face)+"\n")
    return {"file":path.name,"sha256":studio.digest(path),"rows":[r0,r1],"cols":[c0,c1],
            "vertices":len(rows)*len(cols),"triangles":2*(len(rows)-1)*(len(cols)-1)}

def build(inputs,out,year,stride=1,tile_cells=128,correction=None,review=None,bounds=None,local_origin=None,acquisition=None):
    import numpy as np
    import rasterio
    source_records=None
    if acquisition is not None:
        ledger=studio.read(acquisition)
        if ledger["source"]!="https://dgm.stac.lgln.niedersachsen.de/search" or ledger["license"]!="CC BY 4.0":
            raise ValueError("Unexpected acquisition source")
        records={row["filename"]:row for row in ledger["tiles"]}
        source_records=[]
        for path in inputs:
            row=records.get(path.name)
            if row is None or row["sha256"]!=studio.digest(path):raise ValueError("Survey acquisition hash mismatch")
            source_records.append(row)

    from rasterio.merge import merge
    from contextlib import ExitStack
    if not inputs or len(set(map(Path,inputs)))!=len(inputs):raise ValueError("Distinct input tiles required")
    if not 1<=stride<=32 or not 32<=tile_cells<=512 or tile_cells%stride:raise ValueError("Tile cells must be divisible by stride")
    if not 2019<=year<=2100:raise ValueError("Record actual year of data access")
    if out.exists():raise ValueError("Output exists; preserve source versions")
    if correction is not None and (review is None or not review.is_file()):raise ValueError("Correction needs documented evidence")
    with ExitStack() as stack:
        sources=[stack.enter_context(rasterio.open(p)) for p in inputs]
        for src in sources:
            t=src.transform
            if src.crs is None or src.crs.to_epsg()!=25832 or src.count!=1 or src.dtypes[0]!="float32":
                raise ValueError("Expected DGM1 float32 EPSG:25832 single-band GeoTIFF")
            if (t.a,t.b,t.d,t.e)!=(1,0,0,-1) or abs(t.c-round(t.c))>1e-6 or abs(t.f-round(t.f))>1e-6:
                raise ValueError("Expected aligned north-up one-metre grid")
        west=min(s.bounds.left for s in sources);east=max(s.bounds.right for s in sources)
        south=min(s.bounds.bottom for s in sources);north=max(s.bounds.top for s in sources)
        if bounds:
            bw,bs,be,bn=bounds
            if not all(math.isfinite(v) and v==round(v) for v in bounds) or not west<=bw<be<=east or not south<=bs<bn<=north:
                raise ValueError("Crop must be aligned to metre grid and inside input extent")
            west,south,east,north=bounds
        if (east-west)*(north-south)>25_000_000:raise ValueError("Split regional survey into <=25 million sample mosaics")
        mosaic,t=merge(sources,bounds=(west,south,east,north),nodata=-9999,method="first")
        grid=mosaic[0]
        if min(grid.shape)<2 or np.any(~np.isfinite(grid)) or np.any(grid==-9999):
            raise ValueError("Missing survey cells; no interpolation or synthetic fill")
        # Reject any overlapping inconsistent samples instead of silently preferring one.
        for src in sources:
            from rasterio.windows import from_bounds
            sw,ss,se,sn=max(west,src.bounds.left),max(south,src.bounds.bottom),min(east,src.bounds.right),min(north,src.bounds.top)
            if sw>=se or ss>=sn:continue
            col=int(round(sw-t.c));row=int(round(t.f-sn))
            data=src.read(1,window=from_bounds(sw,ss,se,sn,src.transform),masked=True)
            valid=~np.ma.getmaskarray(data)
            window=grid[row:row+data.shape[0],col:col+data.shape[1]]
            if np.any(valid & (np.abs(data.filled(-9999)-window)>0.001)):
                raise ValueError("Overlapping survey tiles disagree")
    original_min=float(grid.min());original_max=float(grid.max())
    origin=list(local_origin) if local_origin is not None else [float(t.c),float(t.f),math.floor(original_min)]
    if len(origin)!=3 or not all(math.isfinite(v) for v in origin):raise ValueError("Invalid shared local origin")
    correction_record=None
    if correction:
        evidence=studio.read(review)
        if evidence.get("status")!="reviewed" or not all(str(evidence.get(k,"")).strip() for k in ("reviewer","source","method","uncertainty")):
            raise ValueError("Correction evidence incomplete")
        if evidence.get("correction_sha256")!=studio.digest(correction):raise ValueError("Correction evidence hash mismatch")
        with rasterio.open(correction) as src:
            if src.crs.to_epsg()!=25832 or src.transform!=t or (src.height,src.width)!=grid.shape or src.count!=1:
                raise ValueError("Correction must exactly match survey grid")
            delta=src.read(1,masked=True)
            if np.any(np.ma.getmaskarray(delta)) or not np.all(np.isfinite(delta)):raise ValueError("Incomplete correction grid")
            grid=grid+delta.data.astype(np.float32)
        correction_record={"sha256":studio.digest(correction),"review_sha256":studio.digest(review),"evidence":evidence,
                           "delta_min_m":float(delta.min()),"delta_max_m":float(delta.max())}
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="terrain-",dir=out.parent) as tmp:
        stage=Path(tmp)/"candidate";stage.mkdir()
        tiles=[]
        for r in range(0,grid.shape[0]-1,tile_cells):
            for c in range(0,grid.shape[1]-1,tile_cells):
                name=f"tile-{r:05d}-{c:05d}.obj"
                tiles.append(mesh_tile(stage/name,grid,r,c,min(r+tile_cells,grid.shape[0]-1),min(c+tile_cells,grid.shape[1]-1),tuple(t)[:6],origin,stride))
        # Native-grid surface sampler; float32 little-endian elevations in metres, row-major.
        grid_path=stage/"heights.f32"
        grid.astype("<f4").tofile(grid_path)
        record={"height_grid":{"file":grid_path.name,"sha256":studio.digest(grid_path),"rows":int(grid.shape[0]),"cols":int(grid.shape[1]),"encoding":"float32-le-row-major","sample_center_easting":west+0.5,"sample_center_northing":north-0.5},"schema":1,"status":"candidate","surface":"reviewed-correction-hypothesis" if correction else "modern-survey",
                "crs":"EPSG:25832","vertical_crs":"EPSG:7837 (provider metadata)","origin_easting_northing_height":origin,
                "axes":"x east; y up; z south; metres","bounds":[west,south,east,north],"sample_spacing_m":1,"mesh_stride_m":stride,
                "survey_range_m":[original_min,original_max],"mesh_range_m":[float(grid.min()),float(grid.max())],
                "source":"LGLN DGM1 (acquisition ledger bound)" if source_records else "Unverified input raster / technical fixture",
                "license":"CC BY 4.0 https://creativecommons.org/licenses/by/4.0/" if source_records else "Unverified",
                "attribution":f"LGLN ({year}), CC BY 4.0, data modified for 3D rendering" if source_records else None,
                "acquisition_sha256":studio.digest(acquisition) if acquisition else None,"source_records":source_records,"inputs":[{"file":p.name,"sha256":studio.digest(p)} for p in inputs],
                "correction":correction_record,"tiles":tiles,"code_sha256":studio.digest(Path(__file__))}
        (stage/"terrain.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
        stage.rename(out)
    print(f"Exported {len(tiles)} surveyed terrain tiles to {out}")
    return record

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("episode");p.add_argument("--input",type=Path,nargs="+",required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--year",type=int,required=True);p.add_argument("--stride",type=int,default=1);p.add_argument("--tile-cells",type=int,default=128)
    p.add_argument("--correction",type=Path);p.add_argument("--correction-review",type=Path)
    p.add_argument("--bounds",type=float,nargs=4,metavar=("WEST","SOUTH","EAST","NORTH"))
    p.add_argument("--acquisition",type=Path,help="Bind actual official input files to acquisition ledger")
    p.add_argument("--local-origin",type=float,nargs=3,metavar=("EASTING","NORTHING","HEIGHT"))
    a=p.parse_args();studio.episode_folder(a.episode)
    build([p.resolve() for p in a.input],a.out.resolve()/a.episode,a.year,a.stride,a.tile_cells,a.correction,a.correction_review,a.bounds,a.local_origin,a.acquisition)
