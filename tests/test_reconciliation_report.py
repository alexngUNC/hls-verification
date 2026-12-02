import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from reconciliation_report import GOOD,mismatches,paired_metrics

class ControlEligibilityTests(unittest.TestCase):
    def test_changed_source_or_graph_is_not_a_matched_control(self):
        parent={'source':'same','pre_pin_graph':'before','desired_load_multiset':'loads','utilization':.5}
        self.assertEqual(mismatches(parent,dict(parent)),[])
        changed=dict(parent,source='different',pre_pin_graph='changed')
        self.assertEqual(mismatches(parent,changed),['pre_pin_graph','source'])
    def test_missing_control_or_density_change_is_visible(self):
        self.assertEqual(mismatches({'mapping':'m','utilization':.5},{'utilization':.45}),['mapping','utilization'])

    def test_rejected_or_unmatched_parent_has_no_savings_claim(self):
        good=dict(status=GOOD,area_mm2=1.,power_uw=2.,active_cells=10,load_cells=5)
        self.assertEqual(paired_metrics(dict(good,status='PHYSICAL_FAILED'),good,True),{})
        self.assertEqual(paired_metrics(good,good,False),{})
        delta=paired_metrics(good,dict(good,power_uw=1.5),True)
        self.assertEqual(delta['delta_power_uw_percent'],-25.)
        self.assertEqual(delta['delta_area_mm2'],0.)
