import sys,subprocess,tempfile,unittest,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import film_pipeline
class LaunchSafetyTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"),"git unavailable")
    def test_tracked_revision_rejects_dirty_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            def git(*args):
                subprocess.run(["git","-C",str(root),*args],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            git("init");git("config","user.email","fixture@example.invalid");git("config","user.name","Fixture")
            code=root/"code.py";code.write_text("pass\n");git("add","code.py");git("commit","-m","fixture")
            revision=film_pipeline.tracked_revision(root)
            self.assertEqual(len(revision),40)
            (root/"local-config.json").write_text("{}")
            self.assertEqual(film_pipeline.tracked_revision(root),revision)
            code.write_text("changed\n")
            with self.assertRaisesRegex(ValueError,"Tracked checkout"):
                film_pipeline.tracked_revision(root)
    def test_commission_probe_exposed(self):
        script=Path(__file__).resolve().parents[1]/"tools"/"commission_film.py"
        result=subprocess.check_output([sys.executable,str(script),"--help"],text=True)
        self.assertIn("--render-probe-only",result)
