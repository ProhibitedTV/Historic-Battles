import sys,tempfile,unittest,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import vat
def sample():
    vertices=[[0,0,0],[1,0,0],[0,1,0]]
    normals=[[0,0,1]]*3
    return {"vertices":vertices,"normals":normals,"indices":[0,1,2],"fps":30,"frames":[{"positions":p,"normals":normals} for p in (vertices,[[0,0,0],[1,0,0],[0,1,.2]],vertices)]}
class VATTests(unittest.TestCase):
    def test_exact_linear_bytes_and_loop(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"vat";r=vat.bake(sample(),path)
            self.assertEqual((r["width"],r["height"],r["texture_bytes"]),(3,2,192))
            data=(path/"positions.rgba32f").read_bytes()
            self.assertAlmostEqual(struct.unpack_from("<4f",data,5*16)[2],.2)
            self.assertEqual(vat.verify(path),r)
            (path/"positions.rgba32f").write_bytes(data[:-1])
            with self.assertRaises(ValueError):vat.verify(path)
    def test_invalid_loop(self):
        d=sample();d["frames"].pop()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"loop"):vat.bake(d,Path(tmp)/"vat")
    def test_changing_topology(self):
        d=sample();d["frames"][1]["positions"]=[]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"topology"):vat.bake(d,Path(tmp)/"vat")
