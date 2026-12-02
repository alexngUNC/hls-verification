import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]/'flow'
sys.path.insert(0,str(ROOT))
from power import parse_power
from verify import fixtures
spec=importlib.util.spec_from_file_location('prerequisites',ROOT/'common/scripts/check_prerequisites.py')
gate=importlib.util.module_from_spec(spec);spec.loader.exec_module(gate)
from execution import sha, checked_tool_log, verified_feedback_handoff


class FlowTests(unittest.TestCase):

    def test_candidate_resume_rejects_changed_sdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);out=run/'out';out.mkdir()
            (run/'configuration.json').write_text('{"top":"Top","feedback_policy":"explicit-cuts"}')
            names=['feedback-handoff-instances.tsv','feedback-handoff-stages.tsv','Top_syn.v','Top_syn.sdf','Top_syn.sdc']
            for name in names:(out/name).write_text('frozen')
            receipt={'status':'PASS','scope':'SYNTHESIS_HANDOFF_NAME_TYPE_AND_EXPORT_STABILITY_ONLY',
                     'hashes':{name:sha(out/name) for name in names}}
            (out/'feedback-handoff.json').write_text(json.dumps(receipt))
            verified_feedback_handoff(run)
            (out/'Top_syn.sdf').write_text('changed')
            with self.assertRaisesRegex(ValueError,'artifact changed'):
                verified_feedback_handoff(run)



    def test_added_circuits_boundary_oracles_and_reject_wrong_results(self):
        registry=json.loads((ROOT/'designs.json').read_text())
        cases={
            'quadratic':[{'x':0,'expected':7},{'x':255,'expected':65797}],
            'gcd8':[{'command':0,'expected':0},{'command':255<<8,'expected':255},
                    {'command':(128<<8)|255,'expected':1},{'command':(240<<8)|180,'expected':60}],
            'accumulator8':[{'command':(1<<16)|255,'expected':255},
                            {'command':(2<<16)|1,'expected':0},
                            {'command':(2<<16)|255,'expected':255},
                            {'command':3<<16,'expected':255},{'command':0,'expected':0}],
            'pingpong':[{'command':0,'expected':1},{'command':255,'expected':0}],
        }
        for name,rows in cases.items():
            with self.subTest(circuit=name):
                self.assertEqual([v[1] for v in fixtures(registry[name],rows)],
                                 [r['expected'] for r in rows])
                bad=[dict(r) for r in rows];bad[-1]['expected']+=1
                with self.assertRaisesRegex(ValueError,'independently recomputed'):
                    fixtures(registry[name],bad)
        for name in ('quadratic','gcd8','accumulator8','pingpong','count10b'):
            design=registry[name]
            rows=json.loads((ROOT.parent/design['vectors']).read_text())
            self.assertEqual(len(fixtures(design,rows)),len(rows))
        self.assertTrue(registry['accumulator8']['stateful'])
        self.assertTrue(registry['count10b']['stateful'])

    def test_cubic_independent_oracle_and_width(self):
        design=json.loads((ROOT/'designs.json').read_text())['cubic']
        row={'x':255,'a':255,'b':255,'c':255,'d':255,'expected':4244897280}
        result=fixtures(design,[row]);self.assertEqual(result[0][1],4244897280)
        with self.assertRaisesRegex(ValueError,'independently recomputed'):
            fixtures(design,[dict(row,expected=0)])

    def test_unsigned_alu_boundary(self):
        design=json.loads((ROOT/'designs.json').read_text())['alu8']
        command=(1<<16)|(128<<8)
        self.assertEqual(fixtures(design,[{'command':command,'expected':128}])[0][1],128)

    def test_sensor_boundaries_and_state_history(self):
        registry=json.loads((ROOT/'designs.json').read_text())
        self.assertEqual(fixtures(registry['threshold8'],[{'x':128,'t':128,'expected':0},{'x':129,'t':128,'expected':385}]),[(32896,0),(32897,385)])
        rows=[{'command':511,'expected':255},{'command':767,'expected':255},{'command':512,'expected':127},{'command':768,'expected':127},{'command':0,'expected':0}]
        self.assertEqual([r[1] for r in fixtures(registry['iir8'],rows)],[255,255,127,127,0])
        with self.assertRaisesRegex(ValueError,'independently recomputed'):
            fixtures(registry['iir8'],[{'command':511,'expected':255},{'command':767,'expected':127}])

    def test_tree_leaf_regions_cover_all_fixture_cases(self):
        registry=json.loads((ROOT/'designs.json').read_text());design=registry['decision_tree8']
        rows=json.loads((ROOT.parent/design['vectors']).read_text())
        results=fixtures(design,rows)
        self.assertEqual(set(r[1] for r in results),set(range(1,9)))

    def test_native_lease_survives_missing_parent(self):
        import os
        from execution import process_identity, assert_no_native_job
        with tempfile.TemporaryDirectory() as tmp:
            lease=Path(tmp)/'lease.json'
            lease.write_text(json.dumps({'pid':os.getpid(),'process_start_ticks':process_identity(os.getpid())}))
            with self.assertRaisesRegex(ValueError,'still alive'):
                assert_no_native_job(lease)
            lease.write_text(json.dumps({'pid':os.getpid(),'process_start_ticks':'not-this-process-start'}))
            assert_no_native_job(lease)

    def test_diagnostics_cannot_qualify_measurement(self):
        from power import validate_evidence
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);path=run/'evidence.json';path.write_text(json.dumps({'diagnostic_only':True,'status':'PASS'}))
            with self.assertRaisesRegex(ValueError,'Diagnostic probes'):
                validate_evidence(path,run)

    def test_changed_input_rejects_cached_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);(run/'input').mkdir();(run/'verification/abstract').mkdir(parents=True)
            source=run/'input/Top.v';source.write_text('module Top; endmodule')
            (run/'configuration.json').write_text(json.dumps({'top':'Top'}))
            (run/'vectors.json').write_text('[{}]')
            evidence={'status':'PASS','stage':'abstract','transactions':1,'actual':[1],'expected':[1],
                      'physical_input_sha256':sha(source),'hashes':{str(source):sha(source)}}
            (run/'verification/abstract/evidence.json').write_text(json.dumps(evidence))
            self.assertEqual(gate.check(run),'HLS_STRUCTURAL_PREREQUISITE_PASS')
            source.write_text('module Changed; endmodule')
            with self.assertRaisesRegex(ValueError,'does not match'):
                gate.check(run)

    def test_script_echo_is_not_a_failure_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            log=Path(tmp)/'tool.log'
            log.write_text('@file(entry.tcl) if {[catch ...]} {puts stderr "HLS_STAGE_FAILED: $detail"}\nHLS_STAGE_COMPLETED_FOR_REQUESTED_PURPOSE\n')
            self.assertEqual(checked_tool_log(log),[])
            log.write_text('Normal exit.\n')
            with self.assertRaisesRegex(ValueError,'completion marker'):
                checked_tool_log(log)
            log.write_text('HLS_STAGE_FAILED: real error\n')
            with self.assertRaisesRegex(ValueError,'Native stage failed.*real error'):
                checked_tool_log(log)

    def test_recovered_completion_keeps_exit_unknown_and_rejects_changes(self):
        from recover_completion import validate_recovery
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);(run/'out').mkdir()
            log=run/'innovus-console.log';log.write_text('HLS_STAGE_COMPLETED_FOR_REQUESTED_PURPOSE\n')
            audit=run/'out/electrical.json';audit.write_text(json.dumps({'accepted_for_requested_purpose':True}))
            record={'status':'COMPLETED_ARTIFACTS_RECOVERED_EXIT_STATUS_UNAVAILABLE','native_exit_code':None,
                    'hashes':{str(log):sha(log),str(audit):sha(audit)}}
            path=run/'innovus-completion-recovery.json';path.write_text(json.dumps(record))
            self.assertIsNone(validate_recovery(run)['native_exit_code'])
            record['native_exit_code']=0;path.write_text(json.dumps(record))
            with self.assertRaisesRegex(ValueError,'Invalid recovery scope'):validate_recovery(run)
            record['native_exit_code']=None;path.write_text(json.dumps(record))
            audit.write_text(json.dumps({'accepted_for_requested_purpose':False}))
            with self.assertRaisesRegex(ValueError,'artifact changed'):validate_recovery(run)

    def test_effective_power_activity_is_not_just_import_coverage(self):
        from power import effective_activity
        text='Activity annotation summary:\nTotal Nets : 10/10 = 100%\nEnded Processing Signal Activity'
        self.assertEqual(effective_activity(text)['effective_activity_percent'],100)
        with self.assertRaisesRegex(ValueError,'did not use activity'):
            effective_activity(text.replace('10/10 = 100','0/10 = 0'))

    def test_nested_retry_uses_requested_utilization_in_tcl(self):
        import shutil, subprocess
        from retry_routing import entry_with_utilization
        if not shutil.which('tclsh'):self.skipTest('Tcl unavailable')
        inherited='set ::env(HLS_UTILIZATION) 0.5\nset ::env(HLS_UTILIZATION) 0.7\nputs $::env(HLS_UTILIZATION)\n'
        script=entry_with_utilization(inherited,.5)
        result=subprocess.run(['tclsh'],input=script,text=True,capture_output=True,check=True)
        self.assertEqual(result.stdout.strip(),'0.5')

    def test_executed_floorplan_must_match_recorded_configuration(self):
        from execution import verified_utilization
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp);(run/'configuration.json').write_text(json.dumps({'initial_utilization':.5}))
            log=run/'innovus.log';log.write_text('<CMD> floorPlan -site CoreSite_T5 -r 1.0 0.7 15 15 15 15\n')
            with self.assertRaisesRegex(ValueError,'Innovus used 0.7'):verified_utilization(run)
            log.write_text('<CMD> floorPlan -site CoreSite_T5 -r 1.0 0.5 15 15 15 15\n')
            self.assertEqual(verified_utilization(run),.5)

    def test_dot_frames_pack_four_pairs_and_require_exact_oracle(self):
        design=json.loads((ROOT/'designs.json').read_text())['dot4_stream']
        row={'a':[1,2,3,4],'b':[5,6,7,8],'expected':70}
        packed,expected=fixtures(design,[row])[0]
        self.assertEqual(packed,int.from_bytes(bytes([1,5,2,6,3,7,4,8]),'little'))
        self.assertEqual(expected,70)
        with self.assertRaisesRegex(ValueError,'independently recomputed'):
            fixtures(design,[dict(row,expected=71)])
        with self.assertRaisesRegex(ValueError,'four operand pairs'):
            fixtures(design,[dict(row,a=[1,2,3])])
        maximum={'a':[255]*4,'b':[255]*4,'expected':260100}
        self.assertEqual(fixtures(design,[maximum])[0][1],260100)

    def test_power_units_and_window_energy(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/'power.rpt';console=Path(tmp)/'console.log'
            report.write_text('Power Units = 1mW\nTotal Internal Power: 1\nTotal Switching Power: 2\nTotal Leakage Power: 3\nTotal Power: 6\n')
            console.write_text('Total annotation coverage for all files of type VCD: 100/100 = 100%')
            result=parse_power(report,console,{'activity_window_ns':[100,1000100],'activity_transactions':10})
            self.assertAlmostEqual(result['total_w'],0.006)
            self.assertAlmostEqual(result['modeled_energy_j_per_operation'],6e-7)
            console.write_text('Total annotation coverage for all files of type VCD: 99/100 = 99%')
            with self.assertRaisesRegex(ValueError,'every reported design net'):
                parse_power(report,console,{'activity_window_ns':[100,1000100],'activity_transactions':10})


if __name__=='__main__':unittest.main()
