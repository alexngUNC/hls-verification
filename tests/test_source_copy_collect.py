import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from execution import sha
from source_copy_collect import collect


class StudyBindingTests(unittest.TestCase):
    def run_case(self,change):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);plan=root/'plan.json';study=root/'study';study.mkdir()
            c={'run_id':'r','backend':'flaxc'}
            plan.write_text(json.dumps({'cases':[c]}))
            state={'plan_sha256':sha(plan),'frozen_inputs':{},'cases':[c]};change(state)
            (study/'status.json').write_text(json.dumps(state))
            with patch('source_copy_collect.freeze',return_value={}):collect(plan,study)

    def test_changed_frozen_sources_rejected_before_measurement(self):
        with self.assertRaisesRegex(ValueError,'Frozen inputs'):
            self.run_case(lambda state:state.update(frozen_inputs={'variant.flx':'changed'}))

    def test_duplicate_case_cannot_count_twice(self):
        with self.assertRaisesRegex(ValueError,'case inventory'):
            self.run_case(lambda state:state['cases'].append(dict(state['cases'][0])))
