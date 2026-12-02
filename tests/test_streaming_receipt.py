import sys,unittest,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import archaeology_night as art
class StreamingReceiptTests(unittest.TestCase):
    def test_streaming_digest(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test";data=b"historic"*300000;p.write_bytes(data)
            self.assertEqual(art.digest(p),hashlib.sha256(data).hexdigest())
