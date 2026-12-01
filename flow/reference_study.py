#!/usr/bin/env python3
"""Sequential, resumable rollout of an explicit physical-comparison plan.

Never repairs a failed target or chooses a better density automatically. Native
runners enforce shared locks, affinity, low priority and independent watchdogs.
"""
import argparse
import csv
import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

from activity_contract import validate as activity_coverage
from execution import assert_no_native_job, lock_directory, sha

ROOT=Path(__file__).resolve().parent.parent
BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
TERMINAL={'PASS','PHYSICAL_FAILED','POWER_WORKLOAD_FAILED'}


def freeze(plan):
    files=[ROOT/'toolchains.lock.json',ROOT/'flow/designs.json',ROOT/'scripts/cli.py',
           ROOT/'flow/activity_contract.py',ROOT/'flow/workload.py',ROOT/'flow/load_power_audit.py']
    files += [ROOT/'flow'/name for name in ['prepare.py','verify.py','power.py','pipeline.py','execution.py','feedback_audit.py']]
    files += [p for p in (ROOT/'flow/common').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    files += [p for p in (ROOT/'flow/backends').rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    for entry in plan['designs']:
        d=json.loads((ROOT/'designs'/entry['design']/'design.json').read_text())
        files += [ROOT/'designs'/entry['design']/'design.json']
        files += [ROOT/d[k] for k in ['balsa_source','flaxc_source','vectors']]
        files += [ROOT/entry['activity_vectors'],ROOT/entry['activity_contract']]
    return {str(p.relative_to(ROOT)):sha(p) for p in sorted(set(files))}


def write(state,out):
    state['updated_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    temp=out/'status.tmp';temp.write_text(json.dumps(state,indent=2)+'\n');temp.replace(out/'status.json')
    fields=['design','backend','status','area_mm2','active_cells','load_cells','power_uw','utilization',
            'full_transactions_per_corner','measured_activity_transactions','issue']
    with (out/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(state['cases'])
    lines=['# Corrected-flow reference rollout','',state['status'],'',
        'Current action: '+state.get('current_action','none')+'.',
        'Finite verification; negative-delay clamping accepted; power is modeled. Pending/failure is not PASS.','',
        '| Circuit | Flow | Status | Active area mm² | Active cells | Load cells | Modeled µW |',
        '|---|---|---|---:|---:|---:|---:|']
    for c in state['cases']:
        vals=[c['design'],c['backend'],c['status']]+[str(c.get(k,'—')) for k in ['area_mm2','active_cells','load_cells','power_uw']]
        lines.append('| '+' | '.join(vals)+' |')
        if c.get('issue'):lines.append('\nFailure '+c['design']+'/'+c['backend']+': '+c['issue']+'\n')
    lines+=['','Area excludes fillers. Paired source architectures are the presets and may differ.',
        'Only a qualified physical/replay case receives area; only checked explicit activity/power receives the primary power value.',
        'Each activity contract records measured semantic features and warmup. These synthetic workloads are not application traces.',
        'Historical results remain separate. Density/placement changes prevent treating the entire rollout as a one-factor causal experiment.']
    (out/'RESULTS.md').write_text('\n'.join(lines)+'\n')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
    plan=json.loads(a.plan.read_text());out=a.output.resolve()
    if out.exists() and not a.resume:p.error('Preserve existing study; use --resume or a fresh directory')
    if a.resume and not (out/'status.json').exists():p.error('No study to resume')
    for e in plan['designs']:
        if not 1<=e['cpus']<=4:raise ValueError('Core limit exceeded')
        rows=json.loads((ROOT/e['activity_vectors']).read_text())
        coverage=activity_coverage(e['design'],rows,e['warmup'])
        if coverage!=json.loads((ROOT/e['activity_contract']).read_text()):raise ValueError('Activity contract changed')
    locks=lock_directory();lock=(locks/'reference-study.lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('Another reference rollout is active')
    assert_no_native_job(locks/'native-job.json')
    out.mkdir(parents=True,exist_ok=True)
    frozen=freeze(plan)
    if a.resume:
        state=json.loads((out/'status.json').read_text())
        if state['plan_sha256']!=sha(a.plan) or state['frozen_inputs']!=frozen:raise ValueError('Study inputs changed; choose a fresh study')
    else:
        state={'status':'RUNNING','plan_sha256':sha(a.plan),'producer_sha256':sha(Path(__file__)),
               'frozen_inputs':frozen,'policies':plan['policies'],'resource_approval':plan['resource_approval'],
               'cases':[{'design':e['design'],'backend':b,'status':'PENDING','utilization':e['utilization']} for e in plan['designs'] for b in BACKENDS]}
    write(state,out)
    for e in plan['designs']:
        cases=[c for c in state['cases'] if c['design']==e['design']]
        if all(c['status'] in TERMINAL for c in cases):continue
        if freeze(plan)!=frozen:raise ValueError('Study inputs changed during rollout; remaining jobs were not launched')
        batch=ROOT/'runs/demos'/e['run_id']
        state['current_action']=e['design']+' physical/full replay';write(state,out)
        command=[str(ROOT/'scripts/demo'),e['design'],'--flows','all','--through','power','--cpus',str(e['cpus']),
            '--utilization',str(e['utilization']),'--feedback-policy',plan['policies']['feedback_policy'],
            '--placement-policy',plan['policies']['placement_policy'],'--load-policy',plan['policies']['load_policy'],
            '--timing-model','clamped','--run-id',e['run_id'],'--color','never']
        if batch.exists():command+=['--resume']
        print('PHYSICAL',e['design'],'cores',e['cpus'],flush=True)
        with (out/(e['design']+'-demo.log')).open('a') as log:
            code=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
        report=batch/'reports/comparison.json'
        rows=json.loads(report.read_text())['rows'] if report.exists() else []
        for c in cases:
            if c['status'] in TERMINAL:continue
            native=next((r for r in rows if r['backend']==c['backend']),None)
            run=batch/e['design']/c['backend'];c['run_relative']=str(run.relative_to(ROOT))
            if not native or native['status']!='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION':
                c.update(status='PHYSICAL_FAILED',issue=(native or {}).get('issue','Physical/full replay did not qualify; see retained demo/pipeline logs'),demo_exit_code=code)
                write(state,out);continue
            config=json.loads((run/'configuration.json').read_text())
            for flag,value in plan['policies'].items():
                if config.get(flag)!=value:raise ValueError('Physical policy mismatch')
            if config['source_override'] or config['initial_utilization']!=e['utilization']:raise ValueError('Preset/density mismatch')
            c.update(status='RUNNING_WORKLOAD',area_mm2=native['area_mm2'],active_cells=native['active_cells'],
                load_cells=native['dedicated_load_cells'],full_transactions_per_corner=native['full_routed_transactions_per_corner'],
                baseline_activity_power_uw=native['total_power_uw'],physical_netlist_sha256=native['netlist_sha256'])
            state['current_action']=e['design']+'/'+c['backend']+' explicit workload';write(state,out)
            result=out/'workloads'/e['design']/c['backend']/('invocation-'+uuid.uuid4().hex[:10])
            command=[str(ROOT/'scripts/power-workload'),str(run),'--vectors',str(ROOT/e['activity_vectors']),
                     '--warmup',str(e['warmup']),'--label',plan['activity_label'],'--output',str(result)]
            print('WORKLOAD',e['design'],c['backend'],flush=True)
            with (out/(e['design']+'-'+c['backend']+'-workload.log')).open('a') as log:
                rc=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
            if rc or not (result/'results.json').exists():
                c.update(status='POWER_WORKLOAD_FAILED',issue='Named activity/power/known-load-state check failed; retained log: '+str((out/(e['design']+'-'+c['backend']+'-workload.log')).relative_to(ROOT)))
            else:
                w=json.loads((result/'results.json').read_text());measured=w['results'][0]
                if w['vectors_sha256']!=sha(ROOT/e['activity_vectors']):raise ValueError('Workload hash mismatch')
                c.update(status='PASS',power_uw=measured['total_power_uw'],dynamic_power_uw=measured['dynamic_power_uw'],
                    leakage_power_uw=measured['leakage_power_uw'],measured_activity_transactions=measured['measured_transactions'],
                    activity_vectors_sha256=w['vectors_sha256'],activity_coverage=json.loads((ROOT/e['activity_contract']).read_text()),
                    workload_report_relative=str((result/'results.json').relative_to(ROOT)),
                    workload_evidence_sha256=sha(result/'results.json'),workload_hashes=measured['hashes'])
            write(state,out)
    state['status']='COMPLETE_WITH_FAILURES' if any(c['status']!='PASS' for c in state['cases']) else 'COMPLETE_ALL_PASS'
    state['current_action']='none';write(state,out)
    print(state['status'],str(out/'RESULTS.md'),flush=True)


if __name__=='__main__':main()
