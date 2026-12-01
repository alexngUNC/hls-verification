#!/usr/bin/env python3
"""Independently qualify completed rows of the corrected reference rollout."""
import argparse
from collections import Counter
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re

from activity_contract import validate
from common.scripts.minimum_load import libraries
from execution import sha
from load_power_audit import audit
from power import prerequisites,parse_power,effective_activity
from reference_study import freeze
from report import area
from methodology_report import command_hash

ROOT=Path(__file__).resolve().parent.parent


def verify_prepared_files(run,config):
    if config.get('instance_specific_repair_lists') or config.get('drc_cleanup_passes',0):
        raise ValueError('Uncontrolled target repair configuration')
    for name,digest in config['hashes'].items():
        if sha(run/name)!=digest:raise ValueError('Prepared input changed: '+name)


def rejection_details(run):
    """Describe a retained rejection without promoting it to a qualified row."""
    path=run/'out/electrical.json'
    if not path.exists():return {}
    evidence=json.loads(path.read_text())
    geometry=evidence.get('geometry') or {}
    corners=evidence.get('corners',[])
    checks={k:bool(v) for k,v in geometry.items()}
    checks.update({r['corner']+'_electrical_limits_passed':r['electrical_limits_passed'] for r in corners})
    failed=[k for k,v in checks.items() if not v]
    return {'native_rejection':{'certificate_sha256':sha(path),'status':evidence['status'],
                                'checks':checks},
            'native_rejection_summary':'Native rejected checks: '+', '.join(failed) if failed else
                                       'See retained native certificate and stage log'}


