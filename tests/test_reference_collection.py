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
from reference_collect import collect, verify_prepared_files, rejection_details


class ReferenceCollectionTests(unittest.TestCase):
    def test_native_geometry_failure_remains_visible_despite_passing_electrical(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'out').mkdir()
            evidence={'status':'PRECHECK_FAIL','geometry':{'drc_passed':False,'connectivity_passed':True},
                      'corners':[{'corner':c,'electrical_limits_passed':True} for c in ('typical','slow','fast')]}
            (root/'out/electrical.json').write_text(json.dumps(evidence))
            result=rejection_details(root)
            self.assertEqual(result['native_rejection_summary'],'Native rejected checks: drc_passed')
            self.assertTrue(result['native_rejection']['checks']['slow_electrical_limits_passed'])
            self.assertNotIn('area_mm2',result);self.assertNotIn('power_uw',result)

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


    def test_unrecorded_input_edit_or_target_repair_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);p=root/'input.v';p.write_text('compiled immutable source')
            config={'hashes':{'input.v':sha(p)},'instance_specific_repair_lists':[]}
            verify_prepared_files(root,config)
            config['instance_specific_repair_lists']=['net-specific repair']
            with self.assertRaisesRegex(ValueError,'target repair'):
                verify_prepared_files(root,config)
            config['instance_specific_repair_lists']=[];p.write_text('unrecorded edit')
            with self.assertRaisesRegex(ValueError,'Prepared input changed'):
                verify_prepared_files(root,config)



    def test_live_collection_hashes_the_snapshot_it_actually_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/'plan.json';plan.write_text('{"designs":[],"policies":{}}')
            state={'plan_sha256':sha(plan),'frozen_inputs':{},'cases':[]}
            status=root/'status.json';status.write_text(json.dumps(state)+'\n')
            before=status.read_text();expected=sha(status)
            lib=root/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'
            lib.parent.mkdir(parents=True);lib.write_text('test model')
            def advance(_):
                status.write_text(json.dumps(dict(state,updated_at='later snapshot')))
                return [({}, {})]
            with patch.dict(os.environ,FLX_PDK=str(root)),patch('reference_collect.freeze',return_value={}),patch('reference_collect.libraries',side_effect=advance):
                result=collect(plan,root)
            self.assertEqual(result['status_sha256'],expected)
            self.assertNotEqual(result['status_sha256'],sha(status))
            self.assertEqual(result['_status_snapshot_text'],before)



if __name__=='__main__':unittest.main()
