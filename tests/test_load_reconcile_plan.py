import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from load_reconcile_plan import actions


class ReconciliationPlanTests(unittest.TestCase):
    def test_retain_exact_current_net_matches_remove_surplus_and_replace_wrong_types(self):
        old=[{'instance':'old'+str(i),'cell':cell,'pin':'A','net':'obsolete'}
             for i,cell in enumerate(('INV_X1','INV_X1','INV_X2'))]
        pins=[dict(r,net='a' if i<2 else 'b') for i,r in enumerate(old)]
        wanted=[dict(old[0],instance='new0',net='a'),dict(old[0],instance='new1',net='b')]
        r=actions(old,pins,wanted)
        self.assertEqual([x['instance'] for x in r['keep']],['old0'])
        self.assertEqual({x['instance'] for x in r['remove']},{'old1','old2'})
        self.assertEqual([(x['net'],x['cell']) for x in r['add']],[('b','INV_X1')])
        self.assertEqual(len(r['final_loads']),2)
        self.assertEqual(r['status'],'PLAN_ONLY_NOT_NATIVE_OR_FUNCTIONAL_PASS')

    def test_generated_names_cannot_collide_with_existing_cells(self):
        pins=[{'instance':'FLX_MINLOAD_reconcile_000000','cell':'INV_X1','pin':'A','net':'n'}]
        wanted=[{'instance':'desired','cell':'INV_X1','pin':'A','net':'other'}]
        r=actions([],pins,wanted)
        self.assertEqual(r['add'][0]['instance'],'FLX_MINLOAD_reconcile_000001')
        self.assertEqual(r['remove'],[])
