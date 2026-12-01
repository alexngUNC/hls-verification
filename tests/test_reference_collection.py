import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow'))
from execution import sha
from reference_collect import collect


class ReferenceCollectionTests(unittest.TestCase):
    def test_failed_row_cannot_publish_stale_area_or_power(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/'plan.json';plan.write_text('{"designs":[],"policies":{}}')
            study=root/'study';study.mkdir()
            (study/'status.json').write_text(json.dumps({'plan_sha256':sha(plan),'frozen_inputs':{'x':'same'},
              'cases':[{'design':'example','backend':'flaxc','status':'POWER_WORKLOAD_FAILED',
                        'utilization':.5,'area_mm2':999,'power_uw':888,'issue':'unknown measured input'}]}))
            lib=root/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'
            lib.parent.mkdir(parents=True);lib.write_text('test model')
            with patch.dict(os.environ,FLX_PDK=str(root)),patch('reference_collect.freeze',return_value={'x':'same'}),patch('reference_collect.libraries',return_value=[({}, {})]):
                row=collect(plan,study)['rows'][0]
            self.assertEqual(row['status'],'POWER_WORKLOAD_FAILED')
            self.assertNotIn('power_uw',row);self.assertNotIn('area_mm2',row)

    def test_changed_inputs_rejected_before_library_or_native_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/'plan.json';plan.write_text('{"designs":[]}')
            (root/'status.json').write_text(json.dumps({'plan_sha256':sha(plan),'frozen_inputs':{'x':'old'}}))
            with patch('reference_collect.freeze',return_value={'x':'changed'}),self.assertRaisesRegex(ValueError,'inputs changed'):
                collect(plan,root)


if __name__=='__main__':unittest.main()
