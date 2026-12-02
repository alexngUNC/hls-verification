#!/usr/bin/env python3
"""Present qualified source-copy controls without conflating profiles or failures."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parent.parent
GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'


def index_rows(rows):
    by={(r['design'],r['backend'],r['profile']):r for r in rows}
    if len(by)!=len(rows):raise ValueError('Duplicate source profile would hide a result')
    for r in rows:
        if r['status']!=GOOD and any(r.get(k) is not None for k in ['area_mm2','power_uw','active_cells']):
            raise ValueError('Unqualified row contains primary metrics')
    return by


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('collection',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous publications')
    raw=json.loads((a.collection/'results.json').read_text())
    def clean(v):
        if isinstance(v,str):return v.replace(str(ROOT)+'/','')
        if isinstance(v,list):return [clean(x) for x in v]
        if isinstance(v,dict):return {k:clean(x) for k,x in v.items()}
        return v
    data=clean(raw);rows=data['rows'];by=index_rows(rows)
    a.output.mkdir(parents=True)
    snapshot=a.collection/'status-snapshot.json'
    if snapshot.exists():
        if hashlib.sha256(snapshot.read_bytes()).hexdigest()!=data['status_sha256']:raise ValueError('Selection snapshot changed')
        saved=json.dumps(clean(json.loads(snapshot.read_text())),indent=2)+'\n'
        (a.output/'status-snapshot.json').write_text(saved)
        data['curated_status_snapshot_sha256']=hashlib.sha256(saved.encode()).hexdigest()
    (a.output/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    fields=['design','backend','profile','status','mapped_before_constraints_cells','mapped_before_constraints_area_mm2',
            'active_cells','area_mm2','dedicated_load_cells','load_area_mm2','power_uw','dynamic_power_uw','leakage_power_uw','full_transactions_per_corner']
    with (a.output/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)
    text=['# Matched source-copy physical controls','',f"**{sum(r['status']==GOOD for r in rows)}/{len(rows)} rows independently qualified.**",'',
          '[CSV](results.csv) · [Evidence](results.json) · [Protocol](../../docs/SOURCE-COPY-CONTROLS.md)','',
          'PASS requires authorized sources, full independent expected-output replay at all three routed corners, native electrical/DRC/connectivity and graph/load checks, actual cut-input SDF arcs, covered nominal workload/power, and known dedicated-load input states. Finite tests with clamping; not formal, analog, bending, antenna or timing-model signoff.','',
          '| Circuit | Flow | Source profile | Before constraints: cells / mm² | Routed: cells / mm² | Modeled µW | Status |',
          '|---|---|---|---:|---:|---:|---|']
    for r in rows:
        good=r['status']==GOOD
        text.append('| '+' | '.join([r['design'],r['backend'],r['profile'],
                    f"{r['mapped_before_constraints_cells']} / {r['mapped_before_constraints_area_mm2']:.5f}" if good else '—',
                    f"{r['active_cells']} / {r['area_mm2']:.5f}" if good else '—',
                    f"{r['power_uw']:.5f}" if good else '—','PASS' if good else r['status']])+' |')
    text+=['','## Source effects within FlaxC','',
           '| Circuit / variant | Mapped area change | Routed area change | Modeled power change | Load-area change mm² |',
           '|---|---:|---:|---:|---:|']
    for r in rows:
        if r['backend']!='flaxc' or r['profile']=='preset':continue
        base=by.get((r['design'],'flaxc','preset'))
        if r['status']!=GOOD or not base or base['status']!=GOOD:continue
        delta=lambda key:100*(r[key]/base[key]-1)
        text.append(f"| {r['design']} / {r['profile']} | {delta('mapped_before_constraints_area_mm2'):+.2f}% | {delta('area_mm2'):+.2f}% | {delta('power_uw'):+.2f}% | {r['load_area_mm2']-base['load_area_mm2']:+.5f} |")
    text+=['','All variants retain the original contract and oracle. The IIR variant removes explicit field copies; the accumulator intermediate variant removes only the unread b write, then the direct variant removes remaining field copies. Existing compiler-generated selectors and self-update storage remain. Neither compiler was edited.','',
           'A mapped-area difference already exists before timing/APR optimization and therefore is not caused solely by routing scripts. The routed change includes sizing, dedicated loads and physical implementation consequences of that source change. Differences in percent between these stages are not an additive causal decomposition.','',
           'Compare normalized FlaxC against the matched Balsa presets to study remaining method/mapping costs; do not call a whole residual gap intrinsic to a language. Distinct indication/settling assumptions remain. Bundled Balsa also retains the physical target\'s fixed conservative write-acknowledgement delay margin; its cost is not an intrinsic language requirement.','',
           'Power is a nominal Liberty/extracted-RC estimate on 64 synthetic measured operations after explicit warmup, using identical stimuli and supplier/output timing. It is not representative application, peak or silicon power. Area excludes fillers. All rejected cases remain excluded from metrics; no density search or target-specific repairs.']
    (a.output/'README.md').write_text('\n'.join(text)+'\n')


if __name__=='__main__':main()
