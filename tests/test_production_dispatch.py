import datetime,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import gpu_ownership as g,production_dispatch as d
class ProductionDispatchTests(unittest.TestCase):
    def test_nested_lock_and_foreign_lock(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(Path,"home",return_value=Path(folder)):
            path=Path(folder)/".historic-battles-anubis.lock"
            path.write_text("foreign")
            with self.assertRaises(FileExistsError):g.acquire()
            self.assertEqual(path.read_text(),"foreign")
            path.unlink()
            a=g.acquire();b=g.acquire()
            try:
                g.release(b)
                self.assertTrue(path.exists())
            finally:g.release(a)
            self.assertFalse(path.exists())
    def test_mountain_time_gate(self):
        zone=ZoneInfo("America/Denver")
        for hour in (7,12,18):
            with self.assertRaises(ValueError):d.require_start(datetime.datetime(2026,12,1,hour,tzinfo=zone))
        for hour in (0,6,19,23):d.require_start(datetime.datetime(2026,12,1,hour,tzinfo=zone))

    def test_explicit_editorial_daytime_authorization(self):
        now=datetime.datetime(2026,12,2,12,tzinfo=ZoneInfo("America/Denver"))
        d.require_start(now,editorial_daytime_approved=True)
        for value in (False,None,1,"yes"):
            with self.assertRaises(ValueError):d.require_start(now,editorial_daytime_approved=value)
        with self.assertRaises(ValueError):d.require_start(now)

    def test_replaced_lock_not_deleted(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(Path,"home",return_value=Path(folder)):
            path=Path(folder)/".historic-battles-anubis.lock"
            token=g.acquire()
            replacement=Path(folder)/"foreign"
            replacement.write_text("foreign")
            replacement.replace(path)
            try:
                with self.assertRaises(RuntimeError):g.release(token)
                self.assertEqual(path.read_text(),"foreign")
            finally:
                # Simulate an operator resolving the lost lease; never do this in production.
                g._owner=None;g._depth=0;g._path=None;g._identity=None

    def test_exact_revision(self):
        sha="a"*40
        d.check_revision(sha,sha)
        for wrong in ("main","a"*7,"b"*40,None):
            with self.assertRaises(ValueError):d.check_revision(sha,wrong)

    def test_sealed_scratch_requirement(self):
        rows=[{"frames":180}]
        needed=max(2*1024**3,(180+d.render_finish.WARMUP)*3840*2160*4)+1024**3
        self.assertEqual(d.require_scratch(needed,rows),needed)
        with self.assertRaises(ValueError):d.require_scratch(needed-1,rows)
