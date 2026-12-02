import sys,unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from blender_panel_pattern import build_panel_pattern
from panel_render_charts import render_charts

def sample():
    body=np.asarray([(0.20*np.cos(a),0.12*np.sin(a),z)
        for z in np.linspace(.50,1.68,100)
        for a in np.linspace(0,2*np.pi,96,endpoint=False)])
    v,f,uv,_,_=build_panel_pattern(body)
    tri=np.asarray([t for a,b,c,d in f for t in ((a,b,c),(a,c,d))],dtype=np.uint32)
    return np.asarray(v),tri,np.asarray(uv)

class RenderChartTests(unittest.TestCase):
    def test_no_collapsed_uvs_no_changed_physical_triangles(self):
        v,tri,uv=sample()
        old_a=uv[tri[:,1]]-uv[tri[:,0]];old_b=uv[tri[:,2]]-uv[tri[:,0]]
        self.assertGreater(np.sum(np.abs(old_a[:,0]*old_b[:,1]-old_a[:,1]*old_b[:,0])<1e-10),0)
        physical,faces,coords,report=render_charts(tri,len(v))
        self.assertEqual(report["render_vertices"],3714)
        self.assertEqual(report["degenerate_uv_triangles"],0)
        self.assertGreater(report["minimum_uv_double_area"],1e-7)
        self.assertTrue(np.array_equal(physical[faces],tri))
        for frame in (0,1,144):
            moved=v+np.sin(v*9+frame)*.005
            self.assertTrue(np.array_equal(moved[physical][faces],moved[tri]))
    def test_wrong_topology_rejected(self):
        v,tri,_=sample()
        with self.assertRaises(ValueError):render_charts(tri[:-1],len(v))
        tri[0,0]=3554
        with self.assertRaises(ValueError):render_charts(tri,len(v))
if __name__=="__main__":unittest.main()
