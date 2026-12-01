from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'flow'))
from loading_audit import ground_caps


class LoadingAuditTests(unittest.TestCase):
    def test_join_uses_physical_pins_not_renamed_net_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.spef'
            p.write_text('*C_UNIT 1 PF\n*DESIGN_FLOW "PIN_CAP NONE"\n'
                         '*NAME_MAP\n*1 renamed_net\n*2 i_a/u1\n*3 i_a/u2\n'
                         '*D_NET *1 0.01\n*CONN\n*I *2:Y O\n*I *3:A I\n'
                         '*CAP\n1 *2:Y 0.003\n2 *2:Y *3:A 0.007\n*RES\n*END\n')
            pins=[{'instance':'i_a/u1','pin':'Y','net':'i_a/n7'},
                  {'instance':'i_a/u2','pin':'A','net':'i_a/n7'}]
            self.assertEqual(ground_caps(p,pins,[]),{'i_a/n7':.003})
            pins[1]['net']='different_net'
            with self.assertRaisesRegex(ValueError,'Ambiguous'):
                ground_caps(p,pins,[])

    def test_unknown_pin_capacitance_convention_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.spef';p.write_text('*C_UNIT 1 PF\n')
            with self.assertRaisesRegex(ValueError,'no included pin'):
                ground_caps(p,[],[])


if __name__ == '__main__':
    unittest.main()
