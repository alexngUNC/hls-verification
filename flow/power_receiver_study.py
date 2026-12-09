#!/usr/bin/env python3
"""Compare saved-layout power under legacy and prompt/common-rate workloads.

No synthesis or APR. Immutable simulator/power labels support safe resume.
The qualified runner root is explicit because historical layouts use two load
policies and the newer reconciliation certificate reader lives in that checkout.
"""
import argparse
import csv
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys

from execution import assert_no_native_job, lock_directory, sha
from power import validate_evidence
from response_times import events

HERE=Path(__file__).resolve().parent


def read(path):return json.loads(path.read_text())


def save(path,data):
    tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(data,indent=2)+'\n');tmp.replace(path)


def period_ns(samples):
    """25% margin over slowest observed ready-to-repeat time; round up 1 us."""
    return math.ceil(max(samples)*1.25/1000)*1000


def check_rate(e,samples,period):
    if not period:return
    if any(abs(b[1]-a[1]-period)>.002 for a,b in zip(samples,samples[1:])):
        raise ValueError('Transaction starts do not follow the common period')
    begin,end=e['activity_window_ns']
    if abs(end-begin-e['activity_transactions']*period)>.002:
        raise ValueError('Power window must include exactly N complete periods')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--comparison',type=Path,required=True)
    p.add_argument('--artifact-root',action='append',type=Path,required=True)
    p.add_argument('--qualified-runner-root',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--label',default='receiver-20261209-v1')
    p.add_argument('--calibration-label',help='Reuse preserved prompt/full calibration under this immutable label')
    p.add_argument('--phase',choices=['calibrate','fixed','power','all'],default='all')
    a=p.parse_args()
    import re
    if not re.fullmatch(r'[A-Za-z0-9_-]+',a.label):p.error('Invalid label')
    if a.calibration_label and not re.fullmatch(r'[A-Za-z0-9_-]+',a.calibration_label):p.error('Invalid calibration label')
    calibration_label=a.calibration_label or a.label
    a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
    lock=(lock_directory()/'pipeline.lock').open('a+')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert_no_native_job(lock_directory()/'native-job.json')
    cpu=min(os.sched_getaffinity(0));os.sched_setaffinity(0,{cpu});os.nice(10)
    runner=a.qualified_runner_root.resolve()/'flow'
    cases=[]
    for r in read(a.comparison)['rows']:
        roots=[root.resolve()/r['run_relative'] for root in a.artifact_root]
        candidates=[run for run in roots if (run/'configuration.json').is_file()]
        if len(candidates)!=1:raise ValueError('Missing/ambiguous saved layout')
        run=candidates[0];config=read(run/'configuration.json')
        if sha(run/'configuration.json')!=r['hashes']['configuration']:raise ValueError('Layout configuration changed')
        if sha(run/'out'/(config['top']+'_gen3_pnr.v'))!=(r.get('netlist_sha256') or r['hashes'].get('routed_netlist')):raise ValueError('Layout netlist changed')
        powers=[path for path in run.glob('power*/evidence.json') if sha(path)==r['hashes']['power']]
        if len(powers)!=1:raise ValueError('Original power certificate missing/ambiguous')
        old=read(powers[0]);activity=run/'verification'/old.get('activity_label','route-typical-activity')
        e=validate_evidence(activity/'evidence.json',run)
        source=activity/'activity-source.json'
        if not source.is_file() or e['hashes'].get(str(source))!=sha(source):raise ValueError('Original workload changed')
        if sha(activity/'vectors.hex')!=r['hashes']['activity_vectors']:raise ValueError('Original encoded workload changed')
        cases.append(dict(row=r,run=run,old_power=powers[0],source=source,count=e['transactions'],
                          warmup=e['activity_warmup_transactions'],old=old))
    manifest={'comparison_sha256':sha(a.comparison),'label':a.label,'calibration_label':calibration_label,'receiver_hold_ns':20,
        'supplier_delay_ns':1750,'input_setup_ns':2,'period_rule':'ceil(1.25 * slowest prompt ready-to-repeat / 1000) * 1000 ns, per circuit',
        'qualified_runner_root':str(a.qualified_runner_root.resolve()),
        'cases':[{'design':c['row']['design'],'backend':c['row']['backend'],'run':str(c['run']),
            'original_power_sha256':sha(c['old_power']),'vectors_sha256':sha(c['source']),
            'warmup':c['warmup'],'count':c['count']} for c in cases],
        'producer_hashes':{str(path):sha(path) for path in [Path(__file__),HERE/'verify.py',runner/'power.py',runner/'execution.py']}}
    mp=a.output/'manifest.json'
    if mp.exists() and read(mp)!=manifest:raise ValueError('Study inputs/code changed; use a new study label/output')
    if not mp.exists():save(mp,manifest)

    def verify(c,kind,period=0,full=False):
        suffix=(calibration_label if kind in ('prompt','prompt-full') else a.label)+'-'+kind;run=c['run']
        label='route-typical'+('' if full else '-activity')+'-'+suffix
        work=run/'verification'/label
        count=len(read(run/'vectors.json')) if full else c['count']
        if not work.exists():
            cmd=[sys.executable,str(HERE/'verify.py'),str(run),'--stage','route','--cpu',str(cpu),
                 '--label',suffix,'--receiver-hold-ns','20','--transaction-period-ns',str(period)]
            if not full:cmd+=['--activity','--activity-count',str(count),'--activity-warmup',str(c['warmup']),
                             '--activity-vectors',str(c['source'])]
            subprocess.run(cmd,check=True)
        e=validate_evidence(work/'evidence.json',run,count)
        if (e.get('receiver_hold_ns'),e.get('transaction_period_ns'),e.get('concurrent_receiver'))!=(20,period,True):
            raise ValueError('Changed receiver policy')
        samples=events(work/'console.log',e['expected'])
        if not full:check_rate(e,samples,period)
        return label,e,samples

    if a.phase in ('calibrate','all'):
        for c in cases:
            # Full oracle replay under the new receiver, not just power samples.
            verify(c,'prompt-full',full=True)
            verify(c,'prompt')
            print('CALIBRATED',c['row']['design'],c['row']['backend'],flush=True)
    periods={}
    for c in cases:
        work=c['run']/'verification'/('route-typical-'+calibration_label+'-prompt-full')
        if not (work/'evidence.json').exists():
            if a.phase=='calibrate':continue
            raise ValueError('Finish calibration before fixed-rate runs')
        e=validate_evidence(work/'evidence.json',c['run'])
        samples=events(work/'console.log',e['expected'])
        # READY explicitly includes return of every input request. Last EVENT
        # only marks supplier/output completion and could precede next readiness.
        import re
        ready=[float(v) for v in re.findall(r'^READY \d+ ([\d.]+)$',(work/'console.log').read_text(),re.M)]
        if len(ready)!=len(samples):raise ValueError('Missing ready-to-repeat measurements')
        name=c['row']['design'];durations=[t-s[1] for t,s in zip(ready,samples)]
        periods[name]=max(periods.get(name,0),period_ns(durations))
    if len(periods):save(a.output/'periods.json',periods)
    if a.phase=='calibrate':return
    if a.phase in ('fixed','all'):
        for c in cases:verify(c,'fixed',periods[c['row']['design']])
    if a.phase=='fixed':return
    results=[]
    for c in cases:
        run=c['run'];r=c['row'];old=c['old']['values']
        for kind,period in [('prompt',0),('fixed',periods[r['design']])]:
            label,e,samples=verify(c,kind,period)
            suffix=a.label+'-'+kind;power=run/('power-'+suffix)
            if not power.exists():
                subprocess.run([sys.executable,str(runner/'power.py'),str(run),'--cpu',str(cpu),
                    '--activity-label',label,'--output-label',suffix],check=True)
            pe=read(power/'evidence.json')
            if pe['status']!='WORKLOAD_POWER_ESTIMATE' or pe['activity_evidence_sha256']!=sha(run/'verification'/label/'evidence.json'):
                raise ValueError('Power certificate is not bound to this verified workload')
            if sha(power/'reports/power.rpt')!=pe['report_sha256']:raise ValueError('Power report changed')
            if (power/'physical-inventory.tsv').read_bytes()!= (c['old_power'].parent/'physical-inventory.tsv').read_bytes():
                # Native order may change on restore; compare records instead.
                def inv(path):
                    with path.open() as f:return sorted(tuple(sorted(x.items())) for x in csv.DictReader(f,delimiter='\t'))
                if inv(power/'physical-inventory.tsv')!=inv(c['old_power'].parent/'physical-inventory.tsv'):raise ValueError('Physical cells changed')
            attribution=power/'load-leakage.json'
            if not attribution.exists():
                subprocess.run([sys.executable,str(runner/'load_power_audit.py'),str(run),'--power-label',suffix,
                    '--library',str(Path(os.environ['FLX_PDK'])/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'),
                    '--output',str(attribution)],check=True)
            v=pe['values']
            result={'design':r['design'],'backend':r['backend'],'profile':r.get('profile','preset'),'workload':kind,
                'period_ns':period,'checked_transactions':e['transactions'],'measured_transactions':e['activity_transactions'],
                'power_uw':v['total_w']*1e6,'static_power_uw':v['leakage_w']*1e6,'dynamic_power_uw':v['dynamic_w']*1e6,
                'energy_nj_per_operation':v['modeled_energy_j_per_operation']*1e9,
                'old_power_uw':old['total_w']*1e6,'old_static_power_uw':old['leakage_w']*1e6,'old_dynamic_power_uw':old['dynamic_w']*1e6,
                'old_energy_nj_per_operation':old['modeled_energy_j_per_operation']*1e9,
                'power_change_percent':100*(v['total_w']/old['total_w']-1),
                'window_ns':e['activity_window_ns'][1]-e['activity_window_ns'][0],
                'hashes':{'power':sha(power/'evidence.json'),'activity':sha(run/'verification'/label/'evidence.json'),
                          'original_power':sha(c['old_power']),'load_attribution':sha(attribution)}}
            results.append(result);save(a.output/'results.json',{'scope':'Saved layouts; nominal clamped-SDF replay; modeled workload power, not silicon measurements','rows':results})
            with (a.output/'results.csv').open('w') as f:
                w=csv.DictWriter(f,[k for k in result if k!='hashes'],extrasaction='ignore');w.writeheader();w.writerows(results)
            print('POWER',r['design'],r['backend'],kind,round(result['power_uw'],4),'uW',flush=True)


if __name__=='__main__':main()
