#!/usr/bin/env python3
"""Prototype only: plan exact final loads with minimum physical replacement.

Does not invoke EDA or modify a design. Native integration is deliberately
deferred until the immutable reference cohort finishes.
"""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent/'common/scripts'))
from minimum_load import plan as minimum_plan
from rebuild_loads import removable
import minimum_load
import rebuild_loads


def actions(owned,pins,desired):
    """Allocate a validated desired multiset among reusable and new cells."""
    names={r['instance'] for r in owned}
    if len(names)!=len(owned):raise ValueError('Duplicate owned load')
    pinmap={(r['instance'],r['pin']):r for r in pins}
    if len(pinmap)!=len(pins):raise ValueError('Duplicate physical pin')
    available=defaultdict(list)
    for r in owned:
        actual=pinmap[r['instance'],r['pin']]
        if actual['cell']!=r['cell']:raise ValueError('Owned cell type changed')
        available[actual['net'],r['cell'],r['pin']].append(dict(r,net=actual['net']))
    for cells in available.values():cells.sort(key=lambda r:r['instance'],reverse=True)
    existing={r['instance'] for r in pins};keep=[];add=[];final=[];index=0
    for r in sorted(desired,key=lambda r:(r['net'],r['cell'],r['pin'],r['instance'])):
        key=r['net'],r['cell'],r['pin']
        if available[key]:
            cell=available[key].pop();keep.append(cell)
            final.append(dict(r,instance=cell['instance']))
        else:
            while True:
                name='FLX_MINLOAD_reconcile_%06d'%index;index+=1
                if name not in existing:break
            existing.add(name);cell=dict(r,instance=name);add.append(cell);final.append(cell)
    remove=sorted([r for remaining in available.values() for r in remaining],key=lambda r:r['instance'])
    if {r['instance'] for r in keep+remove}!=names or len(keep)+len(remove)!=len(names):
        raise ValueError('Incomplete owned-cell partition')
    counts=lambda rows:Counter((r['net'],r['cell'],r['pin']) for r in rows)
    if counts(final)!=counts(desired):raise ValueError('Final desired multiset changed')
    if len({r['instance'] for r in final})!=len(final):raise ValueError('Final instance collision')
    return {'status':'PLAN_ONLY_NOT_NATIVE_OR_FUNCTIONAL_PASS','keep':keep,'remove':remove,'add':add,'final_loads':final}


def make_plan(corners,manifest,pins,ports,driver,external_load):
    # Reuse the existing all-corner ownership/output validation. No native
    # deletion is required to compute the same fresh zero-wire plan.
    owned=removable(manifest,pins,ports,corners)
    names={r['instance'] for r in owned}
    virtual=[r for r in pins if r['instance'] not in names]
    preferred=minimum_plan(corners,virtual,ports,driver,external_load)
    result=actions(owned,pins,preferred['loads'])
    result['preferred_plan']=preferred
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path,help='Retained rebuild-final run with pre/post snapshots')
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve earlier diagnostic plans')
    run=a.run;root=run/'out/load-policy'
    sources={'manifest':root/'import/load-plan.tsv','pins':root/'rebuild/physical-pins.tsv',
             'ports':root/'rebuild/primary-ports.tsv','saved_desired':root/'postroute/load-plan.tsv',
             'saved_plan':root/'postroute/load-plan.json','runtime':run/'flow/runtime.tcl',
             'prototype':Path(__file__),'planner':Path(minimum_load.__file__),
             'ownership_validator':Path(rebuild_loads.__file__)}
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    saved=json.loads(sources['saved_plan'].read_text())
    views={Path(k):v for k,v in saved['hashes'].items() if k.endswith('.lib')}
    if len(views)!=3 or any(sha(path)!=digest for path,digest in views.items()):
        raise ValueError('Saved all-corner library inputs changed')
    def rows(path):
        with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))
    settings=dict(re.findall(r'^set (FLX_DRIVER|FLX_OUTPUT_LOAD_PF) ([^\n]+)$',sources['runtime'].read_text(),re.M))
    result=make_plan(minimum_load.libraries(sorted(views)),rows(sources['manifest']),rows(sources['pins']),
                     rows(sources['ports']),settings['FLX_DRIVER'],float(settings['FLX_OUTPUT_LOAD_PF']))
    keys=lambda records:Counter((r['net'],r['cell'],r['pin']) for r in records)
    if keys(result['final_loads'])!=keys(rows(sources['saved_desired'])):
        raise ValueError('Virtual desired plan differs from actual saved reconstruction')
    config=json.loads((run/'configuration.json').read_text())
    evidence={'scope':'Virtual planning and exact saved final load multiset only; no EDA or native repair performed',
              'backend':config['backend'],'status':'EXACT_SAVED_MULTISET_NOT_PHYSICAL_PASS',
              'counts':{key:len(result[key]) for key in ('keep','remove','add','final_loads')},
              'hashes':{key:sha(path) for key,path in sources.items()},
              'library_hashes':{path.name:digest for path,digest in views.items()}}
    a.output.mkdir(parents=True)
    (a.output/'actions.json').write_text(json.dumps(result,indent=2)+'\n')
    (a.output/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(evidence['status'],evidence['counts'])


if __name__=='__main__':main()
