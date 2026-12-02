import sys
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from source_copy_publish import index_rows,main


class PublicationSafetyTests(unittest.TestCase):
    def test_profiles_are_distinct_but_duplicates_rejected(self):
        row=dict(design='iir8',backend='flaxc',profile='preset',status='PENDING')
        self.assertEqual(len(index_rows([row,dict(row,profile='direct-fields')])),2)
        with self.assertRaisesRegex(ValueError,'Duplicate source profile'):index_rows([row,row])

    def test_unqualified_primary_numbers_cannot_leak_into_csv(self):
        row=dict(design='iir8',backend='flaxc',profile='direct-fields',status='PHYSICAL_FAILED',area_mm2=1.)
        with self.assertRaisesRegex(ValueError,'Unqualified row'):index_rows([row])

    def test_changed_selection_snapshot_not_published(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);collection=root/'collection';collection.mkdir();output=root/'published'
            row=dict(design='iir8',backend='flaxc',profile='preset',status='PENDING')
            (collection/'results.json').write_text(json.dumps({'rows':[row],'status_sha256':hashlib.sha256(b'original').hexdigest()}))
            (collection/'status-snapshot.json').write_text('{"changed":true}')
            with patch.object(sys,'argv',['publish',str(collection),'--output',str(output)]):
                with self.assertRaisesRegex(ValueError,'Selection snapshot'):main()
            self.assertFalse((output/'results.json').exists())
