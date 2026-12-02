import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from source_copy_study import groups


class SourceGroupingTests(unittest.TestCase):
    def case(self,**change):
        return dict(dict(run_id='r',design='iir8',profile='preset',source_override=None,
                         activity_vectors='fixture',warmup=2,backend='flaxc'),**change)

    def test_preset_flows_share_one_run_group(self):
        self.assertEqual(len(groups([self.case(),self.case(backend='balsa-dual-rail')])),1)

    def test_different_sources_cannot_share_a_run_id(self):
        with self.assertRaisesRegex(ValueError,'Inconsistent group'):
            groups([self.case(),self.case(backend='balsa-dual-rail',source_override='other.flx')])

    def test_duplicate_backend_cannot_silently_overwrite_a_case(self):
        with self.assertRaisesRegex(ValueError,'Duplicate backend'):groups([self.case(),self.case()])
