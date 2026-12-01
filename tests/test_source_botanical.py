import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import source_botanical as b
class BotanicalIntakeTests(unittest.TestCase):
    def test_metadata(self):
        row={"url":"https://dl.polyhaven.org/file/ph-assets/Models/gltf/2k/fern_02/fern_02_2k.gltf","md5":"a"*32,"size":100,"include":{"textures/fern.png":{"url":"https://dl.polyhaven.org/file/fern.png","md5":"b"*32,"size":200}}}
        data={"gltf":{"2k":{"gltf":row}}}
        name,files=b.model_files(data)
        self.assertEqual(name,"fern_02_2k.gltf")
        self.assertEqual(len(files),2)
        row["include"]["../escape"]=row["include"]["textures/fern.png"]
        with self.assertRaises(ValueError):b.model_files(data)
    def test_reject_external_host(self):
        with self.assertRaises(ValueError):b.trusted("https://example.com/model.gltf")
