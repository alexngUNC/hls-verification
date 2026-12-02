import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from source_copy_publish import index_rows


class PublicationSafetyTests(unittest.TestCase):
    def test_profiles_are_distinct_but_duplicates_rejected(self):
        row=dict(design='iir8',backend='flaxc',profile='preset',status='PENDING')
        self.assertEqual(len(index_rows([row,dict(row,profile='direct-fields')])),2)
        with self.assertRaisesRegex(ValueError,'Duplicate source profile'):index_rows([row,row])

    def test_unqualified_primary_numbers_cannot_leak_into_csv(self):
        row=dict(design='iir8',backend='flaxc',profile='direct-fields',status='PHYSICAL_FAILED',area_mm2=1.)
        with self.assertRaisesRegex(ValueError,'Unqualified row'):index_rows([row])
