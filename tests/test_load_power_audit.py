from pathlib import Path
import sys
import json
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from load_power_audit import input_duties, leakage_states, audit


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



    def test_attribution_rejects_different_corner_library_before_replay_reads(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'power').mkdir();(root/'out/load-policy/import').mkdir(parents=True)
            (root/'power/evidence.json').write_text('{}')
            (root/'out/load-policy/import/load-plan.json').write_text(json.dumps({'hashes':{
                '/external/G3SC_T5_typ_nom_1p50v_25c_nldm.lib':'expected-native-digest'}}))
            library=root/'wrong-corner.lib';library.write_text('different characterization')
            with self.assertRaisesRegex(ValueError,'native nominal characterization'):
                audit(root,library)



if __name__=='__main__':unittest.main()