def collect(plan_path,study):
    plan=json.loads(plan_path.read_text());state_raw=(study/'status.json').read_bytes();state=json.loads(state_raw)
    if state['plan_sha256']!=sha(plan_path) or state['frozen_inputs']!=freeze(plan):raise ValueError('Study inputs changed')
    lib=Path(os.environ['FLX_PDK'])/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'
    _,areas=libraries([lib])[0];rows=[];views=None;workloads={};mappings={};constraints=None;environment=None;espresso=None
    for original in state['cases']:
        row={k:original[k] for k in ['design','backend','status','utilization']}
        if original['status']!='PASS':
            row['issue']=original.get('issue','Not complete; no qualified primary metrics')
            if original['status']=='PHYSICAL_FAILED' and original.get('run_relative'):
                row.update(rejection_details(ROOT/original['run_relative']))
                if row.get('native_rejection_summary'):
                    row['issue']=row['native_rejection_summary']+'. Original stage diagnostic: '+row['issue']
            rows.append(row);continue
        entry=next(e for e in plan['designs'] if e['design']==row['design']);run=ROOT/original['run_relative']
        config=json.loads((run/'configuration.json').read_text())
        verify_prepared_files(run,config)
        for key,value in plan['policies'].items():
            if config.get(key)!=value:raise ValueError('Policy changed')
        if config['source_override'] or config['initial_utilization']!=entry['utilization']:raise ValueError('Source/density changed')
        design=json.loads((ROOT/'designs'/row['design']/'design.json').read_text())
        if config['source_sha256']!=sha(ROOT/design['flaxc_source' if row['backend']=='flaxc' else 'balsa_source']):raise ValueError('Preset source mismatch')
        if config.get('flaxc_eval_style') not in (None,'dr'):raise ValueError('Unexpected indication style')
        manifest=json.loads((ROOT/'runs/demos'/entry['run_id']/'manifest.json').read_text())
        if manifest['compiler_pins']!=json.loads((ROOT/'toolchains.lock.json').read_text()):raise ValueError('Compiler pins differ')
        current_constraints=command_hash(run/'flow/constraints.sdc','#')
        if constraints is not None and current_constraints!=constraints:raise ValueError('Active constraint policy differs')
        constraints=current_constraints
        runtime=dict(re.findall(r'^set (FLX_DRIVER|FLX_OUTPUT_LOAD_PF|FLX_MINLOAD) ([^\n]+)$',(run/'flow/runtime.tcl').read_text(),re.M))
        if len(runtime)!=3 or environment is not None and runtime!=environment:raise ValueError('External driver/load policy differs')
        environment=runtime
        if row['backend']!='flaxc':
            available=config['optional_espresso_available']
            if espresso is not None and espresso!=available:raise ValueError('Balsa expression optimization environment differs')
            espresso=available
        log=(run/'innovus-console.log').read_text()
        if 'HLS_GLOBAL_DRC_CLEANUP' in log:raise ValueError('Diagnostic routing cleanup executed')
        if 'HLS_PLACEMENT_POLICY ungrouped' not in log or '-> guide column' in log:raise ValueError('Hierarchy guides executed')
        current=sorted((Path(k).name,v) for k,v in json.loads((run/'out/load-policy/import/load-plan.json').read_text())['hashes'].items() if k.endswith('.lib'))
        if len(current)!=3 or views is not None and current!=views:raise ValueError('PVT libraries differ')
        views=current
        mapping=sha(run/'flow/cells_g3sc.v')
        if row['backend'] in mappings and mappings[row['backend']]!=mapping:raise ValueError('Mapping changed')
        mappings[row['backend']]=mapping
        work=run/('power-'+plan['activity_label']);power=json.loads((work/'evidence.json').read_text())
        label='route-typical-activity-'+plan['activity_label']
        activity,vcd=prerequisites(run,label)
        if power['activity_label']!=label or power['power_output_label']!=plan['activity_label']:raise ValueError('Named power changed')
        fixture=ROOT/entry['activity_vectors'];saved=run/'verification'/label/'activity-source.json'
        if json.loads(saved.read_text())!=json.loads(fixture.read_text()):raise ValueError('Measured source fixture changed')
        coverage=validate(row['design'],json.loads(fixture.read_text()),entry['warmup'])
        if coverage!=json.loads((ROOT/entry['activity_contract']).read_text()):raise ValueError('Activity semantic coverage changed')
        if activity['transactions']!=entry['warmup']+64 or activity['activity_transactions']!=64 or activity['activity_warmup_transactions']!=entry['warmup']:raise ValueError('Measured operation count changed')
        pair=(sha(run/'verification/route-typical/vectors.hex'),sha(run/'verification'/label/'vectors.hex'))
        if row['design'] in workloads and workloads[row['design']]!=pair:raise ValueError('Cross-flow stimulus differs')
        workloads[row['design']]=pair
        for field,path in [('report_sha256','reports/power.rpt'),('power_detail_sha256','power-detail.rpt'),('power_script_sha256','power.tcl')]:
            if power[field]!=sha(work/path):raise ValueError('Named power inputs changed')
        if power['activity_evidence_sha256']!=sha(run/'verification'/label/'evidence.json') or power['activity_sha256']!=sha(vcd):raise ValueError('Power activity changed')
        values=parse_power(work/'reports/power.rpt',work/'console.log',activity)
        if values!=power['values']:raise ValueError('Power totals changed')
        effective_activity((work/'power-detail.rpt').read_text())
        measured=area(run,areas)
        if not measured['native_inventory_crosschecked'] or measured['netlist_sha256']!=power['physical_netlist_sha256']:raise ValueError('Native area/netlist mismatch')
        def native(path):
            with path.open() as f:return sorted(tuple(sorted(r.items())) for r in csv.DictReader(f,delimiter='\t'))
        if native(work/'physical-inventory.tsv')!=native(run/'power/physical-inventory.tsv'):raise ValueError('Named physical inventory changed')
        attribution=audit(run,lib,work.name)
        saved_attr=json.loads((work/'load-leakage.json').read_text())
        if attribution!=saved_attr:raise ValueError('Known load-state attribution changed')
        with (run/'power/physical-inventory.tsv').open() as stream:
            inventory=list(csv.DictReader(stream,delimiter='\t'))
        active=[r for r in inventory if not r['cell'].startswith('FILL')]
        loads=[r for r in active if r['instance'].startswith('FLX_MINLOAD_')]
        pre=run/'out/elaboration-instances.tsv'
        pre_metrics={}
        if pre.exists():
            with pre.open() as stream:initial=list(csv.DictReader(stream,delimiter='\t'))
            if len({r['instance'] for r in initial})!=len(initial):raise ValueError('Duplicate mapped native instance')
            pre_metrics={'mapped_before_constraints_cells':len(initial),
                         'mapped_before_constraints_area_mm2':sum(areas[r['cell']] for r in initial)/1e6}
        row.update(pre_metrics,cell_histogram=dict(Counter(r['cell'] for r in active)),
                   dedicated_load_histogram=dict(Counter(r['cell'] for r in loads)))
        row.update(status='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION',area_mm2=measured['area_mm2'],active_cells=measured['active_cells'],
                   load_cells=measured['dedicated_load_cells'],load_area_mm2=measured['load_area_mm2'],delay_cells=measured['preserved_delay_cells'],
                   delay_area_mm2=measured['delay_area_mm2'],tie_cells=measured['tie_cells'],tie_area_mm2=measured['tie_area_mm2'],
                   core_area_mm2=measured['core_area_mm2'],die_area_mm2=measured['die_area_mm2'],
                   power_uw=values['total_w']*1e6,leakage_power_uw=values['leakage_w']*1e6,dynamic_power_uw=values['dynamic_w']*1e6,
                   dedicated_load_leakage_uw=attribution['load_leakage_uw'],remaining_leakage_uw=attribution['remaining_leakage_uw'],
                   modeled_energy_nj_per_operation=values['modeled_energy_j_per_operation']*1e9,
                   full_transactions_per_corner=len(json.loads((run/'vectors.json').read_text())),measured_activity_transactions=64,
                   source_sha256=config['source_sha256'],run_relative=original['run_relative'],activity_coverage=coverage,
                   hashes={'configuration':sha(run/'configuration.json'),'elaboration_inventory':sha(pre) if pre.exists() else None,
                           'power':sha(work/'evidence.json'),'area_inventory':sha(run/'power/physical-inventory.tsv'),
                           'named_inventory':sha(work/'physical-inventory.tsv'),'source_fixture':sha(fixture),
                           'routed_netlist':measured['netlist_sha256'],'mapping':mapping,'full_vectors':pair[0],'activity_vectors':pair[1]})
        rows.append(row)
    return {'scope':'Original presets with corrected policies; finite verification and explicit synthetic covered workloads; clamping accepted; modeled power; not an isolated language ranking or physical signoff',
            'producer_sha256':sha(Path(__file__)),'plan_sha256':sha(plan_path),'status_sha256':hashlib.sha256(state_raw).hexdigest(),'_status_snapshot_text':state_raw.decode(),
            'area_library_sha256':sha(lib),'policies':plan['policies'],'library_views':views,
            'active_constraints_sha256':constraints,'external_environment':environment,'optional_espresso_available':espresso,'rows':rows}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('study',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous collections')
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(15)
    result=collect(a.plan,a.study);a.output.mkdir(parents=True)
    snapshot=result.pop('_status_snapshot_text')
    (a.output/'status-snapshot.json').write_text(snapshot)
    (a.output/'results.json').write_text(json.dumps(result,indent=2)+'\n')
    fields=sorted({k for r in result['rows'] for k in r if k not in ('hashes','activity_coverage','run_relative','cell_histogram','dedicated_load_histogram')})
    with (a.output/'results.csv').open('w') as f:w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(result['rows'])
    print('Independently revalidated',sum(r['status']=='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION' for r in result['rows']),'of',len(result['rows']))
