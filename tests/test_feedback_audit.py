import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'flow'))
from feedback_audit import check_routed_cut_arcs


class RoutedCutArcTests(unittest.TestCase):
    def test_cut_input_retains_its_physical_delay_arc(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp); (run / 'out').mkdir()
            (run / 'configuration.json').write_text('{"feedback_policy":"explicit-cuts"}')
            (run / 'out/feedback-cuts.tsv').write_text(
                'iteration\tloop_breaker\tsink_pin\n0\tremoved\ti_p/g_init0.l_out/A1\n')
            sdf = run / 'routed.sdf'
            sdf.write_text('(DIVIDER /)\n(CELL\n(INSTANCE i_p/g_init0\\.l_out)\n'
                           '(IOPATH A1 Y (100::110) (200::220)))\n')
            self.assertEqual(check_routed_cut_arcs(run, sdf)['present_input_arcs'], 1)
            sdf.write_text(sdf.read_text().replace('IOPATH A1', 'IOPATH A2'))
            with self.assertRaisesRegex(ValueError, 'physical input arcs missing'):
                check_routed_cut_arcs(run, sdf)

    def test_legacy_runs_do_not_require_a_candidate_cut_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp); (run / 'configuration.json').write_text('{}')
            self.assertIsNone(check_routed_cut_arcs(run, run / 'absent.sdf'))


if __name__ == '__main__':
    unittest.main()
