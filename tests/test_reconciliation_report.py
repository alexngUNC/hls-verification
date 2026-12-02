import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from reconciliation_report import mismatches

class ControlEligibilityTests(unittest.TestCase):
    def test_changed_source_or_graph_is_not_a_matched_control(self):
        parent={'source':'same','pre_pin_graph':'before','desired_load_multiset':'loads','utilization':.5}
        self.assertEqual(mismatches(parent,dict(parent)),[])
        changed=dict(parent,source='different',pre_pin_graph='changed')
        self.assertEqual(mismatches(parent,changed),['pre_pin_graph','source'])
    def test_missing_control_or_density_change_is_visible(self):
        self.assertEqual(mismatches({'mapping':'m','utilization':.5},{'utilization':.45}),['mapping','utilization'])
