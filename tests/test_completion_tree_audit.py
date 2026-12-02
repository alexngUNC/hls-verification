import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from completion_tree_audit import tree_leaves


class CompletionTreeTests(unittest.TestCase):
    def test_mixed_arity_tree_visits_all_inputs(self):
        nodes=[('a','x',['bit0','bit1','bit2']),('b','ack',['x','bit3'])]
        self.assertEqual(tree_leaves(nodes,'ack'),['bit0','bit1','bit2','bit3'])

    def test_unreachable_and_shared_nodes_rejected(self):
        with self.assertRaisesRegex(ValueError,'Unreachable'):tree_leaves([('a','ack',['b0','b1']),('b','unused',['b2','b3'])],'ack')
        with self.assertRaisesRegex(ValueError,'Shared or cyclic'):tree_leaves([('a','x',['b0','b1']),('b','ack',['x','x'])],'ack')

    def test_cycle_not_mistaken_for_completion(self):
        with self.assertRaisesRegex(ValueError,'Shared or cyclic'):tree_leaves([('a','ack',['ack','b0'])],'ack')
