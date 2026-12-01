#!/usr/bin/env python3
"""Publish separate native/functional/power checks from existing evidence; launches no EDA."""
import argparse
import csv
import json
from pathlib import Path
from execution import sha
from power import validate_evidence

BACKENDS=('balsa-bundled-data','balsa-dual-rail','flaxc')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch',type=Path);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();batch=a.batch.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    comparison=json.loads((out/'comparison.json').read_text());selected={}
    manifest=batch/'selected-runs.json'
    if manifest.exists():selected=json.loads(manifest.read_text()).get('profiles',{})
    latest={}
    for name in ('finish-batch-status.json','resume-physical-status.json','extra-physical-status.json','extra-physical-fixed-status.json','dot-physical-status.json'):
        path=batch/name
        if path.exists():
            for item in json.loads(path.read_text()):
                rel=item.get('profile');run=batch/rel if rel else None
                if run and (run/'configuration.json').exists():
                    c=json.loads((run/'configuration.json').read_text());latest[c['circuit']+'/'+c['backend']]=rel
    rows=[]
    for measured in comparison['rows']:
        key=measured['design']+'/'+measured['backend']
        # Preserve an accepted selected implementation; show the latest attempted
        # candidate while there is still no accepted measurement for that flow.
        rel=selected.get(key,key) if measured.get('area_mm2') is not None else latest.get(key,selected.get(key,key))
        run=batch/rel
        row={'design':measured['design'],'backend':measured['backend'],'profile':rel,
             'native_drc':'PENDING','connectivity':'PENDING','electrical':'PENDING',
             'routed_typical':'PENDING','routed_slow':'PENDING','routed_fast':'PENDING','power':'PENDING'}
        audit=run/'out/electrical.json'
        if audit.exists():
            e=json.loads(audit.read_text())
            for file,digest in e['hashes'].items():
                if sha(file)!=digest:raise ValueError('Changed native audit input: '+file)
            row.update(native_drc='PASS' if e['geometry']['drc_passed'] else 'FAIL',
                       connectivity='PASS' if e['geometry']['connectivity_passed'] else 'FAIL',
                       electrical='PASS' if all(c['electrical_limits_passed'] for c in e['corners']) else 'FAIL')
        if (run/'vectors.json').exists():
            count=len(json.loads((run/'vectors.json').read_text()))
            for corner in ('typical','slow','fast'):
                path=run/'verification'/('route-'+corner)/'evidence.json'
                if path.exists():
                    try:validate_evidence(path,run,count);row['routed_'+corner]='PASS'
                    except (ValueError,OSError,KeyError):row['routed_'+corner]='FAIL'
        if measured['status']=='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION':row['power']='ESTIMATED'
        rows.append(row)
    (out/'physical-checks.json').write_text(json.dumps({'scope':'Native checks and clamped-model replay, not Calibre/analog signoff','rows':rows},indent=2)+'\n')
    fields=list(rows[0])
    with (out/'physical-checks.csv').open('w') as f:
        w=csv.DictWriter(f,fields);w.writeheader();w.writerows(rows)
    lines=['# Physical and routed checks','',
           'Native DRC/connectivity and connected load/slew/capacitance checks are distinct from routed functional replay. Power means checked-workload estimation, not a chip measurement. Negative-delay clamping is accepted; Calibre and analog/full timing signoff are not established for these new layouts.','',
           '| Circuit | Flow | Native DRC | Connectivity | Electrical | Typical replay | Slow replay | Fast replay | Power |',
           '| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for r in rows:lines.append('| '+' | '.join(str(r[k]) for k in ('design','backend','native_drc','connectivity','electrical','routed_typical','routed_slow','routed_fast','power'))+' |')
    lines+=['','Exact selected/latest candidate profile names are retained in physical-checks.json and CSV. Earlier failures remain in the batch history.']
    (out/'PHYSICAL-CHECKS.md').write_text('\n'.join(lines)+'\n');print(out/'PHYSICAL-CHECKS.md')


if __name__=='__main__':main()
