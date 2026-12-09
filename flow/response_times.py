#!/usr/bin/env python3
"""Read existing routed replay events; never launch simulation or EDA tools."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import statistics

GOOD='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'
BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
LABELS=['Balsa bundled','Balsa DR','FlaxC DR']
DESIGNS=['threshold8','iir8','accumulator8','count10b','pingpong','decision_tree8','quadratic','dot4_stream']


def sha(path):
    digest=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):digest.update(chunk)
    return digest.hexdigest()


def events(path,expected):
    result=[];checks=[];passed=False;bad=False
    with path.open() as stream:
        for line in stream:
            if line.startswith('EVENT '):
                parts=line.split()
                if len(parts)!=5:raise ValueError('Malformed EVENT')
                i=int(parts[1]);start,valid,end=map(float,parts[2:])
                if i!=len(result)+1 or not all(math.isfinite(t) for t in [start,valid,end]):raise ValueError('Invalid EVENT sequence/time')
                if not 0<=start<=valid<=end or result and start<result[-1][3]-1e-6:raise ValueError('Nonmonotonic EVENT times')
                result.append((i,start,valid,end))
            if line.startswith('CHECK '):
                fields=line.split();checks.append((int(fields[1]),int(fields[2])))
            if f'PASS: shared verification checked {len(expected)} transactions' in line:passed=True
            if re.search(r'FAIL:|\*[EF],|timing violation',line,re.I):bad=True
    if len(result)!=len(expected) or checks!=list(enumerate(expected,1)) or not passed or bad:
        raise ValueError('Log does not contain a complete successful expected-output replay')
    return result


def summary(values):
    ordered=sorted(values)
    return {'min_ns':ordered[0],'median_ns':statistics.median(ordered),
            'mean_ns':statistics.mean(ordered),'max_ns':ordered[-1],
            'p95_ns':ordered[math.ceil(.95*len(ordered))-1]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('comparison',type=Path)
    p.add_argument('--artifact-root',action='append',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve earlier reports; use a fresh output')
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(15)
    original=json.loads(a.comparison.read_text());rows=[]
    selected=[r for r in original['rows'] if r['design'] in DESIGNS]
    if len(selected)!=24 or len({(r['design'],r['backend']) for r in selected})!=24:raise ValueError('Expected exactly eight complete triples')
    for row in selected:
        if row['status']!=GOOD:raise ValueError('Selected implementation not qualified')
        candidates=[root/row['run_relative'] for root in a.artifact_root if (root/row['run_relative']/'configuration.json').is_file()]
        if len(candidates)!=1:raise ValueError('Missing or ambiguous saved run: '+row['run_relative'])
        run=candidates[0];config=json.loads((run/'configuration.json').read_text())
        if sha(run/'configuration.json')!=row['hashes']['configuration']:raise ValueError('Qualified configuration changed')
        netlist=run/'out'/(config['top']+'_gen3_pnr.v')
        expected_netlist=row.get('netlist_sha256') or row['hashes'].get('routed_netlist')
        if sha(netlist)!=expected_netlist:raise ValueError('Qualified routed netlist changed')
        for corner in ['typical','slow','fast']:
            work=run/'verification'/('route-'+corner);certificate=work/'evidence.json';e=json.loads(certificate.read_text())
            if e['status']!='PASS' or e['actual']!=e['expected'] or e['transactions']!=row['full_transactions_per_corner']:
                raise ValueError('Full expected-output evidence failed')
            if e.get('diagnostic_only') or e['stage']!='route' or e['corner']!=corner or not e['sdf_enabled'] or e['path_annotation_percent']!=100 or e['timing_violations']:
                raise ValueError('Not a qualified SDF replay')
            if e['available_timing_checks'] is None or e['available_timing_checks'] and e['timing_check_annotation_percent']!=100:
                raise ValueError('Timing-check annotation incomplete')
            sdf=run/'out/corners'/(corner+'.sdf')
            for file in [sdf,netlist,work/'bench.sv',work/'adapter.sv',work/'vectors.hex']:
                if sha(file)!=e['hashes'][str(file.resolve())]:raise ValueError('Replay input changed: '+file.name)
            bench=(work/'bench.sv').read_text()
            if '`timescale 1ns/1ps' not in bench or '#1750ns;' not in bench or '#100000ns;' not in bench:
                raise ValueError('Unexpected units/environment intervals')
            samples=events(work/'console.log',e['expected'])
            response=summary([valid-start for _,start,valid,end in samples])
            completion=summary([end-start for _,start,valid,end in samples])
            rows.append({'design':row['design'],'backend':row['backend'],'corner':corner,
                         'profile':row.get('profile','preset'),'cohort':row['cohort'],'load_policy':row['load_policy'],
                         'transactions':len(samples),'response':response,'completion':completion,
                         'first_response_ns':samples[0][2]-samples[0][1],
                         'run_relative':row['run_relative'],'source_sha256':row['source_sha256'],
                         'negative_delay_warning_messages':e['clamp_warning_messages'],
                         'available_timing_checks':e['available_timing_checks'],
                         'hashes':{'configuration':sha(run/'configuration.json'),'routed_netlist':sha(netlist),
                                   'sdf':sha(sdf),'bench':sha(work/'bench.sv'),'adapter':sha(work/'adapter.sv'),
                                   'vectors':sha(work/'vectors.hex'),'verification_evidence':sha(certificate),'log':sha(work/'console.log')}})
    data={'scope':'Saved finite routed simulations with negative-delay clamping; transaction response includes supplier/protocol waits. Modeled observations, not qualified hardware latency/throughput or gate-delay distributions.',
          'metric':'output_valid_time - operation_start_time','units':'ns',
          'supplier_delay_ns':1750,'output_hold_ns':100000,
          'aggregation':'Full functional fixtures, including first transaction; no warmup removal. Median is per fixture, not representative application latency.',
          'comparison_input':'comparison-input.json','comparison_sha256':sha(a.comparison),
          'producer_sha256':sha(Path(__file__)),'rows':rows}
    a.output.mkdir(parents=True)
    (a.output/'comparison-input.json').write_bytes(a.comparison.read_bytes())
    (a.output/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    with (a.output/'results.csv').open('w') as f:
        fields=['design','backend','corner','transactions','load_policy','min_response_us','median_response_us','mean_response_us','p95_response_us','max_response_us','median_completion_us']
        writer=csv.DictWriter(f,fields,lineterminator='\n');writer.writeheader()
        for row in rows:
            writer.writerow({**{k:row[k] for k in ['design','backend','corner','transactions','load_policy']},
                             **{k+'_response_us':row['response'][k+'_ns']/1000 for k in ['min','median','mean','p95','max']},
                             'median_completion_us':row['completion']['median_ns']/1000})
    by={(r['design'],r['backend'],r['corner']):r for r in rows}
    lines=['# Modeled response times for the eight focused circuits','',
           '**Saved routed Xcelium simulations; no new simulation or APR jobs.** These are observed transaction response times, not individual annotated gate delays or a qualified hardware speed ranking.','',
           '[CSV: all corners and response ranges](results.csv) · [Evidence and hashes](results.json) · [Exact selected-cohort snapshot](comparison-input.json) · [Physical comparison](../current-comparison-2026-12-02/README.md) · [How verification works](../../docs/HOW-VERIFICATION-WORKS.md)','',
           'Each table entry is the **median time in microseconds (µs), from the bench starting an input transaction to the circuit announcing output-valid**, over that circuit\'s complete functional fixture. First transactions are included. Synthetic fixture composition and state history affect these medians.','',
           'The interval includes supplier and protocol waits, including the declared 1,750 ns supplier delay, but ends before that transaction\'s 100,000 ns output-hold wait. Do not subtract a single fixed wait to claim pure gate/computation delay: ports, requests and multiple input beats can overlap or repeat. The JSON also records full start-to-handshake-completion times; those include output hold and are a different metric.','',
           '## Typical corner: median start-to-output-valid time','',
           '| Circuit | Frames per flow | Balsa bundled µs | Balsa DR µs | FlaxC DR µs |','|---|---:|---:|---:|---:|']
    for design in DESIGNS:
        lines.append('| '+design+' | '+str(by[design,BACKENDS[0],'typical']['transactions'])+' | '+' | '.join(f"{by[design,b,'typical']['response']['median_ns']/1000:,.3f}" for b in BACKENDS)+' |')
    for corner in ['slow','fast']:
        lines+=['','## '+corner.capitalize()+' corner: median start-to-output-valid time','',
                '| Circuit | Balsa bundled µs | Balsa DR µs | FlaxC DR µs |','|---|---:|---:|---:|']
        for design in DESIGNS:
            lines.append('| '+design+' | '+' | '.join(f"{by[design,b,corner]['response']['median_ns']/1000:,.3f}" for b in BACKENDS)+' |')
    lines+=['','## Scope and interpretation','',
            '- These are the original eight completed circuit families. GCD is excluded by request scope, though its newer physical comparison qualifies.',
            '- Source/policy selection matches comparison-input.json. Selected FlaxC profiles: '+', '.join(r['design']+'='+r.get('profile','preset') for r in selected if r['backend']=='flaxc' and r['design'] in ['iir8','accumulator8'])+'. Dot uses iterative Balsa versus native FlaxC multiplication. Expanded dot implementations are not substituted.',
            '- All selected raw logs contain the full checked expected-output sequence and PASS marker. Saved configuration, netlist, SDF and replay-input hashes are checked. Typical/slow use the runner\'s MAXIMUM annotation selection; fast uses MINIMUM.',
            '- Negative SDF delay clamping is accepted. Native interface direction, startup, indication assumptions, arithmetic architecture, routing, sizing and environment waits all influence these numbers. They do not establish intrinsic compiler speed, bending tolerance, physical clock frequency or worst-case hardware delay.',
            '- The prior pingpong example quoted its first transaction. This table uses the median across all frames; those values need not be identical.',
            '- A future isolated circuit-response study should define input acceptance and output validity consistently, separate environment overhead, and qualify timing assumptions. The deferred threshold/GCD/quadratic investigations remain paused.','',
            '## Reproduce without EDA','',
            'Run flow/response_times.py against the packaged comparison-input.json, supplying --artifact-root once per checkout that contains the original raw runs, and a fresh --output directory. The repository stores curated results/hashes; the raw logs and SDFs remain local in ignored runs. No licensed tools or PDK reads are invoked by this extractor.']
    (a.output/'README.md').write_text('\n'.join(lines)+'\n')
    print('Extracted',len(rows),'implementation/corner rows from existing logs')


if __name__=='__main__':main()
