import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow'))
from timing import StageTimings, prior_seconds
from test_demo import cli


class TimingTests(unittest.TestCase):
    def test_cached_validation_time_is_not_the_previous_tool_runtime(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);old=root/'tool.execution.json'
            old.write_text('{"elapsed_wall_seconds":120.5}')
            recorder=StageTimings(root/'invocation.json')
            with patch('timing.time.perf_counter',side_effect=[10,10.25]):
                with recorder.stage('synthesis',reused=True,execution_record=old):pass
            row=json.loads(recorder.file.read_text())['stages'][0]
            self.assertEqual(row['status'],'REUSED')
            self.assertEqual(row['elapsed_wall_seconds'],.25)
            self.assertEqual(row['prior_tool_wall_seconds'],120.5)

    def test_failure_keeps_elapsed_time_without_claiming_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            recorder=StageTimings(Path(tmp)/'invocation.json')
            with patch('timing.time.perf_counter',side_effect=[10,12.5]):
                with self.assertRaisesRegex(ValueError,'tool failed'):
                    with recorder.stage('apr'):
                        active=json.loads(recorder.file.read_text())['stages'][0]
                        self.assertEqual(active['status'],'RUNNING')
                        self.assertIsNone(active['elapsed_wall_seconds'])
                        raise ValueError('tool failed')
            row=json.loads(recorder.file.read_text())['stages'][0]
            self.assertEqual(row['status'],'FAILED')
            self.assertEqual(row['elapsed_wall_seconds'],2.5)

    def test_missing_or_invalid_original_time_is_unknown_not_zero(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'old.json'
            self.assertIsNone(prior_seconds(file))
            for data in ('broken','{}','{"elapsed_wall_seconds":-1}',
                         '{"elapsed_wall_seconds":NaN}','{"elapsed_wall_seconds":true}',
                         json.dumps({'elapsed_wall_seconds':10**400})):
                file.write_text(data)
                self.assertIsNone(prior_seconds(file))
            file.write_text('{"elapsed_wall_seconds":0}')
            self.assertEqual(prior_seconds(file),0)

    def test_invocation_files_cannot_be_replaced_by_a_resume(self):
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/'invocation.json';file.write_text('saved history')
            with self.assertRaises(FileExistsError):StageTimings(file)
            self.assertEqual(file.read_text(),'saved history')

    def test_summary_keeps_separate_invocations_and_plain_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            batch=Path(tmp);run=batch/'example/flaxc';run.mkdir(parents=True)
            row=cli.summarize(run,'flaxc',1)
            row['timing']={'elapsed_wall_seconds':.5,'stages':[
                {'label':'Source / netlist generation','status':'FAILED','elapsed_wall_seconds':.5,
                 'prior_tool_wall_seconds':None},
                {'label':'Structural verification','status':'NOT RUN','elapsed_wall_seconds':None,
                 'prior_tool_wall_seconds':None}]}
            summary={'design':'example','through':'verify','timing_model':'clamped','status':'FAIL',
                     'results':[row],'timing':{'invocation_id':'first','elapsed_wall_seconds':1.25,
                     'setup_wall_seconds':.1,'report_checks_wall_seconds':None,'cpu_limit':1}}
            cli.write_summary(batch,summary)
            original=(batch/'invocations/first.json').read_bytes()
            summary['timing']=dict(summary['timing'],invocation_id='second',elapsed_wall_seconds=.3)
            cli.write_summary(batch,summary)
            self.assertEqual((batch/'invocations/first.json').read_bytes(),original)
            self.assertTrue((batch/'invocations/second.json').exists())
            self.assertEqual(json.loads((batch/'summary.json').read_text())['timing']['invocation_id'],'second')
            report=(batch/'SUMMARY.md').read_text()
            self.assertIn('NOT RUN | - | -',report)
            self.assertIn('Earlier tool run',report)
            self.assertNotIn('\x1b[',report)


if __name__=='__main__':unittest.main()
