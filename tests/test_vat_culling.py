import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import vat_fixture
class CullingComparisonTests(unittest.TestCase):
    def test_reduction_uses_rendered_primitives(self):
        baseline={"instances":1536,"rendered_primitives":3072,"draw_calls":1}
        partition={"instances":1536,"rendered_primitives":2048,"draw_calls":6}
        result=vat_fixture.culling_comparison(partition,baseline)
        self.assertAlmostEqual(result["reduction_fraction"],1/3)
        self.assertEqual(result["partitioned_draw_calls"],6)
        with self.assertRaises(ValueError):vat_fixture.culling_comparison(baseline,baseline)
        with self.assertRaises(ValueError):vat_fixture.culling_comparison({**partition,"instances":1024},baseline)
        with self.assertRaises(ValueError):vat_fixture.culling_comparison({**partition,"rendered_primitives":0},baseline)
