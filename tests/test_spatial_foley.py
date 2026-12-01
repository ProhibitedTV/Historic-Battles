import array,copy,math,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import spatial_foley as f,preview_ambience as a,studio,produce,field_audio_intake as intake
class SpatialTests(unittest.TestCase):
    def test_spatial_and_exact_clock(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);picture=p/"picture.mp4";picture.write_bytes(b"fixture");library=p/"library";library.mkdir()
            samples=60000
            source=array.array("h",(round(4000*math.sin(i*.07)) for i in range(samples*2)))
            a.write_pcm(library/"footstep.wav",2,source)
            produce.write_json(library/"sound-receipt.json",{"clips":[{"kind":"footstep","file":"footstep.wav","samples":samples,"sha256":studio.digest(library/"footstep.wav")}]})
            plan={"schema":1,"picture_sha256":studio.digest(picture),"fps":30,"frames":60,"review_status":"picture-events-reviewed","reviewer":"synthetic test only","events":[{"id":"test","kind":"footstep","frame":30,"camera_right_m":2,"camera_up_m":0,"camera_forward_m":2,"gain_db":-3,"visual_witness":"synthetic fixture"}]}
            events=p/"events.json";produce.write_json(events,plan)
            with patch.object(produce,"probe",return_value={"streams":[{"codec_type":"video","avg_frame_rate":"30/1","nb_frames":"60"}]}):
                report=f.render(picture,events,library,p/"out")
                self.assertEqual(report["samples"],96000);self.assertEqual(report["events"][0]["contact_sample"],48000)
                pcm=a.read_pcm(p/"out/foley.wav",2,96000)
                self.assertGreater(sum(v*v for v in pcm[1::2]),sum(v*v for v in pcm[::2]))
                self.assertTrue(all(v==0 for v in pcm[:(48000-8640)*2]))
                bad=copy.deepcopy(plan);bad["picture_sha256"]="0"*64;produce.write_json(events,bad)
                with self.assertRaises(ValueError):f.render(picture,events,library,p/"bad")
    def test_field_original_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);source=p/"source.wav";source.write_bytes(b"not audio")
            with self.assertRaises(ValueError):intake.intake("bueckeberg-rain",source,p/"out","0"*64,"authorized-original")
            with self.assertRaises(ValueError):intake.intake("bueckeberg-rain",source,p/"out",studio.digest(source),"preview")
            self.assertFalse((p/"out").exists())
