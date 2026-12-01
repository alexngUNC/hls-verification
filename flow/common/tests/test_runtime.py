from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest


@unittest.skipUnless(shutil.which('tclsh'), 'Tcl interpreter unavailable')
class RuntimeTests(unittest.TestCase):
    def run_runtime(self, directory, cpus):
        path = Path(__file__).resolve().parents[1] / 'runtime.tcl'
        env = dict(os.environ, FLX_PDK=directory, FLX_CPUS=cpus)
        script = 'if {[catch {source {' + str(path) + '}} detail]} {puts stderr $detail; exit 2}\nputs $FLX_CPUS\n'
        return subprocess.run(['tclsh'], input=script, text=True, cwd=directory,
                              capture_output=True, env=env)

    def test_valid_cpu_and_external_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.run_runtime(tmp, '1')
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((Path(tmp) / 'out').is_dir())

    def test_invalid_cpu_values_fail_before_tool_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            for value in ('0', '5', 'all', '1.5'):
                result = self.run_runtime(tmp, value)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn('FLX_CPUS must be', result.stderr)


if __name__ == '__main__':
    unittest.main()
