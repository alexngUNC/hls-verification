import copy
import sys
from pathlib import Path
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'flow'))
from current_comparison import BACKENDS,GOOD,SPECS,SELECTED_PROFILES,select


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
    data={key:dict(copy.deepcopy(context),rows=copy.deepcopy(rows)) for key in ['reference','reconciled','source-controls']}
    for (design,backend),profile in SELECTED_PROFILES.items():
        row=copy.deepcopy(next(r for r in data['source-controls']['rows'] if (r['design'],r['backend'])==(design,backend)))
        row.update(profile=profile,source_sha256='normalized'+design,area_mm2=.8)
        data['source-controls']['rows'].append(row)
    return data


def selected(data,preset_hashes=None):
    return select(data,preset_hashes,{(d,b,p):'normalized'+d for (d,b),p in SELECTED_PROFILES.items()})


class CurrentSelectionTests(unittest.TestCase):
    def test_selects_complete_new_gcd_without_relabeling_historical_failure(self):
        data=datasets()
        old=next(r for r in data['reference']['rows'] if r['design']=='gcd8' and r['backend']=='flaxc')
        old['status']='PHYSICAL_FAILED'
        rows,circuits=selected(data)
        self.assertEqual((len(rows),len(circuits)),(27,9))
        self.assertEqual(next(r for r in rows if r['design']=='gcd8' and r['backend']=='flaxc')['cohort'],'reconciled')
        self.assertEqual(old['status'],'PHYSICAL_FAILED')

    def test_explicit_copy_free_selection_preserves_original_rows(self):
        data=datasets()
        rows,_=selected(data)
        for (design,backend),profile in SELECTED_PROFILES.items():
            row=next(r for r in rows if (r['design'],r['backend'])==(design,backend))
            self.assertEqual((row['profile'],row['area_mm2']),(profile,.8))
            original=next(r for r in data['source-controls']['rows'] if (r['design'],r['backend'],r['profile'])==(design,backend,'preset'))
            self.assertEqual(original['area_mm2'],1.)

    def test_original_selection_can_be_reproduced(self):
        rows,_=select(datasets(),profiles={})
        self.assertTrue(all(r['profile']=='preset' for r in rows))

    def test_variant_requires_source_identity(self):
        with self.assertRaisesRegex(ValueError,'Missing variant source provenance'):select(datasets())
        data=datasets()
        next(r for r in data['source-controls']['rows'] if r['profile']=='direct-fields')['source_sha256']='changed'
        with self.assertRaisesRegex(ValueError,'Selected source changed'):selected(data)

    def test_rejected_variant_cannot_be_selected(self):
        data=datasets()
        next(r for r in data['source-controls']['rows'] if r['profile']=='direct-fields')['status']='PHYSICAL_FAILED'
        with self.assertRaisesRegex(ValueError,'Incomplete selected triple'):selected(data)

    def test_historical_rejected_row_without_source_needs_explicit_preset_identity(self):
        data=datasets()
        old=next(r for r in data['reference']['rows'] if r['design']=='gcd8' and r['backend']=='flaxc')
        old.pop('source_sha256');old['status']='PHYSICAL_FAILED'
        with self.assertRaisesRegex(ValueError,'Missing preset source provenance'):selected(data)
        rows,_=selected(data,{('gcd8','flaxc'):'gcd8flaxc'})
        self.assertEqual(len(rows),27)

    def test_rejected_selected_row_cannot_enter_complete_table(self):
        data=datasets();data['reconciled']['rows'][-1]['status']='PHYSICAL_FAILED'
        with self.assertRaisesRegex(ValueError,'Incomplete selected triple'):selected(data)

    def test_changed_context_is_rejected(self):
        data=datasets();data['reconciled']['area_library_sha256']='different'
        with self.assertRaisesRegex(ValueError,'Physical context'):selected(data)

    def test_different_paired_stimulus_is_rejected(self):
        data=datasets();data['reconciled']['rows'][-1]['hashes']['activity_vectors']='different'
        with self.assertRaisesRegex(ValueError,'Paired stimulus'):selected(data)


if __name__=='__main__':unittest.main()
