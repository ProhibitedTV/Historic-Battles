import hashlib, json, sys, tempfile, unittest
from pathlib import Path
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import cloth_motion_review as review

class NativeMotionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.cache = self.root / 'cache'; self.cache.mkdir()
        self.images = self.root / 'images'; self.images.mkdir()
        (self.cache / 'cloth.bin').write_bytes(b'fixture cache')
        digest = review.sha(self.cache / 'cloth.bin')
        self.meta = {'frames': 3, 'fps': 30, 'actor_sha256': 'actor', 'sources': {'wrap':'wrap'},
                     'binary_sha256': digest, 'actor_start_seconds': 1/30}
        (self.cache / 'cloth.json').write_text(json.dumps(self.meta))
        rows = []
        for i in range(3):
            im = Image.new('RGB', (1280,720), (20,20,20))
            ImageDraw.Draw(im).rectangle((300+i*4,100,800+i*4,650), fill=(180,160,130))
            path = self.images / f'frame-{i:04d}.png'; im.save(path)
            rows.append({'cache_index':i, 'path':path.name, 'sha256':review.sha(path)})
        self.receipt = {'continuous_motion':True, 'fps':30, 'actor_sha256':'actor', 'wrap_sha256':'wrap',
                        'cache_binary_sha256':digest, 'source_start_seconds':1/30, 'frames':rows}
        self.save()
    def save(self):
        (self.images / 'render.json').write_text(json.dumps(self.receipt))
    def tearDown(self):
        self.tmp.cleanup()
    def test_complete_native_sequence(self):
        self.assertEqual(review.verify(self.images,self.cache)['frames'],3)
    def test_missing_middle_frame(self):
        (self.images / 'frame-0001.png').unlink()
        with self.assertRaises(ValueError):review.verify(self.images,self.cache)
    def test_repeated_consecutive_frame_even_with_updated_receipt(self):
        p=self.images/'frame-0001.png';p.write_bytes((self.images/'frame-0000.png').read_bytes())
        self.receipt['frames'][1]['sha256']=review.sha(p);self.save()
        with self.assertRaises(ValueError):review.verify(self.images,self.cache)
    def test_source_clock_cannot_shift(self):
        self.receipt['source_start_seconds']=0;self.save()
        with self.assertRaises(ValueError):review.verify(self.images,self.cache)
    def test_rendered_binary_cannot_change(self):
        (self.cache/'cloth.bin').write_bytes(b'changed')
        with self.assertRaises(ValueError):review.verify(self.images,self.cache)
    def test_black_frame_cannot_pass_with_matching_hash(self):
        p=self.images/'frame-0001.png';Image.new('RGB',(1280,720)).save(p)
        self.receipt['frames'][1]['sha256']=review.sha(p);self.save()
        with self.assertRaises(ValueError):review.verify(self.images,self.cache)
