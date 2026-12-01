import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from route_stage_audit import summarize,load_reuse_projection


class RouteStageAuditTests(unittest.TestCase):
    def projection_fixture(self):
        old=[{'instance':'FLX_MINLOAD_import_0','cell':'INV_X1','pin':'A','net':'old-net-label'}]
        wanted=[dict(old[0],instance='FLX_MINLOAD_postroute_0',net='current-net')]
        core=[{'instance':'logic','cell':'AND2','pin':'Y','net':'current-net'}]
        before=core+[dict(old[0],net='current-net')]
        return old,wanted,before,core,[],[]

    def test_reuse_uses_native_pin_net_not_obsolete_import_label(self):
        args=self.projection_fixture();r=load_reuse_projection(*args)
        self.assertEqual(r['reusable_load_candidates'],1)
        self.assertEqual(r['new_loads_needed'],0)
        changed=[dict(args[1][0],cell='INV_X2')]
        self.assertEqual(load_reuse_projection(args[0],changed,*args[2:])['reusable_load_candidates'],0)

    def test_reuse_rejects_changed_logic_and_connected_dummy_output(self):
        args=self.projection_fixture()
        with self.assertRaisesRegex(ValueError,'Non-load pin graph'):
            load_reuse_projection(*args[:3],[dict(args[3][0],net='changed')],*args[4:])
        before=args[2]+[dict(args[0][0],pin='Y',net='connected-output')]
        with self.assertRaisesRegex(ValueError,'output is connected'):
            load_reuse_projection(*args[:2],before,*args[3:])

    def test_warning_does_not_define_pass_or_blame(self):
        text='''#Total number of DRC violations = 3
#Total number of DRC violations = 0
HLS_LOAD_POLICY rebuild-final
**WARN: (IMPSP-2717): There are 37.88%(unplaced instance ratio) unplaced instances
#Total number of DRC violations = 1
'''
        r=summarize(text)
        self.assertEqual(r['last_pre_rebuild_router_drc_count'],0)
        self.assertEqual(r['last_post_rebuild_router_drc_count'],1)
        self.assertEqual(r['late_unplaced_ratio_percent'],37.88)
        self.assertEqual(r['audit_status'],'OBSERVED')
        self.assertNotIn('passed',r);self.assertNotIn('root_cause',r)
        self.assertEqual(summarize(text.replace('= 1','= 0'))['last_post_rebuild_router_drc_count'],0)

    def test_missing_or_ambiguous_marker_cannot_be_interpreted_as_clean(self):
        for text in ('#Total number of DRC violations = 0',
                     'HLS_LOAD_POLICY rebuild-final\nHLS_LOAD_POLICY rebuild-final\n'):
            r=summarize(text)
            self.assertEqual(r['audit_status'],'NOT_AVAILABLE')
            self.assertNotIn('last_post_rebuild_router_drc_count',r)
