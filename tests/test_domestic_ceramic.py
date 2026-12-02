"""Check the actual committed ceramic geometry; no renderer or network required."""
import collections,json,math,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"engine/art/domestic/ceramic_jar"
class DomesticCeramicTests(unittest.TestCase):
    def test_committed_geometry(self):
        record=json.loads((ROOT/"candidate.json").read_text())
        self.assertFalse(record["historical_approved"])
        self.assertFalse(record["visual_approved"])
        for lod in record["lods"]:
            v=[];f=[]
            for row in (ROOT/("jar_lod%d.obj"%lod["lod"])).read_text().splitlines():
                if row.startswith("v "):v.append(tuple(map(float,row.split()[1:])))
                elif row.startswith("f "):f.append(tuple(int(x)-1 for x in row.split()[1:]))
            self.assertEqual(len(v),lod["vertices"])
            self.assertEqual(len(f),lod["triangles"])
            self.assertEqual(min(p[1] for p in v),0)
            self.assertAlmostEqual(max(p[1] for p in v),.110,places=7)
            self.assertLessEqual(max(math.hypot(p[0],p[2]) for p in v),.069)
            edges=collections.Counter();direction=collections.Counter()
            volume=0
            for a,b,c in f:
                self.assertEqual(len({a,b,c}),3)
                self.assertTrue(all(0<=i<len(v) for i in (a,b,c)))
                for i,j in ((a,b),(b,c),(c,a)):
                    k=tuple(sorted((i,j)));edges[k]+=1;direction[k]+=1 if i<j else -1
                x,y,z=v[a],v[b],v[c]
                cross=(y[1]*z[2]-y[2]*z[1],y[2]*z[0]-y[0]*z[2],y[0]*z[1]-y[1]*z[0])
                volume+=sum(a*b for a,b in zip(x,cross))/6
            self.assertTrue(all(n==2 for n in edges.values()))
            self.assertTrue(all(n==0 for n in direction.values()))
            self.assertGreater(volume,0)
            self.assertAlmostEqual(volume,lod["volume_m3"],places=8)
            self.assertEqual(len(v)-len(edges)+len(f),2)
            # Rim has a true open cavity, not a top disk.
            top=[math.hypot(x,z) for x,y,z in v if abs(y-.110)<1e-7]
            self.assertGreater(min(top),.05)
        self.assertEqual([x["triangles"] for x in record["lods"]],[3328,1664,832])
