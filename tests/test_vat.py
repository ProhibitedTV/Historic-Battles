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
    def test_preserves_uv_and_linear_vertex_color(self):
        import json
        d=sample();d["uvs"]=[[0,0],[1,0],[0,1]];d["colors"]=[[.2,.4,.6,1]]*3
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"vat";vat.bake(d,path)
            mesh=json.loads((path/"mesh.json").read_text())
            self.assertEqual(mesh["uvs"],d["uvs"]);self.assertEqual(mesh["colors"],d["colors"])
            d["colors"][0]=[2,0,0,1]
            with self.assertRaises(ValueError):vat.bake(d,Path(tmp)/"bad")
            self.assertFalse((Path(tmp)/"bad").exists())
    def test_invalid_loop(self):
        d=sample();d["frames"].pop()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"loop"):vat.bake(d,Path(tmp)/"vat")
    def test_changing_topology(self):
        d=sample();d["frames"][1]["positions"]=[]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"topology"):vat.bake(d,Path(tmp)/"vat")
