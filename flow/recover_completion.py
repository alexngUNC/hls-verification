#!/usr/bin/env python3
"""Recover an interrupted wrapper's completed APR artifacts without inventing an exit code."""
import argparse
import json
from pathlib import Path
import re
from execution import sha, checked_tool_log, assert_no_native_job
from power import validate_evidence

HERE=Path(__file__).resolve().parent


def validate_recovery(run):
    run=Path(run)
    record=json.loads((run/'innovus-completion-recovery.json').read_text())
    if record['native_exit_code'] is not None or record['status']!='COMPLETED_ARTIFACTS_RECOVERED_EXIT_STATUS_UNAVAILABLE':
        raise ValueError('Invalid recovery scope')
    for name,digest in record['hashes'].items():
        if sha(name)!=digest:raise ValueError('Recovered artifact changed: '+name)
    checked_tool_log(run/'innovus-console.log')
    audit=json.loads((run/'out/electrical.json').read_text())
    if not audit['accepted_for_requested_purpose']:raise ValueError('Recovered physical checks did not pass')
    return record


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args();run=a.run.resolve()
    assert_no_native_job(HERE/'.locks/native-job.json')
    if (run/'innovus-exit-status.txt').exists():p.error('Recorded exit status already exists; no recovery is necessary')
    output=run/'innovus-completion-recovery.json'
    if output.exists():p.error('Recovery already recorded; validate it instead of overwriting')
    config=json.loads((run/'configuration.json').read_text());top=config['top']
    validate_evidence(run/'verification/abstract/evidence.json',run,len(json.loads((run/'vectors.json').read_text())))
    log=run/'innovus-console.log';checked_tool_log(log)
    if not re.search(r'^--- Ending "Innovus"',log.read_text(),re.M):raise ValueError('Missing native shutdown record')
    audit_path=run/'out/electrical.json';audit=json.loads(audit_path.read_text())
    if not audit['accepted_for_requested_purpose']:raise ValueError('Native physical/electrical precheck failed')
    files=[log,audit_path,run/'configuration.json',run/'out'/(top+'_gen3_pnr.v')]
    files += [run/'out/corners'/(c+'.sdf') for c in ('typical','slow','fast')]
    for name,digest in audit['hashes'].items():
        if sha(name)!=digest:raise ValueError('Physical audit inputs changed: '+name)
        files.append(Path(name))
    record={'status':'COMPLETED_ARTIFACTS_RECOVERED_EXIT_STATUS_UNAVAILABLE','native_exit_code':None,
        'scope':'Reuse exact completed artifacts with successful native physical audit; routed functional replay and power still required',
        'reason':'Wrapper interrupted after native completion; do not infer an operating-system exit code',
        'hashes':{str(f):sha(f) for f in files}}
    output.write_text(json.dumps(record,indent=2)+'\n');validate_recovery(run);print(output)


if __name__=='__main__':main()
