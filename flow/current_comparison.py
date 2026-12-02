#!/usr/bin/env python3
"""Consolidate explicitly selected, previously qualified physical cohorts.

Reporting only: no EDA, no relabeling failures, no automatic best-result picking.
"""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parent.parent
GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'
BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
LABELS=['Balsa bundled','Balsa DR','FlaxC DR']
RESEARCH='https://github.com/alexngUNC/hls-verification/blob/reconcile-final-loads/'
SPECS=[
 ('threshold8','reference','partial','Completion-AND inventory is traced (50 Balsa DR / 60 FlaxC); full physical-gap attribution is incomplete.','../../docs/COMPLETION-ACROSS-CIRCUITS.md'),
 ('iir8','source-controls','investigated','Verified copy removal plus completion sharing, selector storage and join-cost tracing; named variants are separate from preset rows.',RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md'),
 ('accumulator8','source-controls','investigated','Verified unused-write/copy removal plus completion and tree-arity accounting; current component costs are not promised savings.',RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md'),
 ('count10b','reference','investigated','Original-preset inventory plus separate source-matched counter controls trace write completion and tree arity; variant counts differ from the preset.','../../docs/COUNTER-WRITE-COMPLETION.md'),
 ('pingpong','reconciled','investigated','Controlled feedback/loading/placement and FlaxC DR/DIMS experiments identify flow/mapping/indication effects; residual method costs remain.','../../docs/METHODOLOGY-AUDIT.md'),
 ('decision_tree8','reference','investigated','Computational C3 hierarchy is bound to native area versus an AIG-based implementation; equivalent replacement savings are unproved.','../../docs/COMPLETION-ACROSS-CIRCUITS.md#decision-tree-computational-c3-templates-dominate-another-cost-location'),
 ('quadratic','reference','partial','Source inspection identifies iterative Balsa squaring versus FlaxC native multiplication; no architecture-matched physical control.','../../docs/PHYSICAL-DIFFERENCES-SUMMARY.md'),
 ('dot4_stream','reference','investigated','Additional expanded bundled Balsa control quantifies architecture cost; expanded DR fails DRC, so matched DR/DR physical comparison remains incomplete.',RESEARCH+'docs/DOT-MULTIPLIER-ARCHITECTURE.md'),
 ('gcd8','reconciled','partial','New loading-policy cohort fully qualifies; higher-level attribution of the remaining HLS-method area/power gap is pending.',RESEARCH+'published-results/reconciliation-controls-2026-12-02/README.md#gcd8'),
]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def index(data, profile=None):
    rows=[r for r in data['rows'] if profile is None or r.get('profile')==profile]
    by={(r['design'],r['backend']):r for r in rows}
    if len(by)!=len(rows):raise ValueError('Duplicate circuit/backend; select a source profile explicitly')
    return by


def select(datasets,preset_hashes=None):
    base=index(datasets['reference'])
    lookups={k:index(v,'preset' if k=='source-controls' else None) for k,v in datasets.items() if k!='dot-controls'}
    reference=datasets['reference']
    for key,data in datasets.items():
        if key=='dot-controls':continue
        for field in ['area_library_sha256','library_views','external_environment']:
            if data[field]!=reference[field]:raise ValueError('Physical context differs: '+field)
        if data.get('active_constraints_sha256',data.get('constraints_sha256'))!=reference['active_constraints_sha256']:
            raise ValueError('Active constraints differ')
    rows=[];circuits=[]
    for design,cohort,investigation,note,link in SPECS:
        chosen=[]
        for backend in BACKENDS:
            row=dict(lookups[cohort][design,backend])
            if row['status']!=GOOD:raise ValueError('Incomplete selected triple: '+design+'/'+backend)
            expected=base[design,backend].get('source_sha256') or (preset_hashes or {}).get((design,backend))
            if expected is None:raise ValueError('Missing preset source provenance: '+design+'/'+backend)
            if row['source_sha256']!=expected:raise ValueError('Preset source changed')
            if any(not math.isfinite(row[k]) or row[k]<=0 for k in ['area_mm2','power_uw','active_cells']):
                raise ValueError('Invalid qualified physical metric')
            row.update(cohort=cohort,profile='preset',investigation=investigation,
                       load_policy='rebuild-final' if cohort=='reference' else 'reconcile-final',
                       utilization=.45 if design=='count10b' else .5)
            chosen.append(row)
        for key in ['full_vectors','activity_vectors']:
            if len({r['hashes'][key] for r in chosen})!=1:raise ValueError('Paired stimulus differs: '+design)
        if len({r['full_transactions_per_corner'] for r in chosen})!=1:raise ValueError('Full fixture size differs')
        rows.extend(chosen)
        circuits.append({'design':design,'cohort':cohort,'investigation':investigation,'note':note,'evidence':link,
                         'load_policy':chosen[0]['load_policy'],'transactions_per_corner':chosen[0]['full_transactions_per_corner']})
    return rows,circuits


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['reference','reconciled','source-controls','dot-controls']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-plan',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous publications; choose a fresh output directory')
    paths={name:getattr(a,name.replace('-','_')) for name in ['reference','reconciled','source-controls','dot-controls']}
    datasets={k:json.loads(v.read_text()) for k,v in paths.items()}
    source_plan=json.loads(a.source_plan.read_text())
    if sha(a.source_plan)!=datasets['source-controls']['plan_sha256']:
        raise ValueError('Source-control plan identity differs')
    if any(source_plan['policies'][k]!=v for k,v in {
            'load_policy':'reconcile-final','placement_policy':'ungrouped',
            'feedback_policy':'explicit-cuts','utilization':.5}.items()):
        raise ValueError('Unexpected source-control physical policy')
    paths['source-plan']=a.source_plan
    preset_hashes={}
    for design,*rest in SPECS:
        manifest=json.loads((ROOT/'designs'/design/'design.json').read_text())
        for backend in BACKENDS:
            key='flaxc_source' if backend=='flaxc' else 'balsa_source'
            base=ROOT/'third_party/balsa' if backend!='flaxc' and manifest['balsa_source_root']=='balsa' else ROOT
            preset_hashes[design,backend]=sha(base/manifest[key])
    rows,circuits=select(datasets,preset_hashes)
    supplemental=[]
    for r in datasets['source-controls']['rows']:
        if r['profile']!='preset':supplemental.append(dict(r,cohort='source-controls'))
    for r in datasets['dot-controls']['rows']:
        if r['profile']=='unrolled-multiply':supplemental.append(dict(r,cohort='dot-controls'))
    for r in supplemental:
        if r['status']!=GOOD and any(r.get(k) is not None for k in ['area_mm2','power_uw','active_cells']):
            raise ValueError('Unqualified supplemental row contains primary metrics')
    complete={c['design'] for c in circuits}
    incomplete=[r for r in datasets['reference']['rows'] if r['design'] not in complete]
    data={'scope':'Current selected preset comparisons; previously independently qualified, not newly rerun. Mixed declared load policies, clamping accepted; modeled power, not signoff.',
          'producer_sha256':sha(Path(__file__)),
          'preset_source_sha256':{d:{b:preset_hashes[d,b] for b in BACKENDS} for d,*rest in SPECS},
          'inputs':{k:{'file':'inputs/'+k+'.json','sha256':sha(v)} for k,v in paths.items()},
          'selection':'Explicit circuit-to-cohort mapping; one complete preset triple per circuit, no source-variant substitution or best-metric selection',
          'rows':rows,'circuits':circuits,'supplemental':supplemental,'incomplete':incomplete}
    a.output.mkdir(parents=True);(a.output/'inputs').mkdir()
    for key,path in paths.items():shutil.copy2(path,a.output/'inputs'/(key+'.json'))
    (a.output/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    fields=['design','backend','status','profile','cohort','load_policy','utilization','investigation','active_cells','area_mm2','power_uw','full_transactions_per_corner']
    with (a.output/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)
    by={(r['design'],r['backend']):r for r in rows}
    lines=['# Current completed physical comparisons — 2 December 2026','',
           '**Nine circuits / 27 selected implementations pass in all three flows.** This view includes the later qualified GCD results. Historical snapshots are preserved. No EDA jobs were run to make this report.','',
           '[CSV](results.csv) · [Selection and provenance](results.json) · [Area plot](figures/01_active_area.png) · [Power plot](figures/02_modeled_power.png) · [Qualification/investigation plot](figures/03_qualification_status.png)','',
           'Each measurement cell below is **active area mm² / modeled µW / active cell count**. PASS includes DRC/connectivity/electrical, expected-output and protocol replay at all three routed corners, covered activity/power and known load-input states, under the accepted negative-delay-clamping assumption. This consolidates saved qualification; it does not perform fresh raw-artifact qualification.','',
           '**✓ Investigated** means traced component costs or a controlled physical experiment helps explain differences. It does not mean the entire gap is causally explained or an optimization saving proved. **Partial** means initial source/inventory observations or flow qualification, with synthesis-method attribution still incomplete.','',
           '| Circuit | Balsa bundled | Balsa DR | FlaxC DR | Difference investigation |',
           '|---|---:|---:|---:|---|']
    for c in circuits:
        vals=[f"{by[c['design'],b]['area_mm2']:.5f} / {by[c['design'],b]['power_uw']:.2f} / {by[c['design'],b]['active_cells']:,}" for b in BACKENDS]
        marker='✓ Investigated' if c['investigation']=='investigated' else 'Partial'
        lines.append('| '+c['design']+' | '+' | '.join(vals)+' | '+marker+' |')
    lines+=['','## What the investigations establish','',
            '| Circuit | Evidence | Scope |','|---|---|---|']
    for c in circuits:lines.append(f"| {c['design']} | [Investigation]({c['evidence']}) | {c['note']} |")
    lines+=['','## Which runs are selected','',
            'All use explicit feedback cuts and ungrouped placement. The table mixes explicitly declared load-policy cohorts; it is not a claim that all nine ran under reconcile-final. Preset sources remain unchanged. IIR/accumulator use the fresh preset controls, not the optimized FlaxC variants. Within each circuit, all three selected flows use the same load policy and fixture.','',
            '| Circuits | Cohort | Load policy | Initial utilization |','|---|---|---|---|',
            '| threshold, decision tree, quadratic, iterative dot | Final corrected reference | rebuild-final | 50% |',
            '| count10b | Final corrected reference | rebuild-final | 45% |',
            '| pingpong, GCD | Qualified loading controls | reconcile-final | 50% |',
            '| IIR, accumulator | Qualified source-control preset baselines | reconcile-final | 50% |','',
            'Exact input JSON snapshots and byte hashes are packaged under inputs/. The reference input is the finalized 28/33 cohort, not an earlier branch progress snapshot. Library views, driver/loading and active-constraint identities are checked across cohorts; per-circuit full and measured vectors match across its three flows.','',
            'Source arithmetic architecture and native handshake/indication responsibilities can differ. Quadratic and the selected dot use iterative Balsa versus native FlaxC multiplication. Power is nominal library/extracted-RC modeled power on 64 synthetic measured operations after explicit warmup, not silicon/peak power. No qualified delay, bending, analog or full physical/timing signoff is implied.','',
            '## Additional implementations, not extra complete three-flow circuits','',
            '| Circuit | Flow | Source profile | Area mm² | Modeled µW | Status |','|---|---|---|---:|---:|---|']
    for r in supplemental:
        good=r['status']==GOOD
        lines.append('| '+' | '.join([r['design'],r['backend'],r['profile'],f"{r['area_mm2']:.5f}" if good else '—',f"{r['power_uw']:.2f}" if good else '—','PASS' if good else r['status']])+' |')
    lines+=['','The expanded bundled Balsa dot qualifies; expanded DR fails DRC with three shorts and has no qualified physical metrics. Both pass structural tests. The separate five-row dot comparison preserves that distinction. FlaxC cleanup variants are additional design points, not silently substituted for presets.','',
            '## Incomplete circuit triples','',
            '| Circuit | Balsa bundled | Balsa DR | FlaxC DR |','|---|---|---|---|']
    rest={(r['design'],r['backend']):r for r in incomplete}
    for design in dict.fromkeys(r['design'] for r in incomplete):
        lines.append('| '+design+' | '+' | '.join('PASS' if rest[design,b]['status']==GOOD else rest[design,b]['status'] for b in BACKENDS)+' |')
    lines+=['','ALU Balsa DR and cubic Balsa DR failed DRC. Cubic FlaxC was rejected for connectivity-report dangling-wire warnings, not reported opens. Original GCD failures remain in the reference snapshot; the newer complete GCD cohort is used above.','',
            '## Reproduce the reporting, without EDA','',
            'From the repository root, choose a fresh output directory:','', '```bash',
            'python3 flow/current_comparison.py '+chr(92),
            '  --reference published-results/current-comparison-2026-12-02/inputs/reference.json '+chr(92),
            '  --reconciled published-results/current-comparison-2026-12-02/inputs/reconciled.json '+chr(92),
            '  --source-controls published-results/current-comparison-2026-12-02/inputs/source-controls.json '+chr(92),
            '  --source-plan published-results/current-comparison-2026-12-02/inputs/source-plan.json '+chr(92),
            '  --dot-controls published-results/current-comparison-2026-12-02/inputs/dot-controls.json '+chr(92),
            '  --output runs/new-current-comparison',
            'python3 flow/current_comparison_plots.py runs/new-current-comparison/results.json '+chr(92),
            '  --output runs/new-current-comparison/figures','```','',
            'Plots require NumPy/Matplotlib. Raw waveforms/databases, installed tools, PDKs and machine paths are not bundled. Historical 01_active_area.png files remain snapshots; use this directory for the consolidated current comparison.']
    (a.output/'README.md').write_text('\n'.join(lines)+'\n')
    print('Consolidated',len(circuits),'complete circuits;',len(rows),'qualified preset implementations')


if __name__=='__main__':main()
