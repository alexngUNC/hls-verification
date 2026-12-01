import importlib.util
from pathlib import Path
import tempfile
import unittest

SPEC = importlib.util.spec_from_file_location(
    'check_feedback_handoff', Path(__file__).parents[1] / 'scripts/check_feedback_handoff.py')
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class FeedbackHandoffTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'feedback-handoff-instances.tsv').write_text(
            'instance\tcell\ni_p/g_init0.l_out\tNOR2\n')
        (self.root / 'Top_syn.sdf').write_text(
            '(DIVIDER .)\n(CELLTYPE "NOR2")\n(INSTANCE i_p.g_init0\\.l_out)\n')
        (self.root / 'Top_syn.v').write_text('// frozen native export\n')
        (self.root / 'Top_syn.sdc').write_text('# frozen constraints\n')
        (self.root / 'feedback-handoff-stages.tsv').write_text(''.join(
            phase+'\t1\t0\n' for phase in
            ['after_cleanup','after_reports','after_verilog','after_sdc','after_sdf']))

    def test_hierarchy_separator_and_literal_period_are_distinct(self):
        self.assertEqual(MODULE.check(self.root, 'Top')['sdf_instances'], 1)

    def test_sdf_reference_to_removed_loop_breaker_is_rejected(self):
        with (self.root / 'Top_syn.sdf').open('a') as stream:
            stream.write('(CELLTYPE "CLKBUF")\n(INSTANCE i_p.cdn_loop_breaker)\n')
        with self.assertRaisesRegex(ValueError, 'absent'):
            MODULE.check(self.root, 'Top')

    def test_wrong_cell_type_is_rejected(self):
        file = self.root / 'Top_syn.sdf'
        file.write_text(file.read_text().replace('NOR2', 'AND2'))
        with self.assertRaisesRegex(ValueError, 'wrong type'):
            MODULE.check(self.root, 'Top')

    def test_missing_annotation_entry_is_rejected(self):
        (self.root / 'Top_syn.sdf').write_text('(DIVIDER .)\n')
        with self.assertRaisesRegex(ValueError, 'missing'):
            MODULE.check(self.root, 'Top')

    def test_export_mutation_is_rejected(self):
        (self.root / 'feedback-handoff-stages.tsv').write_text('after_sdf\t2\t1\n')
        with self.assertRaisesRegex(ValueError, 'changed'):
            MODULE.check(self.root, 'Top')


if __name__ == '__main__':
    unittest.main()
