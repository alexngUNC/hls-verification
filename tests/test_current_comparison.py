import copy
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from current_comparison import BACKENDS,GOOD,SPECS,select


def datasets():
    context={'area_library_sha256':'lib','library_views':[['lib','sha']],
             'external_environment':{'driver':'fixed'},'active_constraints_sha256':'constraints'}
    rows=[]
    for design,*rest in SPECS:
        for backend in BACKENDS:
            rows.append({'design':design,'backend':backend,'profile':'preset','status':GOOD,
                         'source_sha256':design+backend,'area_mm2':1.,'power_uw':2.,'active_cells':3,
                         'full_transactions_per_corner':4,
                         'hashes':{'full_vectors':design+'full','activity_vectors':design+'activity'}})
    return {key:dict(copy.deepcopy(context),rows=copy.deepcopy(rows)) for key in ['reference','reconciled','source-controls']}


class CurrentSelectionTests(unittest.TestCase):
    def test_selects_complete_new_gcd_without_relabeling_historical_failure(self):
        data=datasets()
        old=next(r for r in data['reference']['rows'] if r['design']=='gcd8' and r['backend']=='flaxc')
        old['status']='PHYSICAL_FAILED'
        rows,circuits=select(data)
        self.assertEqual((len(rows),len(circuits)),(27,9))
        self.assertEqual(next(r for r in rows if r['design']=='gcd8' and r['backend']=='flaxc')['cohort'],'reconciled')
        self.assertEqual(old['status'],'PHYSICAL_FAILED')

    def test_variant_cannot_silently_replace_preset(self):
        data=datasets();variant=copy.deepcopy(next(r for r in data['source-controls']['rows'] if r['design']=='iir8' and r['backend']=='flaxc'))
        variant.update(profile='direct-fields',area_mm2=.01,source_sha256='other')
        data['source-controls']['rows'].append(variant)
        rows,_=select(data)
        self.assertEqual(next(r for r in rows if r['design']=='iir8' and r['backend']=='flaxc')['area_mm2'],1.)

    def test_historical_rejected_row_without_source_needs_explicit_preset_identity(self):
        data=datasets()
        old=next(r for r in data['reference']['rows'] if r['design']=='gcd8' and r['backend']=='flaxc')
        old.pop('source_sha256');old['status']='PHYSICAL_FAILED'
        with self.assertRaisesRegex(ValueError,'Missing preset source provenance'):select(data)
        rows,_=select(data,{('gcd8','flaxc'):'gcd8flaxc'})
        self.assertEqual(len(rows),27)

    def test_rejected_selected_row_cannot_enter_complete_table(self):
        data=datasets();data['reconciled']['rows'][-1]['status']='PHYSICAL_FAILED'
        with self.assertRaisesRegex(ValueError,'Incomplete selected triple'):select(data)

    def test_changed_context_is_rejected(self):
        data=datasets();data['reconciled']['area_library_sha256']='different'
        with self.assertRaisesRegex(ValueError,'Physical context'):select(data)

    def test_different_paired_stimulus_is_rejected(self):
        data=datasets();data['reconciled']['rows'][-1]['hashes']['activity_vectors']='different'
        with self.assertRaisesRegex(ValueError,'Paired stimulus'):select(data)


if __name__=='__main__':unittest.main()
