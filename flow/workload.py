#!/usr/bin/env python3
"""Replay a named ordered workload on qualified routed designs; never rerun APR."""
import argparse
import csv
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import sys

from execution import assert_no_native_job, lock_directory, sha
from load_power_audit import audit
from power import effective_activity, parse_power, prerequisites, validate_evidence

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('runs',nargs='+',type=Path);p.add_argument('--vectors',type=Path,required=True)
    p.add_argument('--warmup',type=int,required=True);p.add_argument('--label',required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if not re.fullmatch(r'[A-Za-z0-9_-]+',a.label):p.error('Invalid workload label')
    rows=json.loads(a.vectors.read_text())
    if not 4 <= len(rows) <=256 or not 0<=a.warmup<len(rows):p.error('Expected 4..256 ordered vectors and a smaller warmup')
    if a.output.exists():p.error('Preserve previous workload reports')
    locks=lock_directory();lock=(locks/'pipeline.lock').open('a+')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:raise SystemExit('Another pipeline is active')
    assert_no_native_job(locks/'native-job.json')
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});os.nice(15)
    library=Path(os.environ['FLX_PDK'])/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'
    label='route-typical-activity-'+a.label;results=[]
    for run in map(Path.resolve,a.runs):
        config=json.loads((run/'configuration.json').read_text())
        prerequisites(run,'route-typical-activity')  # full original physical/replay qualification
        work=run/'verification'/label
        if work.exists():
            e=validate_evidence(work/'evidence.json',run,len(rows))
            if json.loads((work/'activity-source.json').read_text())!=rows or e['activity_warmup_transactions']!=a.warmup:
                raise ValueError('Named activity inputs changed; use a fresh label')
        else:
            subprocess.run([sys.executable,str(HERE/'verify.py'),str(run),'--stage','route','--activity',
                '--cpu',str(cpu),'--activity-vectors',str(a.vectors.resolve()),'--activity-count',str(len(rows)),
                '--activity-warmup',str(a.warmup),'--label',a.label],check=True)
        power=run/('power-'+a.label)
        if not power.exists():
            subprocess.run([sys.executable,str(HERE/'power.py'),str(run),'--cpu',str(cpu),
                '--activity-label',label,'--output-label',a.label],check=True)
        e=json.loads((power/'evidence.json').read_text());activity,vcd=prerequisites(run,label)
        if e.get('status')!='WORKLOAD_POWER_ESTIMATE' or e.get('activity_label')!=label or e.get('power_output_label')!=a.label:
            raise ValueError('Named power identity/status changed')
        if e['activity_evidence_sha256']!=sha(work/'evidence.json') or e['activity_sha256']!=sha(vcd):
            raise ValueError('Named power activity changed')
        if e['physical_netlist_sha256']!=sha(run/'out'/(config['top']+'_gen3_pnr.v')):raise ValueError('Named power netlist changed')
        for field,path in [('report_sha256','reports/power.rpt'),('power_detail_sha256','power-detail.rpt'),('power_script_sha256','power.tcl')]:
            if e[field]!=sha(power/path):raise ValueError('Named power evidence changed')
        values=parse_power(power/'reports/power.rpt',power/'console.log',activity)
        if values!=e['values']:raise ValueError('Named power values changed')
        effective_activity((power/'power-detail.rpt').read_text())
        # The alternate power query must restore the same immutable physical cells.
        def inventory(path):
            with path.open() as f:return sorted(tuple(sorted(r.items())) for r in csv.DictReader(f,delimiter='\t'))
        if inventory(power/'physical-inventory.tsv')!=inventory(run/'power/physical-inventory.tsv'):
            raise ValueError('Named power physical inventory changed')
        attribution=audit(run,library,power.name)  # refuses unknown load-input intervals
        target=power/'load-leakage.json'
        if target.exists() and json.loads(target.read_text())!=attribution:raise ValueError('Attribution changed')
        if not target.exists():target.write_text(json.dumps(attribution,indent=2)+'\n')
        results.append({'design':config['circuit'],'backend':config['backend'],'run':str(run),
            'status':'VERIFIED_WORKLOAD_POWER_ESTIMATED','workload':a.label,'checked_transactions':len(rows),
            'measured_transactions':activity['activity_transactions'],'warmup_transactions':a.warmup,
            'total_power_uw':values['total_w']*1e6,'dynamic_power_uw':values['dynamic_w']*1e6,
            'leakage_power_uw':values['leakage_w']*1e6,'load_leakage_uw':attribution['load_leakage_uw'],
            'remaining_leakage_uw':attribution['remaining_leakage_uw'],
            'modeled_energy_nj_per_operation':values['modeled_energy_j_per_operation']*1e9,
            'hashes':{'activity_evidence':sha(work/'evidence.json'),'power_evidence':sha(power/'evidence.json'),
                      'attribution':sha(target),'physical_netlist':e['physical_netlist_sha256']}})
        print(config['backend'],'VERIFIED workload; modeled power',round(values['total_w']*1e6,5),'µW',flush=True)
    a.output.mkdir(parents=True)
    (a.output/'results.json').write_text(json.dumps({'scope':'Named typical routed workload; clamping accepted; library-model power, not silicon/signoff',
        'vectors_sha256':sha(a.vectors),'producer_sha256':sha(Path(__file__)),'results':results},indent=2)+'\n')
    fields=[k for k in results[0] if k not in ('run','hashes')]
    with (a.output/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(results)


if __name__=='__main__':main()
