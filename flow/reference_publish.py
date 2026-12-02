#!/usr/bin/env python3
"""Package independently collected reference tables and per-circuit observations."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'
BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
LABELS=['Balsa bundled','Balsa DR','FlaxC DR']
SOURCE_NOTES={
 'count10b':'Original preset profiles are preserved: Balsa uses command scratch storage and parallel output/update; FlaxC uses sequential self-update. This is separate from the earlier matched-source counter experiment.',
 'cubic':'The source multiplier architectures differ: Balsa uses an explicit iterative helper, while FlaxC uses native arithmetic expressions. Both use Horner evaluation. This large architecture/indication/template mixture is not an intrinsic compiler ranking.',
 'dot4_stream':'Four streamed operand pairs feed one result. Balsa uses an explicit iterative multiplier helper; FlaxC uses native multiplication. Both reuse computation across pairs; different helper/control implementations remain source-architecture confounders.',
 'quadratic':'Balsa explicitly iterates its square helper; FlaxC uses native multiplication. Balsa is not inherently required to be bit serial. Match architecture before assigning the gap to HLS.',
 'threshold8':'Both compute the same runtime threshold/flag contract. Encoding, comparator templates, completion, storage and target mappings remain candidate causes; per-instance attribution has not been completed for this new case.',
 'iir8':'Both implement clear/load/half-sum-update/hold, but FlaxC explicitly copies sample/mode out of cmd while Balsa directly reads request fields. The compiled logical counts are 41 FlaxC register bits versus 27 Balsa variable bits (plus distinct control structures). Source-copy and generated-selector contributions need separate controls. See the [source audit](../../docs/SOURCE-ARTIFACT-AUDIT.md); no isolated saving is claimed.',
 'accumulator8':'Both implement modulo-256 clear/load/add/hold. FlaxC copies a/b/op although b is never read after its write; Balsa directly accesses request fields. This authored-source difference needs a normalized control before treating the whole gap as a method cost. The activity includes add wraparound; see the [source audit](../../docs/SOURCE-ARTIFACT-AUDIT.md).' ,
 'alu8':'Both implement addition, absolute difference, XOR and minimum. The workload exercises every operation and both operand-order branches. Operator/completion and selection templates need separate attribution.',
 'gcd8':'Both use iterative Euclidean subtraction with zero/equal cases. Loop control, guard snapshots, read/write qualification and cell mapping can differ despite the same algorithm.',
 'decision_tree8':'Both implement the same eight-leaf decision tree with unequal logic-path depths. All leaves are exercised; this does not establish bending robustness or qualified path-delay comparisons.',
 'pingpong':'Two communicating processes implement a byte increment. Earlier controlled studies traced feedback-buffer and redundant-load artifacts; the existing corrected layout is reused here with a new explicitly covered workload.'}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('collection',type=Path);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--title',default='Corrected-flow physical reference');a=p.parse_args()
    if a.output.exists():p.error('Preserve earlier publications')
    data=json.loads((a.collection/'results.json').read_text())
    def clean(value):
        if isinstance(value,str):
            value=value.replace(str(ROOT)+'/','')
            if os.environ.get('FLX_PDK'):value=value.replace(os.environ['FLX_PDK'],'$FLX_PDK')
            return value
        if isinstance(value,list):return [clean(v) for v in value]
        if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
        return value
    data=clean(data);rows=data['rows'];a.output.mkdir(parents=True)
    snapshot=a.collection/'status-snapshot.json'
    if snapshot.exists():
        if hashlib.sha256(snapshot.read_bytes()).hexdigest()!=data['status_sha256']:raise ValueError('Selection snapshot hash changed')
        text=json.dumps(clean(json.loads(snapshot.read_text())),indent=2)+'\n'
        (a.output/'status-snapshot.json').write_text(text)
        data['curated_status_snapshot_sha256']=hashlib.sha256(text.encode()).hexdigest()
    (a.output/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    fields=sorted({k for r in rows for k in r if k not in ('hashes','activity_coverage','run_relative','cell_histogram','dedicated_load_histogram')})
    with (a.output/'results.csv').open('w') as f:w=csv.DictWriter(f,fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)
    passed=sum(r['status']==GOOD for r in rows);names=list(dict.fromkeys(r['design'] for r in rows));by={(r['design'],r['backend']):r for r in rows}
    pending=sum(r['status'] not in (GOOD,'PHYSICAL_FAILED','POWER_WORKLOAD_FAILED') for r in rows)
    progress=('Progress snapshot: '+str(pending)+' rows are still pending/unqualified; the live queue may be further ahead.' if pending else 'The run has completed; rejected rows, if any, remain excluded from primary metrics.')
    load_description={'rebuild-final':'reconstructed final dummy loads','reconcile-final':'reconciled final dummy loads (retaining exact matches)','incremental':'incremental dummy loads'}[data['policies']['load_policy']]
    text=['# '+a.title,'',f'**{passed}/{len(rows)} rows qualified.** Historical reference tables remain unchanged.', '', progress,
        '', '[CSV](results.csv) · [Evidence/provenance JSON](results.json) · [Rollout protocol](../../docs/REFERENCE-V2-ROLLOUT.md)',
        '', 'PASS requires the full independent functional fixture at all three routed corners, native electrical/geometry checks, retained cut-input SDF arcs, checked explicit nominal activity/power, identical cross-flow stimuli and known dummy-load input states during measurement. Finite tests are not formal proof.',
        '', 'Policies: explicit feedback cuts, '+load_description+', ungrouped placement. Preset sources are unchanged. Initial utilization is 50%, except 45% for all counter flows. Small physical jobs used two cores; larger jobs used four, sequentially at low priority.',
        '', 'Power uses 64 measured operations after explicit warmup, nominal 1.50 V / 25 C library/RC models, synthetic serial request/ack stimulus, 1,750 ns supplier response and 100,000 ns output hold. Branch/operation coverage is reported, not representative application activity. Negative-delay clamping remains accepted; analog, bending, full timing-model, peak-power, antenna and Calibre signoff are not claimed.',
        '', 'FlaxC uses its DR evaluation style with a documented internal-settling assumption. Balsa dual-rail templates use different indication structures. The DR label alone does not establish equivalent delay-insensitivity or bending robustness.',
        '', 'The historical reference mixed densities, hierarchy guides and older activity selection. Changes from that table combine several controls; they are not isolated loading-policy savings. Source multiplier architectures also differ. Do not present this as an intrinsic ranking of languages.',
        '', '| Circuit | Balsa bundled: area / µW / cells | Balsa DR: area / µW / cells | FlaxC DR: area / µW / cells |',
        '|---|---:|---:|---:|']
    for n in names:
        values=[]
        for b in BACKENDS:
            r=by[n,b];values.append(f"{r['area_mm2']:.5f} / {r['power_uw']:.2f} / {r['active_cells']:,}" if r['status']==GOOD else r['status'])
        text.append('| '+n+' | '+' | '.join(values)+' |')
    text+=['','Area is active standard-cell area in mm², excluding fillers; core/die outlines are separate fields in CSV/JSON.',
        '', '![Area](figures/01_active_area.png)','![Power](figures/02_modeled_power.png)','![Qualification](figures/03_qualification.png)']
    if all('delay_area_mm2' in r for r in rows if r['status']==GOOD):
        text+=['','![Area composition](figures/04_area_composition.png)']
    for n in names:
        text+=['','## '+n,'',SOURCE_NOTES[n],'',
               '| Flow | Active cells | Load cells | Area mm² | Modeled µW | Status |',
               '|---|---:|---:|---:|---:|---|']
        for b,label in zip(BACKENDS,LABELS):
            r=by[n,b]
            if r['status']==GOOD:text.append(f"| {label} | {r['active_cells']:,} | {r['load_cells']:,} | {r['area_mm2']:.5f} | {r['power_uw']:.5f} | PASS |")
            else:text.append('| '+label+' | — | — | — | — | '+r['status']+' |')
        issues=[label+': '+by[n,b]['issue'] for b,label in zip(BACKENDS,LABELS) if by[n,b].get('issue')]
        if issues:text+=['']+['- '+issue for issue in issues]
        qualified=[by[n,b] for b in BACKENDS if by[n,b]['status']==GOOD]
        if qualified:
            text+=['','Dedicated-load area shares: '+', '.join(LABELS[BACKENDS.index(r['backend'])]+f" {100*r['load_area_mm2']/r['area_mm2']:.1f}%" for r in qualified)+'. These are area shares, not power attribution.',
                   'Reconstructed dedicated-load leakage (µW): '+', '.join(LABELS[BACKENDS.index(r['backend'])]+f" {r['dedicated_load_leakage_uw']:.3f}" for r in qualified)+'. This is a Liberty/VCD model attribution, not independent analog measurement or total load-cell dynamic power.',
                   'Measured workload features: `'+json.dumps(qualified[0]['activity_coverage']['measured_features'],sort_keys=True)+'`.']
            if all('delay_area_mm2' in r for r in qualified):
                text+=['Protected delay cells / area share: '+', '.join(LABELS[BACKENDS.index(r['backend'])]+f" {r['delay_cells']} / {100*r['delay_area_mm2']/r['area_mm2']:.1f}%" for r in qualified)+'. These implement the existing bundled target margin, not an intrinsic language requirement or proven minimum.']
        if len(qualified)==3:
            b=by[n,'balsa-dual-rail'];f=by[n,'flaxc']
            text+=['',f"FlaxC/Balsa DR ratios: active area {f['area_mm2']/b['area_mm2']:.3f}×; modeled power {f['power_uw']/b['power_uw']:.3f}×. Remaining non-load areas: Balsa DR {b['area_mm2']-b['load_area_mm2']:.5f} mm²; FlaxC {f['area_mm2']-f['load_area_mm2']:.5f} mm².",
                   'The native mapped-before-constraints metrics and routed cell histograms in the evidence JSON locate costs before/after physical optimization. Higher-level ownership, decomposition and sizing still need tracing before attributing the whole difference to a compiler method.']
    text+=['','## Reproduce','',
        'Run the immutable plan and independent collection as described in the rollout protocol. To package a fresh validated collection and regenerate figures:',
        '', '```bash','source scripts/_env.sh','python3 flow/reference_publish.py runs/reference-v2-collection --output published-results/reference-v2-new',
        './scripts/plot-reference published-results/reference-v2-new/results.json --output published-results/reference-v2-new/figures','```',
        '', 'Use fresh output names. Raw native databases, PDK files, machine paths and waveforms remain outside Git. Failures and historical values are preserved.']
    (a.output/'README.md').write_text('\n'.join(text)+'\n')


if __name__=='__main__':main()
