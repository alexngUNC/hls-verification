#!/usr/bin/env python3
"""Resume a prepared run through verification, APR and activity-based estimates."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from execution import execute, checked_tool_log, assert_no_native_job, verified_utilization, verified_feedback_handoff, lock_directory
from power import validate_evidence
from recover_completion import validate_recovery
from timing import StageTimings, invocation_id

HERE=Path(__file__).resolve().parent



def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path)
    p.add_argument('--through',choices=['verify','apr','measure'],default='verify')
    p.add_argument('--cpus',type=int,choices=[1,2,3,4],default=1)
    p.add_argument('--activity-count',type=int,default=64)
    p.add_argument('--activity-tag',default='')
    p.add_argument('--waves',action='store_true')
    p.add_argument('--timing-id',default=None,help='Unique invocation ID for stage accounting')
    a=p.parse_args()
    if not 4<=a.activity_count<=256:p.error('Activity count must be 4 through 256')
    if a.activity_tag and not re.fullmatch(r'[A-Za-z0-9_-]+',a.activity_tag):p.error('Invalid activity tag')
    if a.activity_count!=64 and not a.activity_tag:a.activity_tag='n'+str(a.activity_count)
    run=a.run.resolve();config=json.loads((run/'configuration.json').read_text())
    timing_id=a.timing_id or invocation_id()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',timing_id):p.error('Invalid timing ID')
    timings=StageTimings(run/'timing'/(timing_id+'.json'))
    cpus=sorted(os.sched_getaffinity(0))[:a.cpus]
    if len(cpus)!=a.cpus:p.error('Requested CPUs exceed process affinity')
    locks=lock_directory()
    lock=(locks/'pipeline.lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('Another shared pipeline is active; do not launch concurrent physical jobs')
    assert_no_native_job(locks/'native-job.json')
    lock.seek(0);lock.truncate()
    lock.write(str(os.getpid())+' '+str(run)+'\n');lock.flush()
    env=dict(os.environ,FLX_CPUS=str(a.cpus))
    def check_apr():
        verified_utilization(run)
        electrical=json.loads((run/'out/electrical.json').read_text())
        if not electrical['accepted_for_requested_purpose']:
            raise ValueError('Electrical/geometry limits failed')
    def verify(stage,corner='typical',activity=False):
        label=stage+('-'+corner if stage=='route' else '')+('-activity' if activity else '')
        if activity and a.activity_tag:label+='-'+a.activity_tag
        evidence=run/'verification'/label/'evidence.json'
        key='activity' if activity else 'structural' if stage=='abstract' else 'route-'+corner
        with timings.stage(key,reused=evidence.exists(),execution_record=evidence.parent/'console.log.execution.json'):
            if evidence.exists():
                validate_evidence(evidence,run,None if activity else len(json.loads((run/'vectors.json').read_text())))
                if a.waves and stage=='abstract' and not (evidence.parent/'waveforms.vcd').is_file():
                    raise ValueError('Cached run has no waveform; choose a fresh run with --waves')
                print('REUSE verified',label,flush=True);return
            command=[sys.executable,str(HERE/'verify.py'),str(run),'--stage',stage,'--corner',corner,'--cpu',str(cpus[-1])]
            if a.waves and stage=='abstract':command+=['--waves']
            if activity:
                command+=['--activity','--activity-count',str(a.activity_count)]
                if a.activity_tag:command+=['--label',a.activity_tag]
            # verify.py bounds its own child tool, retains evidence and kills timeout groups.
            result=subprocess.run(command,env=env)
            if result.returncode:raise SystemExit(result.returncode)
    verify('abstract')
    if a.through=='verify':return
    if 'FLX_PDK' not in env or 'FLX_STREAM_MAP' not in env:
        raise SystemExit('Set FLX_PDK and FLX_STREAM_MAP in machine-local configuration')
    for tool in ('genus','innovus'):
        log=run/(tool+'-console.log');exitfile=run/(tool+'-exit-status.txt')
        recovered=tool=='innovus' and (run/'innovus-completion-recovery.json').exists()
        with timings.stage('synthesis' if tool=='genus' else 'apr',reused=exitfile.exists() or recovered,
                           execution_record=run/(tool+'-console.log.execution.json')):
            if exitfile.exists():
                if exitfile.read_text().strip()!='0':raise ValueError('Previous tool attempt failed; preserve it and prepare a fresh run')
                checked_tool_log(log)
                if tool=='genus':verified_feedback_handoff(run)
                if tool=='innovus':check_apr()
                print('REUSE physical stage',tool,flush=True);continue
            if recovered:
                validate_recovery(run)
                check_apr()
                print('REUSE recovered completed APR artifacts; native exit status remains unavailable',flush=True);continue
            if log.exists():raise ValueError('Unfinished/unrecorded tool log exists; investigate before resuming')
            command=[tool,'-batch','-files',tool+'-entry.tcl']
            if tool=='innovus':command.insert(1,'-no_gui')
            # EDA jobs execute one at a time, bounded to the selected aggregate CPU set.
            previous=os.environ.get('FLX_CPUS');os.environ['FLX_CPUS']=str(a.cpus)
            result=execute(command,run,log,cpus,1800,max_file_bytes=None,physical_lease=locks/'native-job.json')
            if previous is None:os.environ.pop('FLX_CPUS',None)
            else:os.environ['FLX_CPUS']=previous
            exitfile.write_text(str(result['exit_code'])+'\n')
            if result['exit_code']:raise SystemExit(result['exit_code'])
            checked_tool_log(log)
            if tool=='genus':verified_feedback_handoff(run)
            if tool=='innovus':check_apr()
    if a.through=='apr':return
    for corner in ('typical','slow','fast'):verify('route',corner)
    verify('route',activity=True)
    activity_label='route-typical-activity'+('-'+a.activity_tag if a.activity_tag else '')
    if (run/'power/evidence.json').exists() and json.loads((run/'power/evidence.json').read_text()).get('activity_label','route-typical-activity')!=activity_label:
        raise ValueError('Existing power is for another workload; prepare a new run instead of overwriting')
    with timings.stage('power',reused=(run/'power/evidence.json').exists(),execution_record=run/'power/console.log.execution.json'):
        if not (run/'power/evidence.json').exists():
            result=subprocess.run([sys.executable,str(HERE/'power.py'),str(run),'--cpu',str(cpus[-1]),'--activity-label',activity_label],env=env)
            if result.returncode:raise SystemExit(result.returncode)
    print('HLS_MEASUREMENTS_READY_WITH_CLAMPING_ASSUMPTION',config['circuit'],config['backend'])


if __name__=='__main__':main()
