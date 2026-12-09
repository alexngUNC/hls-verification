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
SELECTED_PROFILES={('iir8','flaxc'):'direct-fields',('accumulator8','flaxc'):'direct-fields'}
RESEARCH='../../'  # Paths from the generated report to in-repository evidence.
METHOD_SUMMARY=[
    '', '## Concise method differences and affected circuits', '',
    'These describe the tested compiler versions and cell mappings. Circuit labels distinguish general applicability from examples with traced physical costs; a cited mechanism does not explain every circuit\'s entire area/power gap.', '',
    '- **Data encoding — all nine circuits.** Bundled Balsa uses one data wire per bit plus handshake/timing control; both DR flows use true/false rails and validity/completion logic. Encoding is a separate comparison factor from compiler lowering, and the bundled target\'s conservative delay margin is not an intrinsic language cost. [Encoding/template audit](../../docs/REFERENCE-ANALYSIS.md#mechanisms-shared-across-circuits); [bundled acknowledgement-margin investigation](../../docs/METHODOLOGY-AUDIT.md#another-inherited-fix-to-qualify-bundled-write-acknowledgement).',
    '- **Write-completion sharing — multiple-write-site circuits; traced in count10b, IIR and accumulator.** Balsa shares stored-data completion through a variable interface; FlaxC builds checks per write site. This contributes additional mapped completion circuitry in those examples, but is not a universal penalty: pingpong has equal completion-AND counts. [Matched-counter trace](../../docs/COUNTER-WRITE-COMPLETION.md#confirmed-mechanism); [cross-circuit accounting](../../docs/COMPLETION-ACROSS-CIRCUITS.md); [IIR/accumulator controls]('+RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md).',
    '- **Completion-tree structure — DR designs with multi-bit completion; directly traced in count10b, IIR and accumulator.** Balsa uses mixed C2/C3 joins; FlaxC uses binary C2 trees. Tree arity and mapped cell costs affect area; total join-area differences also include write sharing and selector costs. [Counter tree trace](../../docs/COUNTER-WRITE-COMPLETION.md#completion-tree-arity-is-another-explicit-method-choice); [accumulator join accounting]('+RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#write-completion-and-join-organization-explain-real-residual-costs).',
    '- **Branch-selection storage — conditional circuits; quantified in IIR and accumulator, also observed in decision_tree8.** FlaxC explicitly captures branch decisions. Normalized IIR/accumulator each retain four additional selector bits versus Balsa; their complete isolated physical cost has not been measured. [Normalized storage/completion investigation]('+RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#a-real-method-difference-remains-after-removing-copied-fields); [decision-tree selector inventory](../../docs/COMPLETION-ACROSS-CIRCUITS.md#decision-tree-computational-c3-templates-dominate-another-cost-location).',
    '- **Datapath construction and simplification — all arithmetic/logic designs; strongest traced example is decision_tree8.** FlaxC builds and simplifies AIG expression networks; Balsa uses handshake operator templates, including state-holding DR evaluation structures. The decision-tree audit locates substantial computational C3 area; distinct indication/settling assumptions and preservation policy remain relevant. [Decision-tree cost trace](../../docs/COMPLETION-ACROSS-CIRCUITS.md#decision-tree-computational-c3-templates-dominate-another-cost-location); [same-source FlaxC DR/DIMS investigation](../../docs/METHODOLOGY-AUDIT.md#same-source-indication-experiment-a-real-method-cost).',
    '- **Multiplication support and architecture — dot4_stream and quadratic; cubic is also affected but is outside the completed triples.** FlaxC automatically lowers runtime `*`; this Balsa compiler requires a supplied multiplier implementation. Dot is the physical architecture-control case: expanded bundled Balsa qualifies, while expanded DR fails DRC, leaving the matched DR/DR physical comparison incomplete. [Five-implementation dot comparison]('+RESEARCH+'published-results/dot-multiplier-architecture-2026-12-02/README.md); [dot architecture investigation and source links]('+RESEARCH+'docs/DOT-MULTIPLIER-ARCHITECTURE.md); [source architecture audit](../../docs/SOURCE-ARTIFACT-AUDIT.md#arithmetic-architecture-and-width).',
    '- **Native input protocol — all selected circuit interfaces; explicitly examined in IIR/accumulator and the shared adapter.** Tested Balsa inputs request data; FlaxC accepts pushed data and acknowledges it. Adapters equalize transactions outside the mapped DUT; the isolated area/power effect of these different hardware responsibilities remains unmeasured. [Interface/protocol investigation]('+RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md#remaining-comparison-factors-and-next-experiments).',
    '', 'Two qualifications:', '',
    '- **Source-copy optimization — IIR and accumulator.** Copy-free FlaxC results and original results are both retained; the selected source profiles are stated above. Both compilers can retain explicit copies; only FlaxC\'s removal savings have been physically measured. This is an optimization opportunity, not an established disadvantage unique to one compiler. [Qualified source-control evidence](../../docs/SOURCE-ARTIFACT-AUDIT.md#qualified-iir-source-effect); [Balsa compilation-probe qualification](../../docs/PHYSICAL-DIFFERENCES-SUMMARY.md#concise-synthesis-method-differences).',
    '- **APR policies and cell mapping — all circuits.** Treat them as declared implementation conditions. Pingpong isolates major flow artifacts, and pingpong/GCD loading controls test reconciliation; neither all current mapping costs nor layout-policy effects are intrinsic HLS-method costs. [Methodology investigation](../../docs/METHODOLOGY-AUDIT.md); [preservation-policy trace](../../docs/METHODOLOGY-AUDIT.md#preserving-structure-is-an-inherited-policy-not-an-sdf-repair); [qualified loading controls]('+RESEARCH+'published-results/reconciliation-controls-2026-12-02/README.md).',
]
SPECS=[
 ('threshold8','reference','partial','Completion-AND inventory is traced (50 Balsa DR / 60 FlaxC); full physical-gap attribution is incomplete.','../../docs/COMPLETION-ACROSS-CIRCUITS.md'),
 ('iir8','source-controls','investigated','Verified copy removal plus completion sharing, selector storage and join-cost tracing; copy-free and original results are preserved with explicit source profiles.',RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md'),
 ('accumulator8','source-controls','investigated','Verified unused-write/copy removal plus completion and tree-arity accounting; current component costs are not promised savings.',RESEARCH+'docs/PHYSICAL-SOURCE-CONTROL-ANALYSIS.md'),
 ('count10b','reference','investigated','Original-preset inventory plus separate source-matched counter controls trace write completion and tree arity; variant counts differ from the preset.','../../docs/COUNTER-WRITE-COMPLETION.md'),
 ('pingpong','reconciled','investigated','Controlled feedback/loading/placement and FlaxC DR/DIMS experiments identify flow/mapping/indication effects; residual method costs remain.','../../docs/METHODOLOGY-AUDIT.md'),
 ('decision_tree8','reference','investigated','Computational C3 hierarchy is bound to native area versus an AIG-based implementation; equivalent replacement savings are unproved.','../../docs/COMPLETION-ACROSS-CIRCUITS.md#decision-tree-computational-c3-templates-dominate-another-cost-location'),
 ('quadratic','reference','partial','Source inspection identifies iterative Balsa squaring versus FlaxC native multiplication; no architecture-matched physical control.','../../docs/PHYSICAL-DIFFERENCES-SUMMARY.md'),
 ('dot4_stream','reference','investigated','Additional expanded bundled Balsa control quantifies architecture cost; expanded DR fails DRC, so matched DR/DR physical comparison remains incomplete.',RESEARCH+'docs/DOT-MULTIPLIER-ARCHITECTURE.md'),
 ('gcd8','reconciled','partial','New loading-policy cohort fully qualifies; higher-level attribution of the remaining HLS-method area/power gap is pending.',RESEARCH+'published-results/reconciliation-controls-2026-12-02/README.md#gcd8'),
]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def source_links(design, profiles=None):
    manifest=json.loads((ROOT/'designs'/design/'design.json').read_text())
    balsa=manifest['balsa_source']
    if manifest['balsa_source_root']=='balsa':balsa='third_party/balsa/'+balsa
    flaxc=(f'designs/{design}/variants/direct-fields.flx'
           if (profiles or {}).get((design,'flaxc'))=='direct-fields' else manifest['flaxc_source'])
    return f"[Balsa](../../{balsa}) / [FlaxC](../../{flaxc})"


def index(data, profile=None):
    rows=[r for r in data['rows'] if profile is None or r.get('profile')==profile]
    by={(r['design'],r['backend']):r for r in rows}
    if len(by)!=len(rows):raise ValueError('Duplicate circuit/backend; select a source profile explicitly')
    return by


def select(datasets,preset_hashes=None,variant_hashes=None,profiles=None):
    profiles=SELECTED_PROFILES if profiles is None else profiles
    base=index(datasets['reference'])
    lookups={k:index(v,'preset' if k=='source-controls' else None) for k,v in datasets.items() if k!='dot-controls'}
    variants={(r['design'],r['backend'],r['profile']):r for r in datasets['source-controls']['rows']}
    if len(variants)!=len(datasets['source-controls']['rows']):raise ValueError('Duplicate source-control profile')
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
            profile=profiles.get((design,backend),'preset')
            row=dict(variants[design,backend,profile] if profile!='preset' else lookups[cohort][design,backend])
            if row['status']!=GOOD:raise ValueError('Incomplete selected triple: '+design+'/'+backend)
            expected=base[design,backend].get('source_sha256') or (preset_hashes or {}).get((design,backend))
            if expected is None:raise ValueError('Missing preset source provenance: '+design+'/'+backend)
            if profile!='preset':
                expected=(variant_hashes or {}).get((design,backend,profile))
                if expected is None:raise ValueError('Missing variant source provenance')
            if row['source_sha256']!=expected:raise ValueError('Selected source changed')
            if any(not math.isfinite(row[k]) or row[k]<=0 for k in ['area_mm2','power_uw','active_cells']):
                raise ValueError('Invalid qualified physical metric')
            row.update(cohort=cohort,profile=profile,investigation=investigation,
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
    p.add_argument('--original-presets',action='store_true',help='Reproduce the historical all-preset selection')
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
    variant_paths={(c['design'],c['backend'],c['profile']):c['source_override'] for c in source_plan['cases'] if c['source_override']}
    variant_hashes={key:sha(ROOT/path) for key,path in variant_paths.items()}
    profiles={} if a.original_presets else SELECTED_PROFILES
    rows,circuits=select(datasets,preset_hashes,variant_hashes,profiles)
    selected_keys={(r['design'],r['backend'],r['profile']) for r in rows}
    supplemental=[]
    for r in datasets['source-controls']['rows']:
        if (r['design'],r['backend'],r['profile']) not in selected_keys:supplemental.append(dict(r,cohort='source-controls'))
    for r in datasets['dot-controls']['rows']:
        if r['profile']=='unrolled-multiply':supplemental.append(dict(r,cohort='dot-controls'))
    for r in supplemental:
        if r['status']!=GOOD and any(r.get(k) is not None for k in ['area_mm2','power_uw','active_cells']):
            raise ValueError('Unqualified supplemental row contains primary metrics')
    complete={c['design'] for c in circuits}
    incomplete=[r for r in datasets['reference']['rows'] if r['design'] not in complete]
    data={'scope':'Current explicit source-profile comparisons; previously independently qualified, not newly rerun. Mixed declared load policies, clamping accepted; modeled power, not signoff.',
          'producer_sha256':sha(Path(__file__)),
          'preset_source_sha256':{d:{b:preset_hashes[d,b] for b in BACKENDS} for d,*rest in SPECS},
          'inputs':{k:{'file':'inputs/'+k+'.json','sha256':sha(v)} for k,v in paths.items()},
          'selection':'Explicit circuit/cohort/source-profile mapping; copy-free FlaxC IIR and accumulator unless original-presets requested; no best-metric selection',
          'selected_profiles':{d:{b:profiles.get((d,b),'preset') for b in BACKENDS} for d,*rest in SPECS},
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
           '[How functional verification works](../../docs/HOW-VERIFICATION-WORKS.md) explains the oracle, testbench, native handshakes and PASS criteria.','',
           '[Eight-circuit modeled response times](../response-times-2026-12-08/README.md) summarize saved routed simulations of the original preset sources, including copied-field FlaxC IIR/accumulator. They do not describe the newly selected copy-free variants; they include environment/protocol waits and are not qualified hardware speed measurements.','',
           '[Two-minute presentation guide and detailed explanations](../../docs/PRESENTING-AREA-POWER-RESPONSE.md) consolidate the principal causes of the area, power and response-time differences.','',
           'Each measurement cell below is **active area mm² / modeled µW / active cell count**. PASS includes DRC/connectivity/electrical, expected-output and protocol replay at all three routed corners, covered activity/power and known load-input states, under the accepted negative-delay-clamping assumption. This consolidates saved qualification; it does not perform fresh raw-artifact qualification.','',
           '**✓ Investigated** means traced component costs or a controlled physical experiment helps explain differences. It does not mean the entire gap is causally explained or an optimization saving proved. **Partial** means initial source/inventory observations or flow qualification, with synthesis-method attribution still incomplete.','',
           ('Original all-preset selection requested; no copy-free source substitutions.' if a.original_presets else 'Balsa bundled and Balsa DR use the same Balsa source; their encodings are selected during netlisting. Main FlaxC IIR/accumulator rows use the verified **direct-fields (copy-free)** variants; all other main rows retain their presets. Source links identify the exact selected implementations.'),'',
           '[Original all-preset table, data and figures](../original-presets-2026-12-02/README.md) preserve the previous comparison. Original copied-field rows also appear below. This source normalization removes a known authoring confound; arithmetic architecture and indication assumptions still differ.','',
           '| Circuit | Sources | Balsa bundled | Balsa DR | FlaxC DR | Difference investigation |',
           '|---|---|---:|---:|---:|---|']
    for c in circuits:
        vals=[f"{by[c['design'],b]['area_mm2']:.5f} / {by[c['design'],b]['power_uw']:.2f} / {by[c['design'],b]['active_cells']:,}" for b in BACKENDS]
        marker='✓ Investigated' if c['investigation']=='investigated' else 'Partial'
        lines.append('| '+c['design']+' | '+source_links(c['design'],profiles)+' | '+' | '.join(vals)+' | '+marker+' |')
    lines+=METHOD_SUMMARY
    lines+=['','## What the investigations establish','',
            '| Circuit | Evidence | Scope |','|---|---|---|']
    for c in circuits:lines.append(f"| {c['design']} | [Investigation]({c['evidence']}) | {c['note']} |")
    lines+=['','## Planned follow-up for partial investigations — deferred','',
            'These are proposed next steps, paused at the user\'s request. All three circuits already pass the declared three-flow physical/functional qualification; Partial refers to explaining their physical differences, not missing correctness checks. The goal is a supported explanation of the main costs, not attribution of every gate.','',
            '- **Threshold:** extend the saved-netlist/inventory audit to comparator logic, answer storage, selector state and completion trees. FlaxC has more completion ANDs but less total area, so that count alone does not explain the gap. Start with existing artifacts; a new APR run may not be necessary.','',
            '- **GCD:** check whether the unused op assignment and unused initialized state survive compilation, then trace subtraction/comparison templates, loop/branch storage and write completion into area. If unused work survives, verified cleanup variants can isolate its contribution. The successful load-policy experiment establishes physical robustness, not the cause of the remaining HLS-method gap.','',
            '- **Quadratic:** control the arithmetic architecture by adding an expanded Balsa implementation, as for dot, and inspect how each flow implements 3*x and constant/width simplification. Exhaustive numerical checks are practical for its 256 inputs; new qualified physical controls would then quantify the architecture effect.','',
            'Suggested order: threshold, GCD, then quadratic. The first two can begin with lightweight analysis; quadratic likely requires additional synthesis/APR. Savings claims require verified before/after controls. Ask before further substantial compute on the shared server; no new physical batch is authorized by this plan.']
    lines+=['','## Which runs are selected','',
            'All use explicit feedback cuts and ungrouped placement. The table mixes explicitly declared load-policy cohorts; it is not a claim that all nine ran under reconcile-final. Preset source files remain unchanged. IIR/accumulator use qualified source controls, with the selected source profiles identified above and in results.json. Within each circuit, all three selected flows use the same load policy and fixture.','',
            '| Circuits | Cohort | Load policy | Initial utilization |','|---|---|---|---|',
            '| threshold, decision tree, quadratic, iterative dot | Final corrected reference | rebuild-final | 50% |',
            '| count10b | Final corrected reference | rebuild-final | 45% |',
            '| pingpong, GCD | Qualified loading controls | reconcile-final | 50% |',
            ('| IIR, accumulator | Qualified all-preset controls | reconcile-final | 50% |' if a.original_presets else '| IIR, accumulator | Qualified Balsa presets / FlaxC direct-fields controls | reconcile-final | 50% |'),'',
            'Exact input JSON snapshots and byte hashes are packaged under inputs/. The reference input is the finalized 28/33 cohort, not an earlier branch progress snapshot. Library views, driver/loading and active-constraint identities are checked across cohorts; per-circuit full and measured vectors match across its three flows.','',
            'Source arithmetic architecture and native handshake/indication responsibilities can differ. Quadratic and the selected dot use iterative Balsa versus native FlaxC multiplication. Power is nominal library/extracted-RC modeled power on 64 synthetic measured operations after explicit warmup, not silicon/peak power. No qualified delay, bending, analog or full physical/timing signoff is implied.','',
            '## Additional implementations, not extra complete three-flow circuits','',
            '| Circuit | Flow | Source profile | Source code | Area mm² | Modeled µW | Status |','|---|---|---|---|---:|---:|---|']
    variants={(c['design'],c['backend'],c['profile']):c['source_override'] for c in source_plan['cases'] if c['source_override']}
    for r in supplemental:
        good=r['status']==GOOD
        path=(json.loads((ROOT/'designs'/r['design']/'design.json').read_text())['flaxc_source'] if r['profile']=='preset' and r['backend']=='flaxc' else 'designs/dot4_stream/variants/unrolled-multiply.balsa' if r['design']=='dot4_stream' and r['profile']=='unrolled-multiply' else variants[r['design'],r['backend'],r['profile']])
        if not (ROOT/path).is_file() or good and sha(ROOT/path)!=r['source_sha256']:
            raise ValueError('Variant source differs from qualified implementation')
        lines.append('| '+' | '.join([r['design'],r['backend'],r['profile'],f'[Source](../../{path})',f"{r['area_mm2']:.5f}" if good else '—',f"{r['power_uw']:.2f}" if good else '—','PASS' if good else r['status']])+' |')
    lines+=['','The expanded bundled Balsa dot qualifies; expanded DR fails DRC with three shorts and has no qualified physical metrics. Both pass structural tests. The separate [five-implementation dot comparison]('+RESEARCH+'published-results/dot-multiplier-architecture-2026-12-02/README.md) preserves that distinction. Selected implementations are identified in the main table; the remaining source profiles are preserved as separate design points.','',
            '## Incomplete circuit triples','',
            '| Circuit | Sources | Balsa bundled | Balsa DR | FlaxC DR |','|---|---|---|---|---|']
    rest={(r['design'],r['backend']):r for r in incomplete}
    for design in dict.fromkeys(r['design'] for r in incomplete):
        lines.append('| '+design+' | '+source_links(design)+' | '+' | '.join('PASS' if rest[design,b]['status']==GOOD else rest[design,b]['status'] for b in BACKENDS)+' |')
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
            'To reproduce the original all-preset selection instead, add `--original-presets` to the reporting command. The archived figures retain their original labels.','',
            'Plots require NumPy/Matplotlib. Raw waveforms/databases, installed tools, PDKs and machine paths are not bundled. Historical 01_active_area.png files remain snapshots; use this directory for the consolidated current comparison.']
    (a.output/'README.md').write_text('\n'.join(lines)+'\n')
    print('Consolidated',len(circuits),'complete circuits;',len(rows),'qualified selected implementations')


if __name__=='__main__':main()
