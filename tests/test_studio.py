import hashlib,json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import studio
class StudioTests(unittest.TestCase):
    def test_scaffold_isolation(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            a=studio.scaffold("rome","one","One",root)
            b=studio.scaffold("medieval","two","Two",root)
            self.assertNotEqual(a,b)
            self.assertEqual(studio.catalog(a,root),{})
            with self.assertRaises(ValueError): studio.scaffold("other","one","Duplicate",root)
            with self.assertRaises(ValueError): studio.cinematic_assets(a,{"shots":[{"id":"test","scene":"scenes/a.tscn"}]},root)
    def test_asset_hash_and_scene_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            a=studio.scaffold("rome","one","One",root)
            records=[]
            for name,role in [("scenes/a.tscn","scene"),("assets/a.glb","character")]:
                f=a/name;f.write_bytes(b"example")
                records.append({"path":name,"sha256":hashlib.sha256(b"example").hexdigest(),"source":"original","license":"owned","role":role,"reviewer":"test","status":"approved"})
            (a/"asset_manifest.json").write_text(json.dumps({"schema":1,"files":records,"shared_packs":[]}))
            self.assertEqual(len(studio.cinematic_assets(a,{"shots":[{"id":"a","scene":"scenes/a.tscn"}]},root)),2)
            (a/"assets/a.glb").write_bytes(b"changed")
            with self.assertRaises(ValueError): studio.catalog(a,root)
    def test_traversal(self):
        for path in ("../x","/a","assets/../../a","assets\\x","C:/x"):
            with self.assertRaises(ValueError): studio.relative(path)
if __name__=="__main__": unittest.main()
