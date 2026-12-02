#!/usr/bin/env python3
"""Start the finite authorized reference queue independently of a terminal lease.

Native jobs still use the existing affinity, nice level, shared locks and
watchdogs. This launcher does not retry targets or bypass a running job.
"""
import argparse
import fcntl
import json
from pathlib import Path
import subprocess
import sys
import time

from execution import assert_no_native_job,lock_directory,process_identity

ROOT=Path(__file__).resolve().parent.parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--output',type=Path,required=True);p.add_argument('--resume',action='store_true')
    p.add_argument('--worker',choices=['reference','source-copy'],default='reference');a=p.parse_args()
    out=a.output.resolve();out.parent.mkdir(parents=True,exist_ok=True)
    lease=out.with_name(out.name+'.driver.json');log=out.with_name(out.name+'.driver.log')
    lock=out.with_name(out.name+'.launch.lock').open('a+')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if lease.exists():
        old=json.loads(lease.read_text())
        if process_identity(old['pid'])==old['process_start_ticks'] and old['process_start_ticks'] is not None:
            raise SystemExit('Reference driver already running: '+str(old['pid']))
    assert_no_native_job(lock_directory()/'native-job.json')
    worker={'reference':'reference_study.py','source-copy':'source_copy_study.py'}[a.worker]
    command=[sys.executable,str(ROOT/'flow'/worker),str(a.plan.resolve()),'--output',str(out)]
    if a.resume:command+=['--resume']
    with log.open('a') as stream:
        child=subprocess.Popen(command,cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,
                               start_new_session=True,close_fds=True)
    time.sleep(.25)
    if child.poll() is not None:raise SystemExit('Driver exited during startup; inspect '+str(log))
    record={'pid':child.pid,'process_start_ticks':process_identity(child.pid),'log':str(log),'command':command,
            'native_job_limit':'one at a time; up to four logical cores; existing independent watchdogs'}
    lease.write_text(json.dumps(record,indent=2)+'\n')
    print('Reference driver started:',child.pid,'log:',str(log),'lease:',str(lease))


if __name__=='__main__':main()
