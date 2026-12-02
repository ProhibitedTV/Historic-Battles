import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import historical_graphics as g
import studio
class HistoricalGraphicsTests(unittest.TestCase):
    def test_exact_graphic_only_orders(self):
        clock,orders=g.orders(studio.episode_folder(g.EPISODE))
        self.assertEqual(clock["frames"],29550)
        self.assertEqual([r["shot"] for r in orders],["army-count","conflict-introduction","source-perspectives","historical-uncertainty","interpretation"])
        self.assertEqual([r["frames"] for r in orders],[1200,1200,900,1050,1050])
        self.assertEqual([sum(r["page_seconds"])*30 for r in orders],[1200,1200,900,1050,1050])
        self.assertEqual([len(r["sources"]) for r in orders],[1,2,2,3,2])
        self.assertTrue(all(s["url"].startswith("https://") for r in orders for s in r["sources"]))

    def test_cache_identity_changes_with_teaching_content(self):
        import copy
        _,orders=g.orders(studio.episode_folder(g.EPISODE))
        original=orders[0];changed=copy.deepcopy(original)
        changed['pages'][0][2][0]=('4','legions')
        self.assertNotEqual(g.render_contract(original),g.render_contract(changed))
        for row in orders[2:]:
            self.assertEqual(g.assembly.plan_key(row),g.LEGACY_ORDERS[row['shot']])

    def test_partial_package_reuses_only_unchanged_verified_scene(self):
        import tempfile,copy
        from unittest.mock import patch
        clock,orders=g.orders(studio.episode_folder(g.EPISODE))
        order=orders[0];ident=order['shot']
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/ident;folder.mkdir()
            clip=folder/'picture.mp4';clip.write_bytes(b'fixture-video')
            still=folder/'decoded-1.png';still.write_bytes(b'fixture-still')
            digest=studio.digest(clip)
            rec={'shot':ident,'source_revision':'a'*40,'video_sha256':digest,
                 'frames':order['frames'],'fps':30,'editorial_sha256':g.assembly.plan_key(clock),
                 'source_hashes':clock['source_hashes'],'sources':order['sources'],
                 'resolution':[1920,1080],'kind':'native-typographic-graphic',
                 'render_contract_sha256':g.render_contract(order),
                 'visual_approved':False,'historical_approved':False,'publication_approved':False,
                 'frame_audit':{'video_sha256':digest,'frames':order['frames'],
                     'analysis_resolution':[160,90],'min_mean_luma':20,'max_mean_luma':90,
                     'min_luma_stddev':20,'longest_repeat_transitions':0},
                 'review_frames':{still.name:studio.digest(still)}}
            receipt=folder/'receipt.json';g.write(receipt,rec)
            entry={'shot':ident,'status':'unapproved-candidate','source_revision':'a'*40,
                   'path':ident+'/picture.mp4','sha256':digest,
                   'receipt_path':ident+'/receipt.json','receipt_sha256':studio.digest(receipt)}
            manifest={'schema':1,'editorial_sha256':g.assembly.plan_key(clock),'clips':{ident:entry}}
            def save():
                g.write(receipt,rec);entry['receipt_sha256']=studio.digest(receipt)
                g.write(root/'media.json',manifest)
            save()
            with patch.object(g.assembly,'check_clip'):
                self.assertEqual(set(g.reusable_entries(root,clock,orders,'ffprobe')),{ident})
                changed=copy.deepcopy(orders);changed[0]['pages'][0][2][0]=('4','legions')
                self.assertEqual(g.reusable_entries(root,clock,changed,'ffprobe'),{})
                rec['publication_approved']=True;save()
                with self.assertRaises(ValueError):g.reusable_entries(root,clock,orders,'ffprobe')
                rec['publication_approved']=False;save()
                still.write_bytes(b'changed')
                with self.assertRaises(ValueError):g.reusable_entries(root,clock,orders,'ffprobe')
                still.write_bytes(b'fixture-still')
                clip.write_bytes(b'changed')
                with self.assertRaises(ValueError):g.reusable_entries(root,clock,orders,'ffprobe')

    def test_original_scene_pins_survive_a_combined_manifest(self):
        import copy
        _,orders=g.orders(studio.episode_folder(g.EPISODE))
        order=orders[2];video,receipt=g.LEGACY_CLIPS[order['shot']]
        entry={'source_revision':'b4b523127f6d90d62b5015f03c47c7289ca75218',
               'sha256':video,'receipt_sha256':receipt}
        self.assertTrue(g.original_scene(entry,order))
        self.assertFalse(g.original_scene({**entry,'receipt_sha256':'0'*64},order))
        self.assertFalse(g.original_scene({**entry,'sha256':'0'*64},order))
        changed=copy.deepcopy(order);changed['pages'][0][2][0]=('Changed','Unverified content')
        self.assertFalse(g.original_scene(entry,changed))
