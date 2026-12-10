import sys,unittest,tempfile,copy,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import editorial_survey_night as n
import editorial_clock,studio
from unittest.mock import patch
class EditorialSurveyTests(unittest.TestCase):
    def test_exact_distinct_orders(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        rows=n.orders(clock)
        self.assertEqual([(r["shot"],r["frames"],r["view"]) for r in rows],[("opening-relief",900,0),("regional-landscape",1050,1),("storm-world",1350,2),("survey-return",1200,4),("quiet-landscape",1200,3)])
        self.assertEqual(sum(r["frames"] for r in rows),5700)
        self.assertGreater(n.scratch_required(1200),n.scratch_required(900))
        self.assertGreater(n.scratch_required(1200),12*n.GIB)
    def test_prior_plan_requires_exact_clock_and_sources(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        pins={"terrain":"a"*64}
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);path=root/"campaign-plan.json"
            p={"editorial_sha256":n.ea.plan_key(clock),"sources":pins,"revision":"b"*40,
               "config_sha256":"c"*64,"orders":n.orders(clock)[:-1],"publication_approved":False}
            path.write_text(json.dumps(p))
            previous=n.prior_plan(root,clock,pins)
            self.assertEqual(previous["revision"],"b"*40)
            self.assertEqual(previous["plan_sha256"],studio.digest(path))
            self.assertNotIn(n.orders(clock)[-1],previous["orders"])
            with self.assertRaises(ValueError):n.prior_plan(root,clock,{"terrain":"d"*64})
            p["editorial_sha256"]="0"*64;path.write_text(json.dumps(p))
            with self.assertRaises(ValueError):n.prior_plan(root,clock,pins)
    def test_reject_overlaps(self):
        with self.assertRaises(ValueError):n.separate([Path("/source"),Path("/source/output")])
        n.separate([Path("/source"),Path("/archive"),Path("/scratch")])
    def test_reject_storyboard_changes(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        clock["shots"][0]["required_assets"].append("fake-asset")
        with self.assertRaises(ValueError):n.orders(clock)

    def test_invalid_clip_does_not_poison_other_shots(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)
            manifest={"schema":1,"editorial_sha256":n.ea.plan_key(clock),"clips":{}}
            n.publish_manifest(clock,manifest,out)
            before=(out/"media.json").read_bytes()
            with self.assertRaises(ValueError):
                n.publish_clip(clock,manifest,out,"unknown",{"status":"bad"})
            self.assertEqual(manifest["clips"],{})
            self.assertEqual((out/"media.json").read_bytes(),before)
            report=n.publish_manifest(clock,manifest,out)
            self.assertEqual(report["candidate_frames"],0)

    def test_verified_clip_is_committed_only_after_validation(self):
        manifest={"clips":{"first":{"sha256":"old"}}}
        with patch.object(n,"publish_manifest",side_effect=ValueError("bad")):
            with self.assertRaises(ValueError):
                n.publish_clip({},manifest,Path("."),"second",{"sha256":"new"})
        self.assertNotIn("second",manifest["clips"])
        with patch.object(n,"publish_manifest",return_value={"candidate_frames":42}):
            result=n.publish_clip({},manifest,Path("."),"second",{"sha256":"new"})
        self.assertEqual(result["candidate_frames"],42)
        self.assertEqual(set(manifest["clips"]),{"first","second"})

    def test_stereo_failure_retains_sealed_narration(self):
        manifest={"narration":{"sha256":"sealed"},"clips":{"shot":{"sha256":"picture"}}}
        with patch.object(n.editorial_stereo,"generate",side_effect=ValueError("bad mix")), patch.object(n.editorial_ambience,"derive") as ambience:
            error=n.prepare_audio({},Path("."),{},Path("."),Path("."),"sealed",manifest)
        self.assertEqual(error,"stereo: bad mix")
        self.assertNotIn("mix",manifest)
        self.assertEqual(manifest["narration"]["sha256"],"sealed")
        self.assertEqual(manifest["clips"]["shot"]["sha256"],"picture")
        ambience.assert_not_called()

    def test_ambience_failure_retains_base_stereo(self):
        manifest={"narration":{"sha256":"sealed"},"clips":{}}
        base={"sha256":"stereo"}
        with patch.object(n.editorial_stereo,"generate",return_value=base), patch.object(n.editorial_ambience,"derive",side_effect=ValueError("headroom")):
            error=n.prepare_audio({},Path("."),{},Path("."),Path("."),"sealed",manifest)
        self.assertEqual(error,"ambience: headroom")
        self.assertEqual(manifest["mix"],base)

    def test_prior_uhd_picture_reuses_exact_native_cache_only(self):
        clock=editorial_clock.compile_plan(studio.episode_folder(n.EPISODE))
        row=n.orders(clock)[0]
        pins={"terrain":"a"*64}
        revision="b"*40
        config_sha="c"*64
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"prior";root.mkdir()
            out=Path(td)/"new";out.mkdir()
            plan={"editorial_sha256":n.ea.plan_key(clock),"sources":pins,"revision":revision,
                  "config_sha256":config_sha,"orders":[row],"publication_approved":False,
                  "resolution":list(n.ea.UHD)}
            (root/"campaign-plan.json").write_text(json.dumps(plan))
            previous=n.prior_plan(root,clock,pins)
            key=n.produce.fingerprint({"revision":revision,"sources":pins,"order":row,
                    "config":config_sha,"clock":n.ea.plan_key(clock),"policy":n.quality.POLICY,"size":n.ea.UHD})
            source=root/"survey"/key;source.mkdir(parents=True)
            (source/"survey-study.mp4").write_bytes(b"candidate")
            receipt={"source_revision":revision,"source_pins":pins,"editorial_sha256":n.ea.plan_key(clock),
                     "frames":row["frames"],"fps":30,"resolution":list(n.ea.UHD),"sources":row["sources"],
                     "evidence_label":row["evidence_label"],"ecology_approved":False,"historical_approved":False,
                     "visual_approved":False,"publication_approved":False}
            with patch.object(n,"verify_survey",return_value=receipt) as verify:
                self.assertIsNone(n.reuse_picture(previous,row,clock,pins,{},out,n.ea.HD))
                verify.assert_not_called()
                dest,actual=n.reuse_picture(previous,row,clock,pins,{},out,n.ea.UHD)
                self.assertEqual(actual,receipt)
                self.assertEqual(dest,out/"survey"/key)
                self.assertEqual((dest/"survey-study.mp4").read_bytes(),b"candidate")
                self.assertTrue(all(call.args[-1]==n.ea.UHD for call in verify.call_args_list))
                verify.return_value={**receipt,"resolution":list(n.ea.HD)}
                with self.assertRaisesRegex(ValueError,"provenance mismatch"):
                    n.reuse_picture(previous,row,clock,pins,{},out,n.ea.UHD)
            del plan["resolution"]
            (root/"campaign-plan.json").write_text(json.dumps(plan))
            legacy=n.prior_plan(root,clock,pins)
            with patch.object(n,"verify_survey") as verify:
                self.assertIsNone(n.reuse_picture(legacy,row,clock,pins,{},out,n.ea.UHD))
                verify.assert_not_called()
            plan["resolution"]=[2560,1440]
            (root/"campaign-plan.json").write_text(json.dumps(plan))
            with self.assertRaisesRegex(ValueError,"Invalid prior picture resolution"):
                n.prior_plan(root,clock,pins)
