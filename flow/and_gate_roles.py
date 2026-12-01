#!/usr/bin/env python3
"""Read-only attribution of every native AND2, including all drive strengths.

Uses generated hierarchy/comments plus native inventory. Role totals are a cost
location, not an isolated optimization saving. Unknown ownership stays explicit.
"""
import argparse
import csv
import json
from pathlib import Path
import re

from execution import sha

MODULE=re.compile(r'^module\s+(\w+)\b(.*?)^endmodule',re.M|re.S)
INSTANCE=re.compile(r'^\s*(\w+)\s*(?:#\s*\((?:[^()]|\([^()]*\))*\)\s*)?\s+(\w+)\s*\((.*?)\);[^\n]*',re.M|re.S)


def hierarchy(text,top):
    modules=dict(MODULE.findall(text));index={}
    def walk(kind,prefix='',parents=()):
        for m in INSTANCE.finditer(modules[kind]):
            cell,name,ports=m.groups();path=prefix+name
            if path in index:raise ValueError('Duplicate logical instance: '+path)
            tail=m[0].split('//',1)[1].strip() if '//' in m[0] else ''
            index[path]={'primitive':cell,'ancestors':parents,'ports':ports,'comment':tail}
            if cell in modules:
                if cell in parents:raise ValueError('Recursive module hierarchy')
                walk(cell,path+'/',parents+(cell,))
    walk(top)
    return index


def role(node):
    if node is None:return 'unattributed'
    kind=node['primitive'];comment=node['comment'];parents=node['ancestors']
    if kind in ('C2','C2R','C3','AL_C2'):return 'C-element decomposition'
    if kind=='AL_AND2':
        if ' read ' in comment:return 'gated data read'
        if comment.endswith(' wc'):return 'write completion'
        if comment.endswith(' and'):return 'expression AND node'
        return 'other control/output'
    if kind=='AND2':
        if 'DRLATCH' in parents and 'AO22' in parents:return 'write completion'
        brz=next((n.split('_')[0] for n in reversed(parents) if n.startswith('Brz')),'')
        if brz=='BrzVariable' and 'readReq_' in node['ports']:return 'gated data read'
        if brz.startswith('BrzBinaryFunc'):return 'operator AND node'
        return 'other control/output'
    return 'unattributed'


def attribute(text,top,inventory):
    index=hierarchy(text,top);rows=[];groups={}
    for cell in inventory:
        if not cell['cell'].startswith('AND2_'):continue
        path=cell['instance']
        while path and path not in index:path=path.rsplit('/',1)[0] if '/' in path else ''
        node=index.get(path);label=role(node)
        row={'instance':cell['instance'],'cell':cell['cell'],'area_um2':float(cell['area_um2']),
             'logical_path':path,'primitive':node['primitive'] if node else '',
             'role':label,'comment':node['comment'] if node else ''}
        rows.append(row);group=groups.setdefault(label,{'count':0,'area_mm2':0.0})
        group['count']+=1;group['area_mm2']+=row['area_um2']/1e6
    return rows,groups


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous attribution')
    run=a.run.resolve();config=json.loads((run/'configuration.json').read_text());source=run/'input'/(config['top']+'.v');native=run/'power/physical-inventory.tsv'
    with native.open() as f:inventory=list(csv.DictReader(f,delimiter='\t'))
    rows,groups=attribute(source.read_text(),config['top'],inventory)
    a.output.mkdir(parents=True)
    result={'scope':'All native AND2 drive variants; hierarchy/comment-based roles, not causal savings',
            'backend':config['backend'],'total_gates':len(rows),'groups':groups,
            'hashes':{'source':sha(source),'inventory':sha(native),'producer':sha(Path(__file__))}}
    (a.output/'roles.json').write_text(json.dumps(result,indent=2)+'\n')
    with (a.output/'gates.csv').open('w') as f:w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
    print(config['backend'],len(rows),groups)
