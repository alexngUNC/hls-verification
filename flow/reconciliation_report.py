#!/usr/bin/env python3
"""Compare qualified reconciliation controls with immutable bulk-load parents.

Connectivity/size matching does not prove identical initial physical placement.
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

from methodology_report import command_hash

ROOT=Path(__file__).resolve().parent.parent
GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def rows(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))


def facts(run):
    c=json.loads((run/'configuration.json').read_text());policy=c['load_policy']
    before={'rebuild-final':'rebuild','reconcile-final':'reconcile/before'}[policy]
    root=run/'out/load-policy';view=json.loads((root/'import/load-plan.json').read_text())
    graph=lambda p:fingerprint(sorted(tuple(sorted(r.items())) for r in rows(p)))
    loads=Counter((r['net'],r['cell'],r['pin']) for r in rows(root/'postroute/load-plan.tsv'))
    runtime=dict(re.findall(r'^set (FLX_DRIVER|FLX_OUTPUT_LOAD_PF|FLX_MINLOAD) ([^\n]+)$',(run/'flow/runtime.tcl').read_text(),re.M))
    if len(runtime)!=3:raise ValueError('Missing driver/load policy')
    manifest=json.loads((run.parent.parent/'manifest.json').read_text())
    return {'source':c['source_sha256'],'mapping':sha(run/'flow/cells_g3sc.v'),
            'constraints':command_hash(run/'flow/constraints.sdc','#'),
            'library_views':sorted((Path(p).name,h) for p,h in view['hashes'].items() if p.endswith('.lib')),
            'utilization':c['initial_utilization'],'feedback':c['feedback_policy'],
            'placement_policy':c['placement_policy'],'eval_style':c.get('flaxc_eval_style'),
            'purpose':c['purpose'],'external_environment':runtime,
            'compiler_pins':fingerprint(manifest['compiler_pins']),
            'optional_espresso_available':c.get('optional_espresso_available') if c['backend']!='flaxc' else None,
            'full_fixture':sha(run/'vectors.json'),
            'pre_pin_graph':graph(root/before/'physical-pins.tsv'),
            'pre_ports':graph(root/before/'primary-ports.tsv'),
            'desired_load_multiset':fingerprint(sorted((list(k),v) for k,v in loads.items()))}


def mismatches(parent,candidate):
    return [key for key in sorted(set(parent)|set(candidate)) if parent.get(key)!=candidate.get(key)]


def paired_metrics(parent,candidate,controls_match):
    """Publish a delta only for qualified rows with matching logical controls."""
    if not controls_match or parent['status']!=GOOD or candidate['status']!=GOOD:return {}
    result={}
    for key in ('area_mm2','power_uw','active_cells','load_cells'):
        old,new=parent[key],candidate[key]
        result['parent_'+key]=old
        result['delta_'+key]=new-old
        result['delta_'+key+'_percent']=100*(new-old)/old if old else None
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('collection',type=Path);p.add_argument('--parent-root',type=Path,required=True)
    p.add_argument('--parent-plan',default='docs/reference-v2-plan.json')
    p.add_argument('--parent-study',default='runs/reference-v2-20261201/status.json')
    p.add_argument('--parent-results',default='published-results/reference-v2-2026-12-01/results.json')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve earlier control analyses')
    data=json.loads((a.collection/'results.json').read_text());plan=a.parent_root/a.parent_plan;study=a.parent_root/a.parent_study
    parents={e['design']:e for e in json.loads(plan.read_text())['designs']}
    parent_results=a.parent_root/a.parent_results
    baseline={(r['design'],r['backend']):r for r in json.loads(parent_results.read_text())['rows']}
    states={(r['design'],r['backend']):r['status'] for r in json.loads(study.read_text())['cases']};result=[]
    for r in data['rows']:
        item={k:r[k] for k in ('design','backend','status')}
        if r['status']!=GOOD:item['issue']=r.get('issue','Not qualified');result.append(item);continue
        old=a.parent_root/'runs/demos'/parents[r['design']]['run_id']/r['design']/r['backend'];new=ROOT/r['run_relative']
        pc=json.loads((old/'configuration.json').read_text());nc=json.loads((new/'configuration.json').read_text())
        if pc['load_policy']!='rebuild-final' or nc['load_policy']!='reconcile-final':raise ValueError('Wrong policy pair')
        parent,candidate=facts(old),facts(new);different=mismatches(parent,candidate)
        receipt=json.loads((new/'out/load-policy/reconcile/final/evidence.json').read_text())
        item.update(parent_status=states[r['design'],r['backend']],controlled_logical_inputs_match=not different,
                    mismatched_controls=different,identical_starting_placement_verified=False,
                    candidate_area_mm2=r['area_mm2'],candidate_power_uw=r['power_uw'],
                    load_actions=receipt['counts'],parent_inputs=parent,candidate_inputs=candidate,
                    hashes={'parent_configuration':sha(old/'configuration.json'),'candidate_configuration':sha(new/'configuration.json'),
                            'candidate_native_graph_receipt':sha(new/'out/load-policy/reconcile/final/evidence.json')})
        parent_row=baseline[r['design'],r['backend']]
        if parent_row['status']==GOOD:
            if item['parent_status']!='PASS':raise ValueError('Qualified parent contradicts study state')
            if a.parent_root/parent_row['run_relative']!=old:raise ValueError('Parent measurement uses a different run')
            if parent_row['hashes']['configuration']!=sha(old/'configuration.json') or parent_row['hashes']['routed_netlist']!=sha(old/'out'/(pc['top']+'_gen3_pnr.v')):
                raise ValueError('Parent configuration/netlist changed since qualification')
        item.update(paired_metrics(parent_row,r,not different))
        result.append(item)
    evidence={'scope':'Qualified outcomes with matched semantic controls and final load multiset; identical initial placement/routing is not established; finite replay with clamping and modeled power',
              'producer_sha256':sha(Path(__file__)),'collection_sha256':sha(a.collection/'results.json'),
              'parent_plan_sha256':sha(plan),'parent_study_sha256':sha(study),'rows':result}
    evidence['parent_results_sha256']=sha(parent_results)
    a.output.mkdir(parents=True);(a.output/'comparison.json').write_text(json.dumps(evidence,indent=2)+'\n')
    text=['# Reconciliation controls','',evidence['scope'],'',
          '| Circuit | Flow | Candidate | Parent | Logical inputs / final loads match | Area mm² | Modeled µW |',
          '|---|---|---|---|---|---:|---:|']
    for r in result:
        good=r['status']==GOOD
        text.append('| '+' | '.join([r['design'],r['backend'],'QUALIFIED' if good else r['status'],r.get('parent_status','—'),
                    str(r.get('controlled_logical_inputs_match','—')),f"{r['candidate_area_mm2']:.5f}" if good else '—',
                    f"{r['candidate_power_uw']:.5f}" if good else '—'])+' |')
    text+=['','## Paired changes from qualified bulk-rebuild parents','',
           '| Circuit | Flow | Area change | Modeled power change | Active cell change |',
           '|---|---|---:|---:|---:|']
    for r in result:
        if 'parent_area_mm2' in r:
            text.append(f"| {r['design']} | {r['backend']} | {r['delta_area_mm2_percent']:+.4f}% | {r['delta_power_uw_percent']:+.4f}% | {r['delta_active_cells']:+d} |")
    text+=['','Deltas require qualified parent and candidate rows plus matching recorded controls. A previously rejected parent has no qualified physical metrics. Matching input graphs and desired cells does not prove identical starting placement or isolate a unique cause for a changed routing outcome. No native failure is waived.']
    (a.output/'README.md').write_text('\n'.join(text)+'\n')
    print('Compared',len(result),'control outcomes; matching qualified cases',sum(r.get('controlled_logical_inputs_match',False) for r in result))


if __name__=='__main__':main()
