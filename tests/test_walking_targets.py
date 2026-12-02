import sys,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from walking_targets import Gait,targets,audit_contact
class WalkingTargets(unittest.TestCase):
    def test_cycle_and_stationary_stance(self):
        g=Gait()
        for i in range(241):
            t=i*g.cycle_seconds/240
            a,b=targets(t,g),targets(t+g.cycle_seconds,g)
            self.assertTrue(any(v["stance"] for v in a["feet"].values()))
            for s in ("L","R"):
                self.assertLess(math.dist(a["feet"][s]["root_relative_m"],b["feet"][s]["root_relative_m"]),1e-8)
                self.assertGreaterEqual(a["feet"][s]["world_m"][2],0.)
        for side in ("L","R"):
            a=targets(.15,g)["feet"][side]
            b=targets(.20,g)["feet"][side]
            if a["stance"] and b["stance"]:self.assertEqual(a["world_m"],b["world_m"])
    def test_audit_detects_sliding_and_penetration(self):
        g=Gait()
        samples=[]
        for i in range(73):
            t=i/60
            row=targets(t,g)
            samples.append({"time_s":t,"sole_m":{s:v["world_m"] for s,v in row["feet"].items()}})
        self.assertTrue(audit_contact(samples,g)["pass"])
        for row in samples:
            t=row["time_s"];p=row["sole_m"]["L"];row["sole_m"]["L"]=(p[0],p[1]+.05*t,-.02)
        self.assertFalse(audit_contact(samples,g)["pass"])
if __name__=="__main__":unittest.main()
