import sys,tempfile,unittest,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_pipeline
class StageLoggingTests(unittest.TestCase):
    def test_preserves_stdout_stderr_and_exit(self):
        with tempfile.TemporaryDirectory() as t:
            log=Path(t)/"logs"/"stage.log"
            film_pipeline.logged_command([sys.executable,"-c","print('ready')"],log)
            with self.assertRaises(subprocess.CalledProcessError):
                film_pipeline.logged_command([sys.executable,"-c","import sys; print('broken',file=sys.stderr); sys.exit(7)"],log)
            data=log.read_text()
            self.assertIn("ready",data);self.assertIn("broken",data)
            self.assertIn("EXIT 0",data);self.assertIn("EXIT 7",data)
