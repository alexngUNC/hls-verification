from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from methodology_report import command_hash, validate_parent_controls


class MethodologyControlTests(unittest.TestCase):
    def test_constraint_comments_may_change_but_active_budget_cannot(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'constraints.sdc'
            p.write_text('# original comment\nset_max_fanout 8 [current_design]\n')
            before=command_hash(p,'#')
            p.write_text('# corrected explanation\n\nset_max_fanout 8 [current_design]\n')
            self.assertEqual(before,command_hash(p,'#'))
            p.write_text('set_max_fanout 16 [current_design]\n')
            self.assertNotEqual(before,command_hash(p,'#'))

    def test_placement_effect_requires_identical_synthesis_and_stimulus(self):
        hashes={k:'same' for k in ['source','mapping','active_constraint_commands',
                'normalized_mapped_verilog','normalized_exported_sdc','full_vectors','activity_vectors']}
        parent={'id':'guided','utilization':.5,'eval_style':'dr','hashes':hashes,
                'core_area_mm2':1.0,'die_area_mm2':1.2}
        child=deepcopy(parent);child.update(id='ungrouped',control_parent_id='guided')
        validate_parent_controls([parent,child])
        for key in hashes:
            bad=deepcopy(child);bad['hashes'][key]='changed'
            with self.subTest(changed=key),self.assertRaisesRegex(ValueError,'differs'):
                validate_parent_controls([parent,bad])
        bad=deepcopy(child);bad['utilization']=.45
        with self.assertRaisesRegex(ValueError,'density'):
            validate_parent_controls([parent,bad])
        bad=deepcopy(child);bad['core_area_mm2']=.8
        with self.assertRaisesRegex(ValueError,'geometry'):
            validate_parent_controls([parent,bad])


    def test_loading_control_cannot_change_sized_graph_or_placement(self):
        hashes={k:'same' for k in ['source','mapping','active_constraint_commands',
                'normalized_mapped_verilog','normalized_exported_sdc','full_vectors',
                'activity_vectors','pre_final_load_graph','pre_final_load_ports']}
        parent=dict(id='old',utilization=.5,eval_style='dr',hashes=hashes,
                    core_area_mm2=1,die_area_mm2=1.2,load_policy='incremental',placement_policy='ungrouped')
        child=deepcopy(parent);child.update(id='new',control_parent_id='old',
                    control_factor='loading',load_policy='rebuild-final')
        validate_parent_controls([parent,child])
        bad=deepcopy(child);bad['hashes']['pre_final_load_graph']='changed'
        with self.assertRaisesRegex(ValueError,'native topology'):
            validate_parent_controls([parent,bad])
        bad=deepcopy(child);bad['placement_policy']='hierarchy-guides'
        with self.assertRaisesRegex(ValueError,'placement_policy'):
            validate_parent_controls([parent,bad])


if __name__=='__main__':unittest.main()
