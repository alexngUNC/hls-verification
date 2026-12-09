import sys
from pathlib import Path
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'flow'))
from iir_response_trace import VCD, ps, word_arrival


class SavedTraceTests(unittest.TestCase):
    def parse(self, body, declarations=None, timescale='1 ps'):
        declarations = declarations or '$var wire 1 ! request $end\n$var wire 1 ! alias $end'
        text = (f'$timescale {timescale} $end\n$scope module raw $end\n'
                f'{declarations}\n$upscope $end\n$enddefinitions $end\n' + body)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'test.vcd'
            path.write_text(text)
            return VCD(path)

    def test_aliases_and_time_conversion(self):
        trace = self.parse('#10\n0!\n#12\n1!\n#15\n0!\n', timescale='1 ns')
        self.assertEqual(trace.at('raw.alias', 12000), '1')
        self.assertEqual(trace.edge('raw.request', '1', 10000, 14000), 12000)
        self.assertEqual(trace.edge('raw.alias', '0', 12000, 16000), 15000)

    def test_dump_initial_high_is_not_a_new_request(self):
        trace = self.parse('#10\n1!\n#12\n0!\n#15\n1!\n')
        self.assertEqual(trace.edge('raw.request', '1', 9, 20), 15)

    def test_multiple_candidate_edges_are_rejected(self):
        trace = self.parse('#10\n0!\n#12\n1!\n#15\n0!\n#18\n1!\n')
        with self.assertRaisesRegex(ValueError, 'Expected one edge'):
            trace.edge('raw.request', '1', 10, 20)

    def test_dual_rail_word_waits_for_all_bits(self):
        declarations = '\n'.join(f'$var wire 1 {code} {rail} [{bit}] $end'
                                 for code, rail, bit in [('!', 'z', 0), ('"', 'o', 0),
                                                        ('#', 'z', 1), ('$', 'o', 1)])
        trace = self.parse('#10\n0!\n0"\n0#\n0$\n#12\n1!\n#15\n1$\n#20\n0!\n#21\n0$\n', declarations)
        values = trace.word_events('raw.z', 'raw.o', 2)
        self.assertEqual(values, [(10, None), (15, 2), (20, None)])
        self.assertEqual(word_arrival(values, 10, 19, 2), 15)
        with self.assertRaisesRegex(ValueError, 'does not match'):
            word_arrival(values, 10, 19, 1)

    def test_illegal_and_unknown_rails_are_rejected(self):
        declarations = '$var wire 1 ! z [0] $end\n$var wire 1 " o [0] $end'
        for value in ['1', 'x']:
            trace = self.parse(f'#10\n1!\n{value}"\n', declarations)
            with self.assertRaisesRegex(ValueError, 'Illegal/unknown'):
                trace.word_events('raw.z', 'raw.o', 1)

    def test_decimal_log_timestamps_preserve_picoseconds(self):
        self.assertEqual(ps(735757.270), 735757270)


if __name__ == '__main__':
    unittest.main()
