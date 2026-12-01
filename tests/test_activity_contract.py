from pathlib import Path
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow'))
from activity_contract import REQUIRED,make,validate


class ActivityContractTests(unittest.TestCase):
    def test_all_presets_match_independent_oracles_and_measured_coverage(self):
        for name in REQUIRED:
            with self.subTest(design=name):
                rows,warmup=make(name)
                coverage=validate(name,rows,warmup)
                self.assertEqual(coverage['measured_transactions'],64)
                self.assertEqual(json.loads((ROOT/'designs'/name/'activity-comparison-v2.json').read_text()),rows)
                self.assertEqual(json.loads((ROOT/'designs'/name/'activity-comparison-v2.contract.json').read_text()),coverage)

    def test_load_only_counter_prefix_and_missing_subtract_direction_are_rejected(self):
        rows=json.loads((ROOT/'designs/count10b/vectors.json').read_text())[:64]
        with self.assertRaisesRegex(ValueError,'Missing measured'):
            validate('count10b',rows,2)
        rows=[{'command':0,'expected':0},{'command':257,'expected':1},
              {'command':258,'expected':1}]*3  # zero, equal, a>b; never a<b
        with self.assertRaisesRegex(ValueError,'a-lt'):
            validate('gcd8',rows,0)


if __name__=='__main__':unittest.main()
