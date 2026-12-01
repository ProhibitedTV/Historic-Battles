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
    def test_sealed_atlas_and_mutation(self):
        import vat_fixture
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);d=sample();d["uvs"]=[[0,0],[1,0],[0,1]]
            vat.bake(d,root/"vat")
            vat_fixture.write_fixture_png(root/"color.png")
            vat_fixture.write_fixture_png(root/"roughness.png",True)
            record=vat.attach_maps(root/"vat",root/"color.png",root/"roughness.png")
            self.assertEqual(record["surface_maps"]["dimensions"],[64,64])
            self.assertEqual(vat.verify(root/"vat"),record)
            with self.assertRaises(ValueError):vat.attach_maps(root/"vat",root/"color.png",root/"roughness.png")
            (root/"vat"/"atlas-albedo.png").write_bytes(b"changed")
            with self.assertRaises(ValueError):vat.verify(root/"vat")
    def test_exact_compaction_preserves_all_samples_and_seams(self):
        # A pair of triangles shares corners 0/3 and 2/4; vertex 4 has a UV seam.
        p=[[0,0,0],[1,0,0],[0,1,0],[0,0,0],[0,1,0],[-1,0,0]]
        n=[[0,0,1]]*6
        peak=[x[:] for x in p];peak[1][2]=.2
        d={"vertices":p,"normals":n,"uvs":[[0,0],[1,0],[0,1],[0,0],[.5,1],[1,1]],"indices":list(range(6)),"fps":30,"frames":[{"positions":x,"normals":n} for x in (p,peak,p)]}
        compact,r=vat.compact_samples(d,[0,1,2,0,2,3])
        self.assertEqual(r,{"source_vertices":6,"unique_vertices":5,"triangles":2,"exact_reconstruction":True,"removed_vertices":1})
        self.assertEqual(compact["indices"],[0,1,2,0,3,4])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=vat.bake(d,root/"original");b=vat.bake(compact,root/"compact")
            self.assertEqual(a["triangles"],b["triangles"])
            self.assertEqual(a["texture_bytes"]-b["texture_bytes"],64)
        # An otherwise identical corner with different motion is not merged.
        peak[3][2]=.1
        _,r=vat.compact_samples(d,[0,1,2,0,2,3])
        self.assertEqual(r["unique_vertices"],6)
    def test_compaction_never_welds_source_groups(self):
        d=sample()
        d["vertices"]=d["vertices"]*2;d["normals"]=d["normals"]*2;d["indices"]+= [3,4,5]
        for frame in d["frames"]:
            frame["positions"]=frame["positions"]*2;frame["normals"]=frame["normals"]*2
        _,r=vat.compact_samples(d,list(range(6)))
        self.assertEqual(r["removed_vertices"],0)
    def test_invalid_loop(self):
        d=sample();d["frames"].pop()
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"loop"):vat.bake(d,Path(tmp)/"vat")
    def test_changing_topology(self):
        d=sample();d["frames"][1]["positions"]=[]
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"topology"):vat.bake(d,Path(tmp)/"vat")
