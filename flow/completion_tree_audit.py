#!/usr/bin/env python3
"""Read-only completion-tree topology and native cell accounting for DR runs.

This audit does not establish functional qualification or optimization savings.
Balsa support is deliberately limited to a single Breeze procedure; unsupported
structures fail rather than guessing which component a native instance belongs to.
"""
import argparse
from collections import Counter,defaultdict
import csv
import json
from pathlib import Path
import re

from and_gate_roles import hierarchy
from execution import sha


def tree_leaves(nodes,root):
    """Validate a strict tree; return its input slots, rejecting cycles/sharing."""
    drivers={out:(name,inputs) for name,out,inputs in nodes}
    if len(drivers)!=len(nodes):raise ValueError('Duplicate tree output')
    seen=set();leaves=[]
    def visit(wire):
        if wire not in drivers:leaves.append(wire);return
        name,inputs=drivers[wire]
        if name in seen:raise ValueError('Shared or cyclic tree node')
        seen.add(name)
        for value in inputs:visit(value)
    visit(root)
    if len(seen)!=len(nodes):raise ValueError('Unreachable completion node')
    return leaves


def audit(run):
    run=run.resolve();c=json.loads((run/'configuration.json').read_text())
    source=run/'input'/(c['top']+'.v');text=source.read_text();index=hierarchy(text,c['top']);groups={};kinds={}
    hashes={'configuration':sha(run/'configuration.json'),'source':sha(source),
            'inventory':sha(run/'power/physical-inventory.tsv'),'producer':sha(Path(__file__))}
    other=Counter();metadata={}
    if c['backend']=='flaxc':
        for path,node in index.items():
            if node['primitive']!='AL_C2':continue
            if not node['comment'].endswith(' done'):other[node['comment']]+=1;continue
            key=path.rsplit('/',1)[0]+' :: '+node['comment']
            pins=dict(re.findall(r'\.(A|B|Y)\s*\(\s*([^)]*?)\s*\)',node['ports']))
            if set(pins)!={'A','B','Y'}:raise ValueError('Unrecognized C2 pins')
            groups.setdefault(key,[]).append((path,pins['Y'],[pins['A'],pins['B']]))
            kinds[path]='C2'
    elif c['backend']=='balsa-dual-rail':
        breeze=list((run/'input').glob('*.breeze'))
        if len(breeze)!=1:raise ValueError('Expected one Breeze file')
        body=breeze[0].read_text();hashes['breeze']=sha(breeze[0])
        if body.count('(breeze-part ')!=1:raise ValueError('Multiple Breeze procedures require explicit scope support')
        pattern=r'\(component "\$BrzVariable" \((\d+) \d+ "([^"]+)".*; (\d+)\s*$'
        variables=re.findall(pattern,body,re.M)
        if not variables:raise ValueError('No supported Breeze variables')
        for width,name,number in variables:
            prefix='raw/I'+number
            if prefix not in index or not index[prefix]['primitive'].startswith('BrzVariable_'):raise ValueError('Breeze component does not match generated hierarchy')
            key=name;metadata[key]={'width':int(width),'component':prefix};groups[key]=[]
            for path,node in index.items():
                if not path.startswith(prefix+'/') or node['primitive'] not in ['C2','C3']:continue
                if node['ancestors'][-1]!=index[prefix]['primitive']:raise ValueError('Nested completion primitive requires explicit scope support')
                pins=[p.strip() for p in node['ports'].split(',')];arity={'C2':2,'C3':3}[node['primitive']]
                if len(pins)!=arity+1:raise ValueError('Unrecognized Balsa tree pins')
                groups[key].append((path,pins[0],pins[1:]));kinds[path]=node['primitive']
    else:raise ValueError('Expected a dual-rail backend')
    with (run/'power/physical-inventory.tsv').open() as f:inventory=list(csv.DictReader(f,delimiter='\t'))
    result=[];claimed=set()
    for key,nodes in groups.items():
        if not nodes:raise ValueError('Variable has no auditable completion tree')
        outputs={out for name,out,inputs in nodes};inputs={v for name,out,vs in nodes for v in vs}
        roots=outputs-inputs
        if len(roots)!=1:raise ValueError('No unique completion root')
        root=next(iter(roots));leaves=tree_leaves(nodes,root)
        if c['backend']=='balsa-dual-rail':
            expected={f'wack_0n[{i}]' for i in range(metadata[key]['width'])}
            if root!='write_0a' or len(leaves)!=metadata[key]['width'] or set(leaves)!=expected:raise ValueError('Tree does not join all stored-bit acknowledgements')
        paths=[name for name,out,ins in nodes]
        cells=[r for r in inventory if not r['cell'].startswith(('FILL','TIE')) and not r['instance'].rsplit('/',1)[-1].startswith('FLX_MINLOAD_')
               and any(r['instance']==p or r['instance'].startswith(p+'/') for p in paths)]
        if not cells:raise ValueError('Native tree cells not found')
        names={r['instance'] for r in cells}
        if len(names)!=len(cells) or claimed&names:raise ValueError('Native tree cell counted twice')
        claimed.update(names)
        result.append({'site':key,**metadata.get(key,{}),'leaf_slots':len(leaves),'nodes':dict(Counter(kinds[p] for p in paths)),
                       'logical_nodes':paths,'native_cells':len(cells),'area_mm2':sum(float(r['area_um2']) for r in cells)/1e6})
    return {'scope':'Topology-checked completion joins and bound native cell costs; not qualification or isolated savings',
            'backend':c['backend'],'circuit':c['circuit'],'groups':result,'other_c2_by_comment':dict(other),'hashes':hashes}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve previous audits')
    data=audit(a.run);a.output.mkdir(parents=True);(a.output/'trees.json').write_text(json.dumps(data,indent=2)+'\n')
    print(data['backend'],sum(sum(g['nodes'].values()) for g in data['groups']),'join nodes;',sum(g['area_mm2'] for g in data['groups']),'mm2')


if __name__=='__main__':main()
