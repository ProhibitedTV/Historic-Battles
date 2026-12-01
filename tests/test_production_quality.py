import copy,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import production_quality as q,studio,produce,render_finish,material_pins
class ProductionQualityTests(unittest.TestCase):
    def test_configuration(self):
        self.assertEqual(q.config({"resolution":"4k"})["visual_policy"],q.POLICY)
        self.assertEqual(q.config({"resolution":"1080p","enhanced_woodland":True})["visual_policy"],q.POLICY)
        for config in ({"resolution":"720p"},{"resolution":"4k","enhanced_woodland":False},{"resolution":"1080p","visual_policy":"old"}):
            with self.assertRaises(ValueError):q.config(config)
    def test_photographic_source_pin(self):
        pin=material_pins.PINS["Ground053"]
        good={"archive_sha256":pin["archive_sha256"],"files":dict(pin["files"]),"dimensions":{n:pin["dimensions"] for n in q.MAPS}}
        material_pins.verify(good,"Ground053")
        good["files"]["normal.png"]="0"*64
        with self.assertRaises(ValueError):material_pins.verify(good,"Ground053")
    def test_receipt_fail_closed(self):
        def scan(asset):
            pin=material_pins.PINS[asset]
            return {"source":{"asset":asset,"license":"CC0-1.0"},"archive_sha256":pin["archive_sha256"],"files":dict(pin["files"]),"size":1024,"dimensions":{n:pin["dimensions"] for n in q.MAPS}}
        with tempfile.TemporaryDirectory() as t:
            clip=Path(t)/"survey-study.mp4";clip.write_bytes(b"test-receipt-not-real-video")
            receipt={"resolution":[1920,1080],"frames":24,"video_sha256":studio.digest(clip),"quality_profile":"cinema","enhanced_woodland":True,"source_sha256":"e3abd7c03951a9a9974a1a16397e1e2a78630de47703136125b37d364e9ee8fe","material_candidate":scan("Ground053"),"forest_candidate":{"spec":{"bark":scan("Bark001"),"geometry_policy":"dense-twig-crown-v3"},"trees":[{"leaf_count":7200} for _ in range(6)]},"explicit_bark_bound":6,"tree_instances":177,"ground_detail_counts":[700,2300,450],"ground_contact":{"aligned_litter":2300,"min_gap_m":.004,"max_gap_m":.08},"atmosphere":{"sky":"physical","turbidity":5.5,"fog_density":.0045,"fog_anisotropy":.33,"ambient_inject":.38,"tonemap_white":4.0}}
            receipt["view_preset"]=2
            receipt["composition"]={"name":"ground-dolly","view":2,"samples":24,"minimum_clearance_m":3,"travel_m":16}
            receipt["render_finishing"]={"runtime":{"settings":render_finish.SETTINGS,"taa":True,"debanding":True,"warmup_frames":16},"warmup_discarded":16,"crf":12,"color":render_finish.COLOR}
            sheet=clip.parent/"review-sheet.png";sheet.write_bytes(b"fixture sheet")
            receipt["frame_audit"]={"frames":24,"analysis_resolution":[160,90],"video_sha256":studio.digest(clip),"min_mean_luma":60,"max_mean_luma":140,"min_luma_stddev":20,"longest_repeat_transitions":0,"max_near_black_fraction":.01,"max_near_white_fraction":.01,"mean_adjacent_delta":1,"max_adjacent_delta":2,"review_sheet":{"frames":sorted({round(i*23/7) for i in range(8)}),"sha256":studio.digest(sheet)}}
            receipt["layered_ground"]={"shader":"survey_ground.gdshader","maps":["base_color","normal_map","roughness_map","height_map"],"geometry_displaced":False,"tiles":9,"macro_scale":.17,"secondary_scale":.47,"moss_strength":.72,"microdetail_strength":.55}
            receipt["foliage_bindings"]=[{"shader":"res://foliage_wind.gdshader","uv_vertices":1000,"midrib_width":.012,"lateral_veins":7,"transmission_strength":.36,"wind_strength":.045} for _ in range(6)]
            receipt["deadwood"]={"count":24,"support_samples":312,"bark_maps":3,"end_grain_surfaces":24,"min_fracture_span_m":.08,"min_underside_gap_m":-.08,"max_underside_gap_m":.04,"min_length_m":1.3,"max_length_m":3.5}
            receipt["tree_batches"]={"instances":177,"variants":6,"batches":24,"cell_m":64,"full_mesh":True,"maximum_transform_error":0.00001}
            receipt["understory"]={"families":["grass","shrub","sapling","leaf_litter"],"counts":[4200,720,160,4200],"triangles":[4200*54,720*100,160*100,4200*112],"batches":300,"cell_m":16,"grounded_roots":5080,"max_root_offset_m":.012,"aligned_leaf_litter":4200,"max_leaf_gap_m":.08}
            receipt["bark_variation"]={"shared_scan":True,"colors":[[.5+i*.05,.6,.7] for i in range(6)]}
            receipt["woodland_light"]={"sun_energy":1.0,"angular_distance_deg":3.5}
            receipt["distant_forest"]={"instances":480,"submitted_triangles":23903040,"batches":220,"cell_m":32,"minimum_inner_distance_m":3.1,"maximum_root_error_m":0.0,"maximum_transform_error":0.0,"full_mesh":True,"survey_rows":385,"survey_cols":385}
            receipt["seam_normals"]="shared-context-grid"
            receipt["context_terrain"]={"bounds":[438308,5804308,438693,5804693],"mesh_stride_m":1,"tiles":[{} for _ in range(9)],"surface":"modern-survey","inputs":[{"file":"dgm1_32_438_5804_1_ni_2017.tif","sha256":receipt["source_sha256"]}]}
            path=clip.parent/"acceptance.json";produce.write_json(path,receipt)
            self.assertEqual(q.verify(clip,24,1920,1080)["policy"],q.POLICY)
            for k,v in (("distant_forest",None),("context_terrain",None),("understory",None),("bark_variation",None),("woodland_light",None),("enhanced_woodland",False),("tree_instances",149),("ground_detail_counts",[700,2300,449]),("explicit_bark_bound",2),("video_sha256","wrong"),("quality_profile","technical"),("material_candidate",None),("layered_ground",None),("foliage_bindings",[]),("deadwood",None),("tree_batches",None),("tree_batches",{"instances":176,"variants":6,"batches":24,"cell_m":64,"full_mesh":True,"maximum_transform_error":0.00001}),("deadwood",{"count":24,"support_samples":312,"bark_maps":3,"end_grain_surfaces":24,"min_underside_gap_m":-.08,"max_underside_gap_m":.2,"min_length_m":1.3,"max_length_m":3.5}),("atmosphere",None),("render_finishing",None),("frame_audit",None),("composition",None),("composition",{"name":"ground-dolly","view":2,"samples":24,"minimum_clearance_m":2,"travel_m":16}),("ground_contact",None),("ground_contact",{"aligned_litter":2300,"min_gap_m":.004,"max_gap_m":.12})):
                bad=copy.deepcopy(receipt);bad[k]=v;produce.write_json(path,bad)
                with self.assertRaises(ValueError):q.verify(clip,24,1920,1080)
            produce.write_json(path,receipt)
            with self.assertRaises(ValueError):q.verify(clip,24,1280,720)
