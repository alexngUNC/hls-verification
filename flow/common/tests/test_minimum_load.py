import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('minimum_load', Path(__file__).resolve().parents[1] / 'scripts/minimum_load.py')
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def corner(minimum, small, large):
    return ({('DRIVER', 'Y'): {'direction': 'output', 'min': minimum, 'max': 0.2},
             ('RECEIVER', 'A'): {'direction': 'input', 'floor': 0.002, 'ceiling': 0.003},
             ('INV_SMALL', 'A'): {'direction': 'input', 'floor': small, 'ceiling': small * 2},
             ('INV_LARGE', 'A'): {'direction': 'input', 'floor': large, 'ceiling': large * 2}},
            {'INV_SMALL': 1, 'INV_LARGE': 2})


class MinimumLoadTests(unittest.TestCase):
    def test_worst_corner_and_smallest_feasible_load(self):
        pins = [dict(cell='DRIVER', pin='Y', net='arbitrary_net'), dict(cell='RECEIVER', pin='A', net='arbitrary_net')]
        result = m.plan([corner(0.005, 0.004, 0.02), corner(0.008, 0.003, 0.02)], pins, [], 'DRIVER', 0.02)
        self.assertEqual(result['loads'][0]['cell'], 'INV_LARGE')
        result = m.plan([corner(0.005, 0.004, 0.02)], pins, [], 'DRIVER', 0.02)
        self.assertEqual(result['loads'][0]['cell'], 'INV_SMALL')

    def test_primary_input_uses_external_driver(self):
        result = m.plan([corner(0.005, 0.004, 0.02)], [dict(cell='RECEIVER', pin='A', net='input_bus[7]')],
                        [dict(net='input_bus[7]', is_input='1', is_output='0')], 'DRIVER', 0.02)
        self.assertEqual(result['loads'][0]['net'], 'input_bus[7]')

    def test_unloaded_output_is_recorded_not_padded(self):
        result = m.plan([corner(0.005, 0.004, 0.02)], [dict(cell='DRIVER', pin='Y', net='unused')], [], 'DRIVER', 0.02)
        self.assertEqual(result['loads'], [])
        self.assertEqual(result['unloaded_nets_skipped'], ['unused'])

    def test_infeasible_maximum_capacitance_rejected(self):
        c = corner(0.005, 0.004, 0.02)
        c[0]['DRIVER', 'Y']['max'] = 0.004
        with self.assertRaisesRegex(ValueError, 'No single load'):
            m.plan([c], [dict(cell='DRIVER', pin='Y', net='n'), dict(cell='RECEIVER', pin='A', net='n')], [], 'DRIVER', 0.02)

    def test_unknown_receiver_fails_closed(self):
        with self.assertRaises(KeyError):
            m.plan([corner(0.005, 0.004, 0.02)], [dict(cell='UNKNOWN', pin='A', net='n')], [], 'DRIVER', 0.02)


if __name__ == '__main__':
    unittest.main()
