#!/usr/bin/env python3
"""Read-only routing-stage evidence; temporal correlation is not a causal repair."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parent.parent


def load_reuse_projection(old,desired,before,after,ports_before,ports_after):
    """Candidate reuse for the exact final plan, using current native net names."""
    owned={r['instance'] for r in old}
    if len(owned)!=len(old):raise ValueError('Duplicate owned load')
    def graph(rows):return sorted(tuple(sorted(r.items())) for r in rows)
    if graph([r for r in before if r['instance'] not in owned])!=graph(after) or graph(ports_before)!=graph(ports_after):
        raise ValueError('Non-load pin graph or primary ports changed')
    pins={(r['instance'],r['pin']):r for r in before}
    if len(pins)!=len(before):raise ValueError('Duplicate physical pin')
    connected_outputs={p['instance'] for p in before if p['instance'] in owned and p['pin']!='A' and p['net']}
    current=[]
    for r in old:
        if not r['instance'].startswith('FLX_MINLOAD_') or not r['cell'].startswith('INV_') or r['pin']!='A':
            raise ValueError('Unexpected owned inverter manifest')
        pin=pins[r['instance'],r['pin']]
        if pin['cell']!=r['cell']:raise ValueError('Owned cell type changed')
        if r['instance'] in connected_outputs:
            raise ValueError('Owned output is connected')
        # The import manifest's net label can be obsolete after optimization.
        current.append((pin['net'],pin['cell'],pin['pin']))
    wanted=Counter((r['net'],r['cell'],r['pin']) for r in desired)
    retained=sum((Counter(current)&wanted).values())
    return {'scope':'Static exact-multiset reuse candidates, not a verified placement/routing repair',
            'old_loads':len(old),'desired_loads':len(desired),'reusable_load_candidates':retained,
            'new_loads_needed':len(desired)-retained,'old_loads_to_remove':len(old)-retained,
            'reuse_fraction_of_desired':retained/len(desired) if desired else None,
            'nonload_pin_graph_and_ports_equal':True}


def saved_load_projection(run):
    base=run/'out/load-policy'
    files={'old':base/'rebuild/removal.tsv','desired':base/'postroute/load-plan.tsv',
           'before':base/'rebuild/physical-pins.tsv','after':base/'postroute/physical-pins.tsv',
           'ports_before':base/'rebuild/primary-ports.tsv','ports_after':base/'postroute/primary-ports.tsv'}
    if not all(p.exists() for p in files.values()):return None
    inputs={}
    for key,path in files.items():
        with path.open() as f:inputs[key]=list(csv.DictReader(f,delimiter='\t'))
    result=load_reuse_projection(**inputs)
    result['hashes']={key:hashlib.sha256(path.read_bytes()).hexdigest() for key,path in files.items()}
    return result


def summarize(text):
    lines=text.splitlines()
    markers=[i for i,line in enumerate(lines) if line=='HLS_LOAD_POLICY rebuild-final']
    if len(markers)!=1:
        return {'audit_status':'NOT_AVAILABLE','issue':'Expected one completed reconstruction marker; found '+str(len(markers))}
    stage=markers[0]
    def counts(part):
        return [int(m[1]) for line in part if (m:=re.search(r'#Total number of DRC violations = (\d+)',line))]
    before,after=counts(lines[:stage]),counts(lines[stage:])
    warning=re.search(r'There are ([\d.]+)%\(unplaced instance ratio\)','\n'.join(lines[stage:]))
    return {'audit_status':'OBSERVED','rebuild_marker_line':stage+1,
            'last_pre_rebuild_router_drc_count':before[-1] if before else None,
            'last_post_rebuild_router_drc_count':after[-1] if after else None,
            'late_unplaced_ratio_percent':float(warning[1]) if warning else None,
            'eco_place_warning':bool(warning)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('study',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve prior diagnostic evidence')
    snapshot=(a.study/'status.json').read_bytes();state=json.loads(snapshot);rows=[]
    for case in state['cases']:
        if case['status'] not in ('PASS','PHYSICAL_FAILED','POWER_WORKLOAD_FAILED'):continue
        row={k:case[k] for k in ('design','backend','status')}
        run=ROOT/case['run_relative'] if case.get('run_relative') else None
        log=run/'innovus-console.log' if run else None
        if log is None or not log.exists():row.update(audit_status='NOT_AVAILABLE',issue='No saved APR log')
        else:
            raw=log.read_bytes();row.update(summarize(raw.decode()),log_sha256=hashlib.sha256(raw).hexdigest())
            projection=saved_load_projection(run)
            if projection is not None:row['load_reuse_projection']=projection
            certificate=run/'out/electrical.json'
            if certificate.exists():
                raw=certificate.read_bytes();row.update(native_geometry=json.loads(raw).get('geometry'),native_certificate_sha256=hashlib.sha256(raw).hexdigest())
        rows.append(row)
    result={'scope':'Temporal native router summaries, not an isolated causal repair or independent DRC',
            'status_snapshot_sha256':hashlib.sha256(snapshot).hexdigest(),
            'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'rows':rows}
    a.output.mkdir(parents=True);(a.output/'status-snapshot.json').write_bytes(snapshot)
    (a.output/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    fields=sorted({k for r in rows for k in r})
    with (a.output/'audit.csv').open('w') as f:
        w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
    print('Routing-stage observations:',len(rows),'terminal rows; no EDA run or design modification')


if __name__=='__main__':main()
