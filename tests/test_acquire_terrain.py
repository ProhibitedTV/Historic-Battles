import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import acquire_terrain
class AcquisitionTests(unittest.TestCase):
    def test_discovery(self):
        def fake(url):
            return {"features":[{"collection":"dgm1","id":"tile-a","properties":{"datetime":"2024-01-01T00:00:00Z"},"assets":{"data":{"href":"https://example.org/tile.tif","type":"image/tiff; application=geotiff"}}}],"links":[]}
        rows=acquire_terrain.discover((8.1,52.39,8.15,52.43),fake)
        self.assertEqual(rows[0]["filename"],"tile-a.tif")
    def test_outside(self):
        with self.assertRaises(ValueError):acquire_terrain.discover((0,0,1,1),lambda _:None)
