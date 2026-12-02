import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from completion_cost_report import partition


class AreaPartitionTests(unittest.TestCase):
    def inventory(self):
        return [dict(instance=n,cell=c,area_um2='100') for n,c in [('wc','AND2'),('join/g','AOI21'),('FLX_MINLOAD_import_0','INV'),('functional_inv','INV'),('filler','FILL')]]

    def test_only_owned_loads_are_classed_as_loads(self):
        result=partition(self.inventory(),{'wc'},{'join/g'},.0004)
        self.assertEqual(result['dedicated_loads']['cells'],1)
        self.assertEqual(result['other_active_cells']['cells'],1)

    def test_overlap_or_missing_instance_rejected(self):
        with self.assertRaisesRegex(ValueError,'overlap'):partition(self.inventory(),{'wc'},{'wc'},.0004)
        with self.assertRaisesRegex(ValueError,'missing'):partition(self.inventory(),{'unknown'},set(),.0004)

    def test_native_total_must_match_qualified_area(self):
        with self.assertRaisesRegex(ValueError,'qualified area'):partition(self.inventory(),{'wc'},{'join/g'},1.)
