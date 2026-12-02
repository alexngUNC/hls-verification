import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from connectivity_graph import compare_load_graphs

class ConnectivityTests(unittest.TestCase):
    def fixture(self):
        core=[dict(instance=i,cell='CORE',pin='P',net=n) for i,n in [('d1','left/n'),('s1','left/n'),('d2','right/n'),('s2','right/n')]]
        load=dict(instance='FLX_MINLOAD_import_0',cell='INV',pin='A',net='left/n')
        return core+[load],load
    def test_global_rename_preserves_partitions_and_load_attachment(self):
        before,load=self.fixture();after=[dict(r,net={'left/n':'flat_left','right/n':'flat_right'}[r['net']]) for r in before]
        r=compare_load_graphs(before,[],after,[],[load],[load]);self.assertTrue(r['desired_load_attachments_match']);self.assertEqual(r['load_input_labels_renamed'],1)
    def test_suffix_collision_cannot_hide_a_net_merge(self):
        before,load=self.fixture();after=[dict(r,net='n') for r in before]
        with self.assertRaisesRegex(ValueError,'Non-load connectivity'):compare_load_graphs(before,[],after,[],[load],[load])
    def test_load_moved_while_nonload_graph_is_unchanged_is_rejected(self):
        before,load=self.fixture();after=[dict(r,net='right/n') if r['instance']==load['instance'] else dict(r) for r in before]
        with self.assertRaisesRegex(ValueError,'different functional net'):compare_load_graphs(before,[],after,[],[load],[load])
