import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('demo_cli',ROOT/'scripts/cli.py')
cli=importlib.util.module_from_spec(spec);spec.loader.exec_module(cli)


class DemoTests(unittest.TestCase):
    def test_private_environment_is_ignored(self):
        result=subprocess.run(['git','check-ignore','configs/local.env'],cwd=ROOT,text=True,capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.strip(),'configs/local.env')

    def test_registry_is_self_contained_and_index_matches(self):
        data=cli.registry()
        self.assertEqual(data,json.loads((ROOT/'flow/designs.json').read_text()))
        self.assertEqual(len(data),11)
        for name,d in data.items():
            for key in ('balsa_source','flaxc_source','vectors'):
                file=ROOT/d[key]
                self.assertTrue(file.is_file(),(name,key))
                self.assertTrue(file.resolve().is_relative_to(ROOT/'designs'))

    def test_compile_only_cannot_be_reported_as_functional_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)/'design/flaxc';run.mkdir(parents=True)
            (run/'configuration.json').write_text('{}')
            result=cli.summarize(run,'flaxc',1)
            self.assertTrue(result['source_generated'])
            self.assertEqual(result['structural'],'NOT RUN')
            self.assertEqual(result['native_physical'],'NOT RUN')
            self.assertEqual(result['power'],'NOT RUN')

    def test_structural_pass_does_not_imply_routed_or_physical_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)/'design/flaxc';p=run/'verification/abstract';p.mkdir(parents=True)
            (p/'evidence.json').write_text('{"status":"PASS","transactions":3}')
            result=cli.summarize(run,'flaxc',0)
            self.assertEqual(result['structural'],'PASS')
            self.assertEqual(result['routed'],dict.fromkeys(['typical','slow','fast'],'NOT RUN'))
            cli.write_summary(Path(tmp),{'design':'example','through':'verify','timing_model':'clamped','status':'PASS: STRUCTURAL VERIFICATION','results':[result]})
            self.assertIn('NOT RUN is not a pass',(Path(tmp)/'SUMMARY.md').read_text())

    def test_flow_selection_rejects_ambiguous_all(self):
        self.assertEqual(cli.flows(['all']),list(cli.BACKENDS))
        with self.assertRaises(ValueError):cli.flows(['all','flaxc'])

    def test_doctor_fails_when_tools_are_missing(self):
        pins=json.loads((ROOT/'toolchains.lock.json').read_text())
        with patch.object(cli,'git_pin',side_effect=lambda p:pins[p.name]['commit']),patch.object(cli.shutil,'which',return_value=None):
            checks=cli.requirements(['balsa-bundled-data'],'verify','count10b')
        self.assertFalse(all(c['ok'] for c in checks))
        self.assertTrue(any(c['name']=='xrun' and not c['ok'] for c in checks))

    def test_cpu_limit_enforced_before_any_tool_job(self):
        result=subprocess.run(['bash',str(ROOT/'scripts/demo'),'count10b','--cpus','5'],text=True,capture_output=True)
        self.assertEqual(result.returncode,2)
        self.assertIn('invalid choice',result.stderr)


if __name__=='__main__':unittest.main()
