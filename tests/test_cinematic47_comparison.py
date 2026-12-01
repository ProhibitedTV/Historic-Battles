import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import cinematic47_review as c,studio,produce
class LightingComparisonTests(unittest.TestCase):
    def test_matched_inputs_and_tamper(self):
        with tempfile.TemporaryDirectory() as d:
            b=Path(d)/"base";a=Path(d)/"alt";b.mkdir();a.mkdir()
            common={"source_sha256":"source","bounds":[1,2,3,4],"resolution":[3840,2160],"frames":36,"view_preset":2,"character_candidate":{"pin":"actor"},"forest_candidate":{"pin":"trees"},"material_candidate":{"pin":"soil"},"context_terrain":{"pin":"terrain"},"first":{},"last":{},"frame_audit":{}}
            for folder,profile in ((b,None),(a,{"sdfgi":True})):
                clip=folder/"survey-study.mp4";clip.write_bytes(folder.name.encode())
                produce.write_json(folder/"acceptance.json",{**common,"video_sha256":studio.digest(clip),"cinematic47":profile})
            self.assertFalse(c.compare(b,a)["visual_approved"])
            (a/"survey-study.mp4").write_bytes(b"tampered")
            with self.assertRaises(ValueError):c.compare(b,a)

    def test_rejects_measured_overexposure(self):
        bad={"median":.813,"p95":.984,"highlights_fraction":.133,"shadows_fraction":.001}
        with self.assertRaises(ValueError):c.require_portrait_exposure([bad])
        c.require_portrait_exposure([{"median":.35,"p95":.74,"highlights_fraction":.01,"shadows_fraction":.02}])
