import sys,unittest
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from blender_panel_pattern import build_panel_pattern

def body():
    # Synthetic survey only: topology tests, not historical or fit evidence.
    return np.asarray([(0.20*np.cos(a),0.12*np.sin(a),z)
        for z in np.linspace(.50,1.68,100)
        for a in np.linspace(0,2*np.pi,96,endpoint=False)])

class PanelPatternTests(unittest.TestCase):
    def test_open_neck_armholes_and_hem(self):
        v,f,uv,pins,r=build_panel_pattern(body())
        counts=Counter(tuple(sorted((a,b))) for q in f for a,b in zip(q,q[1:]+q[:1]))
        self.assertLessEqual(max(counts.values()),2)
        graph=defaultdict(set)
        for (a,b),count in counts.items():
            if count==1:graph[a].add(b);graph[b].add(a)
        self.assertTrue(all(len(n)==2 for n in graph.values()))
        seen=set();loops=0
        for a in graph:
            if a in seen:continue
            loops+=1;todo=[a]
            while todo:
                b=todo.pop()
                if b in seen:continue
                seen.add(b);todo.extend(graph[b]-seen)
        self.assertEqual(loops,4)
        self.assertEqual(len(v),len(uv))
        self.assertTrue(set(pins).isdisjoint(graph))
        self.assertFalse(r["historical_approved"])
    def test_neckline_is_lower_at_center_front(self):
        v,_,_,_,_=build_panel_pattern(body())
        front_top=v[48*33:49*33]
        self.assertLess(front_top[16][2],front_top[0][2]-.07)
    def test_invalid_survey(self):
        with self.assertRaises(ValueError):build_panel_pattern(np.zeros((10,3)))
if __name__=="__main__":unittest.main()
