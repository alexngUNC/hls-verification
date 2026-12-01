from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from load_power_audit import input_duties, leakage_states


class LoadPowerTests(unittest.TestCase):
    def test_window_clipping_aliases_and_initial_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'wave.vcd'
            header='$timescale\n 1 ps\n$end\n$scope module load1 $end\n$var wire 1 ! A $end\n$upscope $end\n$scope module load2 $end\n$var wire 1 ! A $end\n$upscope $end\n$enddefinitions $end\n'
            p.write_text(header+'#0\nx!\n#1000\n0!\n#3000\n1!\n#7000\n0!\n#9000\n1!\n')
            self.assertEqual(input_duties(p,{'load1','load2'},[2,8]),{'load1':4/6,'load2':4/6})
            with self.assertRaisesRegex(ValueError,'Unknown'):
                input_duties(p,{'load1','load2'},[0,8])
            with self.assertRaisesRegex(ValueError,'Missing'):
                input_duties(p,{'missing'},[2,8])


    def test_state_tables_not_unconditional_average_determine_leakage(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.lib'
            p.write_text('leakage_power_unit : "1nW"; cell (INV_TEST) {'
                         'cell_leakage_power : 5;'
                         'leakage_power () { value : 2; when : "(!A)"; }'
                         'leakage_power () { value : 8; when : "( A)"; }'
                         'leakage_power () { value : 5; }}')
            self.assertEqual(leakage_states(p,{'INV_TEST'}),{'INV_TEST':{'!A':.002,'A':.008}})
            with self.assertRaisesRegex(ValueError,'Uncharacterized'):
                leakage_states(p,{'MISSING'})



if __name__=='__main__':unittest.main()
