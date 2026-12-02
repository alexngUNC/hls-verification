#!/usr/bin/env python3
"""Disjoint native-cell accounting for qualified DR source-control pairs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from and_gate_roles import attribute
from completion_tree_audit import audit as trees
from execution import sha
from source_copy_publish import GOOD,index_rows

ROOT=Path(__file__).resolve().parent.parent


def partition(inventory,wc,joins,expected_area):
    active={r['instance']:r for r in inventory if not r['cell'].startswith('FILL')}
    if len(active)!=sum(not r['cell'].startswith('FILL') for r in inventory):raise ValueError('Duplicate native instance')
    loads={name for name in active if name.rsplit('/',1)[-1].startswith('FLX_MINLOAD_')}
    if not (wc|joins)<=set(active):raise ValueError('Attributed native instance missing')
    if wc&joins or loads&(wc|joins):raise ValueError('Area groups overlap')
    groups={'write_completion_ANDs':wc,'completion_joins':joins,'dedicated_loads':loads,'other_active_cells':set(active)-wc-joins-loads}
    result={k:{'cells':len(names),'area_mm2':sum(float(active[n]['area_um2']) for n in names)/1e6} for k,names in groups.items()}
    if abs(sum(r['area_mm2'] for r in result.values())-expected_area)>1e-9:raise ValueError('Native partition does not match qualified area')
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('collection',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous accounting')
    source=a.collection/'results.json';data=json.loads(source.read_text());by=index_rows(data['rows']);evidence={};budgets=[]
    for row in data['rows']:
        if row['backend']=='balsa-bundled-data' or row['status']!=GOOD:continue
        run=ROOT/row['run_relative'];c=json.loads((run/'configuration.json').read_text());logical=run/'input'/(c['top']+'.v');native=run/'power/physical-inventory.tsv'
        if sha(run/'configuration.json')!=row['hashes']['configuration']:raise ValueError('Qualified configuration changed')
        if sha(run/'out'/(c['top']+'_gen3_pnr.v'))!=row['netlist_sha256']:raise ValueError('Qualified netlist changed')
        with native.open() as f:inventory=list(csv.DictReader(f,delimiter='\t'))
        gates,roles=attribute(logical.read_text(),c['top'],inventory);tree=trees(run)
        wc={r['instance'] for r in gates if r['role']=='write completion'}
        sites={}
        for gate in gates:
            if gate['role']!='write completion':continue
            if c['backend']=='flaxc':site=gate['comment']
            else:
                matches=[g['site'] for g in tree['groups'] if gate['instance'].startswith(g['component']+'/')]
                if len(matches)!=1:raise ValueError('Write-completion gate lacks unique variable ownership')
                site=matches[0]
            group=sites.setdefault(site,{'count':0,'area_mm2':0.})
            group['count']+=1;group['area_mm2']+=float(gate['area_um2'])/1e6
        paths=[p for group in tree['groups'] for p in group['logical_nodes']]
        joins={r['instance'] for r in inventory if not r['cell'].startswith(('FILL','TIE')) and any(r['instance']==p or r['instance'].startswith(p+'/') for p in paths)}
        cost=partition(inventory,wc,joins,row['area_mm2'])
        if abs(cost['completion_joins']['area_mm2']-sum(g['area_mm2'] for g in tree['groups']))>1e-9:raise ValueError('Tree accounting changed')
        if abs(cost['dedicated_loads']['area_mm2']-row['load_area_mm2'])>1e-9:raise ValueError('Qualified load area changed')
        key='/'.join([row['design'],row['backend'],row['profile']])
        evidence[key]={'AND_roles':roles,'write_completion_sites':sites,'completion_trees':tree,'partition':cost,
                       'hashes':{'source':sha(logical),'inventory':sha(native),'qualified_configuration':sha(run/'configuration.json')}}
    for design in dict.fromkeys(r['design'] for r in data['rows']):
        bkey='/'.join([design,'balsa-dual-rail','preset']);fkey='/'.join([design,'flaxc','direct-fields'])
        if bkey not in evidence or fkey not in evidence:continue
        b,f=evidence[bkey]['partition'],evidence[fkey]['partition']
        for group in b:budgets.append({'design':design,'component':group,'balsa_DR_mm2':b[group]['area_mm2'],'flaxc_direct_mm2':f[group]['area_mm2'],'difference_mm2':f[group]['area_mm2']-b[group]['area_mm2']})
        difference=sum(r['difference_mm2'] for r in budgets if r['design']==design)
        expected=by[design,'flaxc','direct-fields']['area_mm2']-by[design,'balsa-dual-rail','preset']['area_mm2']
        if abs(difference-expected)>1e-9:raise ValueError('Area-difference budget does not close')
    result={'scope':'Disjoint native inventory partition; current component costs, not removable savings or intrinsic language costs. Interface/indication/mapping differences remain.',
            'collection_sha256':sha(source),'rows_sha256':hashlib.sha256(json.dumps(data['rows'],sort_keys=True).encode()).hexdigest(),
            'producer_sha256':sha(Path(__file__)),'AND_classifier_sha256':sha(ROOT/'flow/and_gate_roles.py'),
            'profiles':evidence,'area_differences':budgets}
    a.output.mkdir(parents=True);(a.output/'costs.json').write_text(json.dumps(result,indent=2)+'\n')
    with (a.output/'area-partition.csv').open('w') as f:
        w=csv.DictWriter(f,['design','component','balsa_DR_mm2','flaxc_direct_mm2','difference_mm2'],lineterminator='\n');w.writeheader();w.writerows(budgets)
    print('Closed',len({r['design'] for r in budgets}),'area budgets; audited',len(evidence),'qualified DR profiles')


if __name__=='__main__':main()
