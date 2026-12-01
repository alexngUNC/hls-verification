import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('check_electrical', Path(__file__).resolve().parents[1] / 'scripts/check_electrical.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class ElectricalTests(unittest.TestCase):
    def test_sdf_quoted_generate_period_matches_native_but_keeps_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);self.reports(root,'CONNECTED')
            (root/'output-connectivity.tsv').write_text('instance\tpin\tcell\tnet\tconnection\ni_p/u7/g_init0.l_out\tY\tGATE\tn\tCONNECTED\n')
            for corner in ('typical','slow','fast'):
                (root/'corners'/(corner+'.sdf')).write_text('(CELL\n(CELLTYPE "GATE")\n(INSTANCE i_p/u7/g_init0\\.l_out)\n(IOPATH A Y (-1::-2) (1::2))\n)\n')
            result=m.check(root,'metrics')
            self.assertTrue(result['accepted_for_requested_purpose'])
            self.assertEqual(result['corners'][0]['negative_arcs'][0]['native_instance'],'i_p/u7/g_init0.l_out')
            self.assertFalse(m.check(root,'strict')['accepted_for_requested_purpose'])
            # A coincident name is insufficient if the native cell differs.
            p=root/'output-connectivity.tsv';p.write_text(p.read_text().replace('\tGATE\t','\tOTHER\t'))
            self.assertFalse(m.check(root,'metrics')['accepted_for_requested_purpose'])
        self.assertEqual(m.native_instance_name(r'a\[0\]'),r'a\[0\]')
        self.assertEqual(m.native_instance_name(r'a\\.b'),r'a\\.b')

    def reports(self, root, connection='CONNECTED', primary=False, omit_row=False):
        (root / 'corners').mkdir()
        (root / 'output-connectivity.tsv').write_text('instance\tpin\tcell\tnet\tconnection\nu\tY\tGATE\tn\t' + connection + '\n')
        for name in ('typical', 'slow', 'fast'):
            p = root / 'corners' / name
            p.with_suffix('.sdf').write_text('(CELL\n(INSTANCE u)\n(IOPATH A Y (-1::-2) (1::2))\n)\n')
            Path(str(p) + '-max-drv.rpt').write_text('Check type : max_transition\n No Violations found\nCheck type : max_capacitance\n No Violations found\n')
            Path(str(p) + '-mincap.rpt').write_text('| input | 0.005 | 0.004 | -0.001 |\n' if primary else 'No Violations found\n')
            Path(str(p) + '-mincap-connections.tsv').write_text('pin\trequired_pf\treported_pf\tslack_pf\tconnection\tcell\tnet\n' + ('input\t0.005\t0.004\t-0.001\tPRIMARY_INPUT\tEXTERNAL\tn\n' if primary and not omit_row else ''))

    def test_connected_and_unknown_negative_delay_rejected(self):
        for category in ('CONNECTED', 'UNKNOWN'):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                self.reports(root, category)
                self.assertEqual(m.check(root)['status'], 'PRECHECK_FAIL')

    def test_unused_negative_does_not_hide_primary_input_violation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reports(root, 'UNLOADED', primary=True)
            self.assertEqual(m.check(root)['status'], 'PRECHECK_FAIL')

    def test_missing_classification_row_is_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reports(root, 'UNLOADED', primary=True, omit_row=True)
            with self.assertRaisesRegex(ValueError, 'Unrecognized minimum'):
                m.check(root)


    def test_metrics_defers_known_negative_but_not_electrical_or_unknown(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reports(root, 'CONNECTED')
            self.assertTrue(m.check(root, 'metrics')['accepted_for_requested_purpose'])
            self.assertFalse(m.check(root, 'strict')['accepted_for_requested_purpose'])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reports(root, 'UNKNOWN')
            self.assertFalse(m.check(root, 'metrics')['accepted_for_requested_purpose'])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reports(root, 'UNLOADED', primary=True)
            self.assertFalse(m.check(root, 'metrics')['accepted_for_requested_purpose'])

    def test_metrics_still_requires_clean_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.reports(root, 'CONNECTED')
            (root / 'reports').mkdir()
            (root / 'reports/drc_gen3.rpt').write_text('One short found')
            (root / 'reports/conn_gen3.rpt').write_text('Found no problems or warnings')
            self.assertFalse(m.check(root, 'metrics', True)['accepted_for_requested_purpose'])


if __name__ == '__main__':
    unittest.main()
