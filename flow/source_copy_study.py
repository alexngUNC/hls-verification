#!/usr/bin/env python3
"""Serial execution of an explicit, approved source-control matrix.

Uses the ordinary demo and workload gates. No density retry or target repair.
"""
import argparse
import datetime
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

from activity_contract import validate
from execution import assert_no_native_job, lock_directory, sha
from reference_study import freeze as reference_freeze

ROOT=Path(__file__).resolve().parent.parent
TERMINAL={'PASS','PHYSICAL_FAILED','POWER_WORKLOAD_FAILED'}


def freeze(plan):
    entries={}
    for case in plan['cases']:
        entries[case['design']]={'design':case['design'],'activity_vectors':case['activity_vectors'],
                                'activity_contract':f"designs/{case['design']}/activity-comparison-v2.contract.json"}
    result=reference_freeze({'designs':list(entries.values())})
    for name in [__file__,*[str(ROOT/c['source_override']) for c in plan['cases'] if c['source_override']]]:
        p=Path(name);result[str(p.relative_to(ROOT))]=sha(p)
    return result


def write(state,out):
    state['updated_at']=datetime.datetime.now(datetime.timezone.utc).isoformat()
    p=out/'status.tmp';p.write_text(json.dumps(state,indent=2)+'\n');p.replace(out/'status.json')


def groups(cases):
    result={}
    for c in cases:result.setdefault(c['run_id'],[]).append(c)
    for group in result.values():
        for key in ['design','profile','source_override','activity_vectors','warmup']:
            if len({c[key] for c in group})!=1:raise ValueError('Inconsistent group: '+key)
        if len({c['backend'] for c in group})!=len(group):raise ValueError('Duplicate backend')
    return list(result.values())


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true');a=p.parse_args()
    plan=json.loads(a.plan.read_text());out=a.output.resolve();cpus=plan['resource_limit']['planned_logical_cores']
    if not 1<=cpus<=4:raise ValueError('Existing native runner supports one through four cores; approval is an upper bound')
    if plan['resource_limit']['additional_batch_approval']=='PENDING':raise ValueError('Additional batch not approved')
    grouped=groups(plan['cases'])
    for c in plan['cases']:
        fixture=json.loads((ROOT/c['activity_vectors']).read_text())
        expected=json.loads((ROOT/f"designs/{c['design']}/activity-comparison-v2.contract.json").read_text())
        if validate(c['design'],fixture,c['warmup'])!=expected:raise ValueError('Activity contract changed')
    if out.exists() and not a.resume:p.error('Preserve earlier study; use --resume or a fresh output')
    locks=lock_directory();lock=(locks/'reference-study.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert_no_native_job(locks/'native-job.json');out.mkdir(parents=True,exist_ok=True);frozen=freeze(plan)
    if a.resume:
        state=json.loads((out/'status.json').read_text())
        if state['plan_sha256']!=sha(a.plan) or state['frozen_inputs']!=frozen:raise ValueError('Study inputs changed')
    else:
        state={'status':'RUNNING','plan_sha256':sha(a.plan),'frozen_inputs':frozen,
               'cases':[dict(c,status='PENDING') for c in plan['cases']]}
    write(state,out)
    policy=plan['policies']
    for group in grouped:
        if freeze(plan)!=frozen:raise ValueError('Frozen study input changed')
        entry=group[0];run_id=entry['run_id'];selected=[c for c in state['cases'] if c['run_id']==run_id]
        if all(c['status'] in TERMINAL for c in selected):continue
        state['current_action']=run_id+' physical/full replay';write(state,out)
        command=[str(ROOT/'scripts/demo'),entry['design'],'--flows',*[c['backend'] for c in group],
                 '--through','power','--cpus',str(cpus),'--utilization',str(policy['utilization']),
                 '--timing-model',policy['timing_model'],'--feedback-policy',policy['feedback_policy'],
                 '--placement-policy',policy['placement_policy'],'--load-policy',policy['load_policy'],
                 '--run-id',run_id,'--color','never']
        if entry['source_override']:
            families={'flaxc' if c['backend']=='flaxc' else 'balsa' for c in group}
            if len(families)!=1:raise ValueError('A source override must target one source language')
            flag='--flaxc-source' if families=={'flaxc'} else '--balsa-source'
            command+=[flag,str(ROOT/entry['source_override'])]
        batch=ROOT/'runs/demos'/run_id
        if batch.exists():command+=['--resume']
        print('PHYSICAL',run_id,'cores',cpus,flush=True)
        with (out/(run_id+'-demo.log')).open('a') as log:code=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
        report=batch/'reports/comparison.json';rows=json.loads(report.read_text())['rows'] if report.exists() else []
        for c in selected:
            if c['status'] in TERMINAL:continue
            run=batch/c['design']/c['backend'];c['run_relative']=str(run.relative_to(ROOT))
            measured=next((r for r in rows if r['backend']==c['backend']),{})
            if measured.get('status')!='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION':
                c.update(status='PHYSICAL_FAILED',demo_exit_code=code,issue=measured.get('issue','See retained demo/pipeline logs'));write(state,out);continue
            config=json.loads((run/'configuration.json').read_text())
            expected=ROOT/(entry['source_override'] or json.loads((run/'design.json').read_text())['flaxc_source' if c['backend']=='flaxc' else 'balsa_source'])
            if config['source_sha256']!=sha(expected):raise ValueError('Unexpected source')
            c['status']='RUNNING_WORKLOAD';state['current_action']=run_id+'/'+c['backend']+' covered power';write(state,out)
            result=out/'workloads'/run_id/c['backend']/('invocation-'+uuid.uuid4().hex[:10])
            command=[str(ROOT/'scripts/power-workload'),str(run),'--vectors',str(ROOT/entry['activity_vectors']),
                     '--warmup',str(entry['warmup']),'--label',plan['activity_label'],'--output',str(result)]
            print('WORKLOAD',run_id,c['backend'],flush=True)
            with (out/(run_id+'-'+c['backend']+'-workload.log')).open('a') as log:rc=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT).returncode
            if rc or not (result/'results.json').exists():c.update(status='POWER_WORKLOAD_FAILED',issue='See retained named-workload log')
            else:c.update(status='PASS',workload_report_relative=str((result/'results.json').relative_to(ROOT)),workload_report_sha256=sha(result/'results.json'))
            write(state,out)
    state['status']='COMPLETE_ALL_PASS' if all(c['status']=='PASS' for c in state['cases']) else 'COMPLETE_WITH_FAILURES'
    state['current_action']='none';write(state,out);print(state['status'],flush=True)


if __name__=='__main__':main()
