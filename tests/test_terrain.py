import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import terrain,studio
try:
    import numpy as np
    import rasterio
    from rasterio.transform import from_origin
except ImportError:
    np=None
@unittest.skipIf(np is None,"GIS dependency not installed")
class TerrainTests(unittest.TestCase):
    def raster(self,path,values,origin=(400000,5800000)):
        with rasterio.open(path,"w",driver="GTiff",width=values.shape[1],height=values.shape[0],count=1,dtype="float32",crs="EPSG:25832",transform=from_origin(*origin,1,1),nodata=-9999) as f:f.write(values.astype("float32"),1)
    def test_grid_and_seam(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/"test.tif"
            y,x=np.indices((65,65));self.raster(src,80+x*0.1-y*0.2)
            result=terrain.build([src],root/"out",2024,1,32)
            self.assertEqual(len(result["tiles"]),4)
            a=(root/"out"/"tile-00000-00000.obj").read_text().splitlines()
            b=(root/"out"/"tile-00000-00032.obj").read_text().splitlines()
            av=[s for s in a if s.startswith("v ")];bv=[s for s in b if s.startswith("v ")]
            self.assertEqual(av[32],bv[0])
            an=[s for s in a if s.startswith("vn ")];bn=[s for s in b if s.startswith("vn ")]
            self.assertEqual(an[32],bn[0])
            self.assertEqual(result["surface"],"modern-survey")
    def test_nodata_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/"test.tif";g=np.zeros((33,33));g[1,1]=-9999;self.raster(src,g)
            with self.assertRaises(ValueError):terrain.build([src],root/"out",2024)
    def test_correction_provenance(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/"test.tif";delta=root/"delta.tif";g=np.full((33,33),80.0);self.raster(src,g);self.raster(delta,g*0-0.5)
            with self.assertRaises(ValueError):terrain.build([src],root/"bad",2024,correction=delta)
            review=root/"review.json";review.write_text(json.dumps({"status":"reviewed","reviewer":"synthetic test","source":"fixture only","method":"constant test","uncertainty":"not historical","correction_sha256":studio.digest(delta)}))
            result=terrain.build([src],root/"out",2024,correction=delta,review=review)
            self.assertEqual(result["mesh_range_m"],[79.5,79.5]);self.assertEqual(result["surface"],"reviewed-correction-hypothesis")
    def test_crop_shared_origin(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);src=root/"test.tif"
            y,x=np.indices((65,65));self.raster(src,80+x*0.1-y*0.2)
            result=terrain.build([src],root/"out",2024,bounds=[400010,5799950,400050,5799990],local_origin=[400000,5800000,0])
            self.assertEqual(result["bounds"],[400010,5799950,400050,5799990])
            self.assertEqual(result["origin_easting_northing_height"],[400000,5800000,0])
            first=next(s for s in (root/"out"/result["tiles"][0]["file"]).read_text().splitlines() if s.startswith("v "))
            self.assertTrue(first.startswith("v 10.500000 "))
