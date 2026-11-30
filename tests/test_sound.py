import sys,tempfile,unittest,wave
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import sound_candidates as sound
class SoundTests(unittest.TestCase):
    def test_deterministic_wav(self):
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            sound.create(folder,"woodland-wind",308,2)
            path=folder/"woodland-wind.wav"
            before=sound.studio.digest(path)
            with wave.open(str(path),"rb") as f:
                self.assertEqual((f.getframerate(),f.getnframes(),f.getnchannels()),(48000,96000,1))
            sound.create(folder,"woodland-wind",308,2)
            self.assertEqual(before,sound.studio.digest(path))
