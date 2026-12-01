from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from and_gate_roles import attribute


class AndRoleTests(unittest.TestCase):
    def test_c_element_role_includes_both_drive_classes(self):
        source='module Top();\n C2 c();\nendmodule\n'
        rows,groups=attribute(source,'Top',[
            {'instance':'c/c_and','cell':'AND2_X1RL_T5','area_um2':'480'},
            {'instance':'c/c_and_other','cell':'AND2_X2RL_T5','area_um2':'400'}])
        self.assertEqual(len(rows),2)
        self.assertEqual(groups['C-element decomposition']['count'],2)
        self.assertAlmostEqual(groups['C-element decomposition']['area_mm2'],.00088)

    def test_generated_write_comment_and_unknown_ownership_remain_distinct(self):
        source='module Top();\n AL_AND2 u1 (.A(a),.B(b),.Y(y)); // assign value wc\nendmodule\n'
        rows,groups=attribute(source,'Top',[
            {'instance':'u1/u','cell':'AND2_X2RL_T5','area_um2':'400'},
            {'instance':'unexpected/u','cell':'AND2_X2RL_T5','area_um2':'400'}])
        self.assertEqual(groups['write completion']['count'],1)
        self.assertEqual(groups['unattributed']['count'],1)


if __name__=='__main__':unittest.main()
