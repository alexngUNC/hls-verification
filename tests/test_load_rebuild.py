from copy import deepcopy
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow/common/scripts'))
from rebuild_loads import removable


class LoadRebuildTests(unittest.TestCase):
    def setUp(self):
        self.name='FLX_MINLOAD_import_000001'
        self.plan=[dict(instance=self.name,cell='INV_X1',pin='A',net='original_net')]
        self.pins=[dict(instance=self.name,cell='INV_X1',pin='A',net='renamed_net'),
                   dict(instance=self.name,cell='INV_X1',pin='Y',net='floating')]
        self.corners=[({('INV_X1','A'):{'direction':'input'},('INV_X1','Y'):{'direction':'output'}},{})]*3

    def test_renamed_input_and_unused_output_are_removable(self):
        self.assertEqual(removable(self.plan,self.pins,[],self.corners),self.plan)

    def test_connected_output_or_port_is_never_removed(self):
        consumer=dict(instance='functional',cell='INV_X1',pin='A',net='floating')
        with self.assertRaisesRegex(ValueError,'consumer/port'):
            removable(self.plan,self.pins+[consumer],[],self.corners)
        with self.assertRaisesRegex(ValueError,'consumer/port'):
            removable(self.plan,self.pins,[{'net':'floating'}],self.corners)

    def test_unowned_or_changed_cells_are_rejected(self):
        changed=deepcopy(self.pins);changed[0]['cell']='DLY4_X1'
        with self.assertRaisesRegex(ValueError,'type changed'):
            removable(self.plan,changed,[],self.corners)
        changed=deepcopy(self.pins);changed[0]['instance']='FLX_MINLOAD_unlisted'
        with self.assertRaisesRegex(ValueError,'set differs'):
            removable(self.plan,changed,[],self.corners)
        changed=deepcopy(self.plan);changed[0]['instance']='functional'
        with self.assertRaises(ValueError):
            removable(changed,self.pins,[],self.corners)


if __name__=='__main__':unittest.main()
