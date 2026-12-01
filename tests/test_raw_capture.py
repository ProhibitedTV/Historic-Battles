import struct,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import verify_raw_capture as raw
try:
    from PIL import Image
except ImportError:
    Image=None

@unittest.skipIf(Image is None,"Pillow required")
class RawCaptureTests(unittest.TestCase):
    def test_exact_and_failure(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);file=root/"test.hbrgba";frames=[]
            for i in range(3):
                im=Image.new("RGB",(8,4),(i*20,40,80));im.save(root/f"frame{i:08d}.png");frames.append(im.convert("RGBA").tobytes())
            data=struct.pack("<8sIIII",b"HBRGBA01",8,4,30,4)+b"".join(frames)
            file.write_bytes(data)
            with self.assertRaises(ValueError):raw.verify(file,root,3)
            Path(str(file)+".complete").write_text("3\n")
            self.assertTrue(raw.verify(file,root,3)["pixel_exact"])
            file.write_bytes(data[:-1])
            with self.assertRaises(ValueError):raw.verify(file,root,3)
            file.write_bytes(data[:-1]+bytes([data[-1]^1]))
            with self.assertRaises(ValueError):raw.verify(file,root,3)
