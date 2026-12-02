#!/usr/bin/env python3
"""Independently qualify explicit source variants without weakening preset gates."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import os
from pathlib import Path
import re

from activity_contract import validate
from common.scripts.minimum_load import libraries
from execution import sha, verified_load_rebuild
from load_power_audit import audit
from methodology_report import command_hash
from power import prerequisites,parse_power,effective_activity
from reference_collect import verify_prepared_files
from report import area
from source_copy_study import freeze

ROOT=Path(__file__).resolve().parent.parent
GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'


def inventory(path):
    with path.open() as f:return sorted(tuple(sorted(r.items())) for r in csv.DictReader(f,delimiter='\t'))


def collect(plan_path,study):
    plan=json.loads(plan_path.read_text());raw=(study/'status.json').read_bytes();state=json.loads(raw)
    if state['plan_sha256']!=sha(plan_path) or state['frozen_inputs']!=freeze(plan):raise ValueError('Frozen inputs changed')
    expected={(c['run_id'],c['backend']):c for c in plan['cases']}
    if len(expected)!=len(plan['cases']) or {(c['run_id'],c['backend']) for c in state['cases']}!=set(expected) or len(state['cases'])!=len(expected):
        raise ValueError('Study case inventory changed')
    lib=Path(os.environ['FLX_PDK'])/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'
    _,areas=libraries([lib])[0];rows=[];controls={};stimuli={};views=None;constraints=None;environment=None
    for original in state['cases']:
        entry=expected[original['run_id'],original['backend']]
        if any(original[k]!=v for k,v in entry.items()):raise ValueError('Case contract changed')
        row={k:entry[k] for k in ['design','backend','profile','run_id']};row['status']=original['status']
        if original['status']!='PASS':row['issue']=original.get('issue','Not qualified');rows.append(row);continue
        run=ROOT/'runs/demos'/entry['run_id']/entry['design']/entry['backend']
        if ROOT/original['run_relative']!=run:raise ValueError('Wrong physical run')
        config=json.loads((run/'configuration.json').read_text());verify_prepared_files(run,config);verified_load_rebuild(run)
        if config['purpose']!='metrics' or config['initial_utilization']!=plan['policies']['utilization']:raise ValueError('Physical purpose/density changed')
        for key in ['feedback_policy','placement_policy','load_policy']:
            if config[key]!=plan['policies'][key]:raise ValueError('Physical policy changed')
        design=json.loads((ROOT/'designs'/entry['design']/'design.json').read_text())
        source=ROOT/(entry['source_override'] or design['flaxc_source' if entry['backend']=='flaxc' else 'balsa_source'])
        override=Path(config['source_override']).resolve() if config['source_override'] else None
        if config['source_sha256']!=sha(source) or override!=(source.resolve() if entry['source_override'] else None):raise ValueError('Unexpected source override')
        if sha(run/'vectors.json')!=sha(ROOT/design['vectors']):raise ValueError('Full oracle fixture changed')
        manifest=json.loads((run.parent.parent/'manifest.json').read_text())
        if manifest['compiler_pins']!=json.loads((ROOT/'toolchains.lock.json').read_text()):raise ValueError('Compiler pins changed')
        if entry['backend']=='flaxc' and config['flaxc_eval_style']!='dr':raise ValueError('Unexpected indication style')
        log=(run/'innovus-console.log').read_text()
        if 'HLS_GLOBAL_DRC_CLEANUP' in log or '-> guide column' in log or 'HLS_PLACEMENT_POLICY ungrouped' not in log:raise ValueError('Uncontrolled placement/cleanup')
        current=sorted((Path(k).name,v) for k,v in json.loads((run/'out/load-policy/import/load-plan.json').read_text())['hashes'].items() if k.endswith('.lib'))
        if len(current)!=3 or views is not None and current!=views:raise ValueError('PVT libraries differ')
        views=current
        active_constraints=command_hash(run/'flow/constraints.sdc','#')
        if constraints is not None and constraints!=active_constraints:raise ValueError('Constraints differ')
        constraints=active_constraints
        runtime=dict(re.findall(r'^set (FLX_DRIVER|FLX_OUTPUT_LOAD_PF|FLX_MINLOAD) ([^\n]+)$',(run/'flow/runtime.tcl').read_text(),re.M))
        if len(runtime)!=3 or environment is not None and runtime!=environment:raise ValueError('External driver/loading changed')
        environment=runtime
        backend_controls={'mapping':sha(run/'flow/cells_g3sc.v'),'espresso':config.get('optional_espresso_available')}
        if entry['backend'] in controls and controls[entry['backend']]!=backend_controls:raise ValueError('Mapping/optimizer environment differs')
        controls[entry['backend']]=backend_controls
        work=run/('power-'+plan['activity_label']);label='route-typical-activity-'+plan['activity_label']
        activity,vcd=prerequisites(run,label);power=json.loads((work/'evidence.json').read_text())
        if power['status']!='WORKLOAD_POWER_ESTIMATE' or power['activity_label']!=label or power['power_output_label']!=plan['activity_label']:raise ValueError('Power identity changed')
        execution=json.loads((work/'console.log.execution.json').read_text())
        if execution['exit_code'] or 'HLS_WORKLOAD_POWER_REPORT_DONE' not in (work/'console.log').read_text():raise ValueError('Native power did not finish')
        fixture=ROOT/entry['activity_vectors'];inputs=json.loads(fixture.read_text())
        if json.loads((run/'verification'/label/'activity-source.json').read_text())!=inputs:raise ValueError('Named activity fixture changed')
        coverage=validate(entry['design'],inputs,entry['warmup'])
        contract=ROOT/f"designs/{entry['design']}/activity-comparison-v2.contract.json"
        if coverage!=json.loads(contract.read_text()) or activity['transactions']!=entry['warmup']+64 or activity['activity_transactions']!=64 or activity['activity_warmup_transactions']!=entry['warmup']:raise ValueError('Coverage/warmup changed')
        pair=(sha(run/'verification/route-typical/vectors.hex'),sha(run/'verification'/label/'vectors.hex'))
        if entry['design'] in stimuli and stimuli[entry['design']]!=pair:raise ValueError('Paired stimulus differs')
        stimuli[entry['design']]=pair
        for field,path in [('report_sha256','reports/power.rpt'),('power_detail_sha256','power-detail.rpt'),('power_script_sha256','power.tcl')]:
            if power[field]!=sha(work/path):raise ValueError('Named power file changed')
        if power['activity_evidence_sha256']!=sha(run/'verification'/label/'evidence.json') or power['activity_sha256']!=sha(vcd):raise ValueError('Power activity changed')
        values=parse_power(work/'reports/power.rpt',work/'console.log',activity)
        if values!=power['values']:raise ValueError('Power totals changed')
        effective_activity((work/'power-detail.rpt').read_text());measured=area(run,areas)
        if not measured['native_inventory_crosschecked'] or measured['netlist_sha256']!=power['physical_netlist_sha256']:raise ValueError('Area/netlist crosscheck failed')
        if inventory(work/'physical-inventory.tsv')!=inventory(run/'power/physical-inventory.tsv'):raise ValueError('Named inventory changed')
        attribution=audit(run,lib,work.name)
        if attribution!=json.loads((work/'load-leakage.json').read_text()):raise ValueError('Known-load-state attribution changed')
        pre=run/'out/elaboration-instances.tsv'
        with pre.open() as stream:initial=list(csv.DictReader(stream,delimiter='\t'))
        if len({r['instance'] for r in initial})!=len(initial):raise ValueError('Duplicate elaborated instance')
        receipt=ROOT/original['workload_report_relative']
        if sha(receipt)!=original['workload_report_sha256']:raise ValueError('Workload receipt changed')
        w=json.loads(receipt.read_text())
        if w['vectors_sha256']!=sha(fixture) or len(w['results'])!=1 or w['results'][0]['hashes']['power_evidence']!=sha(work/'evidence.json'):raise ValueError('Workload receipt bound to another estimate')
        row.update(measured,status=GOOD,power_uw=values['total_w']*1e6,dynamic_power_uw=values['dynamic_w']*1e6,
                   mapped_before_constraints_cells=len(initial),
                   mapped_before_constraints_area_mm2=sum(areas[r['cell']] for r in initial)/1e6,
                   mapped_before_constraints_histogram=dict(Counter(r['cell'] for r in initial)),
                   leakage_power_uw=values['leakage_w']*1e6,dedicated_load_leakage_uw=attribution['load_leakage_uw'],
                   full_transactions_per_corner=len(json.loads((run/'vectors.json').read_text())),activity_coverage=coverage,
                   source_sha256=sha(source),run_relative=str(run.relative_to(ROOT)),
                   hashes={'configuration':sha(run/'configuration.json'),'power':sha(work/'evidence.json'),'elaboration_inventory':sha(pre),
                           'workload_receipt':sha(receipt),'full_vectors':pair[0],'activity_vectors':pair[1]})
        rows.append(row)
    return {'scope':'Explicit source controls; finite three-corner replay with clamping; modeled power, not physical signoff',
            'producer_sha256':sha(Path(__file__)),'plan_sha256':sha(plan_path),'status_sha256':hashlib.sha256(raw).hexdigest(),
            'area_library_sha256':sha(lib),'library_views':views,'constraints_sha256':constraints,'external_environment':environment,'rows':rows},raw


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('study',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous collection')
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(15)
    result,snapshot=collect(a.plan,a.study);a.output.mkdir(parents=True)
    (a.output/'status-snapshot.json').write_bytes(snapshot);(a.output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Independently qualified',sum(r['status']==GOOD for r in result['rows']),'of',len(result['rows']))


if __name__=='__main__':main()
