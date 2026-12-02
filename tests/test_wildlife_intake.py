import sys,tempfile,unittest,json,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import wildlife_intake as w,studio
class WildlifeIntakeTests(unittest.TestCase):
    def test_source_rejection_and_hash(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);f=p/"deer.glb";payload=json.dumps({"asset":{"version":"2.0"},"meshes":[{}],"skins":[{}],"animations":[{}]}).encode()
            payload+=b" "*((-len(payload))%4)
            f.write_bytes(struct.pack("<4sII",b"glTF",2,len(payload)+20)+struct.pack("<I4s",len(payload),b"JSON")+payload)
            row={"id":"deer","species":"roe-deer","taxon":"Capreolus capreolus","license":"CC-BY-4.0","license_url":w.LICENSES["CC-BY-4.0"],"creator":"fixture","source_url":"https://example.org/model","license_evidence_url":"https://example.org/license","reviewer":"fixture","acquisition_method":"fixture","authorized_download":True,"source_identity_reviewed":True,"appearance":"realistic-candidate","file":f.name,"sha256":studio.digest(f),"forward":"+Y","landmarks":{x:{"mesh":"deer","vertex":i} for i,x in enumerate(("ground","shoulder","nose","rump"))}}
            def write(): (p/"intake.json").write_text(json.dumps({"schema":1,"assets":[row]}))
            write();self.assertEqual(w.plan(p)["assets"][0]["scale"]["target_m"],.68)
            for field,value in (("license","CC-BY-NC-4.0"),("taxon","Odocoileus virginianus"),("appearance","stylized"),("sha256","0"*64)):
                old=row[field];row[field]=value;write()
                with self.assertRaises(ValueError):w.plan(p)
                row[field]=old
