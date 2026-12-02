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

sys.path.insert(0,str(Path(__file__).resolve().parent))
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


def saved_data_main():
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




def read_rows(path):
    with path.open() as f:return list(csv.DictReader(f,delimiter='\t'))


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_rows(path,rows,fields):
    with path.open('w') as f:
        w=csv.DictWriter(f,fields,delimiter='\t',extrasaction='ignore',lineterminator='\n')
        w.writeheader();w.writerows(rows)


def input_hashes(paths):return {str(Path(p).resolve()):digest(p) for p in paths}


def verify_hashes(records):
    for name,value in records.items():
        if digest(name)!=value:raise ValueError('Reconciliation input changed: '+name)


def completion(plan):
    return 'HLS_LOAD_RECONCILE_COMPLETED keep %d remove %d add %d'%(len(plan['keep']),len(plan['remove']),len(plan['add']))


def plan_native(root,library_paths,driver,external_load):
    library_paths=[Path(p).resolve() for p in library_paths]
    if len(library_paths)!=3 or len(set(library_paths))!=3:
        raise ValueError('Require three distinct corner views')
    root=root.resolve();base=root/'load-policy';work=base/'reconcile';before=work/'before';post=base/'postroute'
    post.mkdir(parents=True,exist_ok=True)
    manifest=base/'import/load-plan.tsv';pins=before/'physical-pins.tsv';ports=before/'primary-ports.tsv'
    corners=minimum_load.libraries(library_paths)
    if len(corners)!=3:raise ValueError('Require three corner views')
    result=make_plan(corners,read_rows(manifest),read_rows(pins),read_rows(ports),driver,external_load)
    names={r['instance'] for r in result['keep']+result['remove']}
    virtual=work/'virtual-pins.tsv'
    write_rows(virtual,[r for r in read_rows(pins) if r['instance'] not in names],['instance','cell','pin','net'])
    files=[manifest,pins,ports,virtual,Path(__file__),Path(minimum_load.__file__),Path(rebuild_loads.__file__),*library_paths]
    for key in ('keep','remove','add'):
        path=work/(key+'.tsv');write_rows(path,result[key],['instance','cell','pin','net']);files.append(path)
    final=post/'load-plan.tsv';write_rows(final,result['final_loads'],['instance','cell','pin','net']);files.append(final)
    result.update(schema_version=1,libraries=[str(p.resolve()) for p in library_paths],driver=driver,external_load_pf=external_load,
                  hashes=input_hashes(files))
    (work/'plan.json').write_text(json.dumps(result,indent=2)+'\n')
    desired=dict(result['preferred_plan'],loads=result['final_loads'],load_placement_policy='reconcile-final',
                 reconciliation_schema=1,
                 hashes={**result['hashes'],str((work/'plan.json').resolve()):digest(work/'plan.json')})
    (post/'load-plan.json').write_text(json.dumps(desired,indent=2)+'\n')
    print('HLS_LOAD_RECONCILE_PLANNED',len(result['keep']),len(result['remove']),len(result['add']))


def bound_plan(root):
    root=root.resolve();base=root/'load-policy';work=base/'reconcile';post=base/'postroute/load-plan.json'
    plan=json.loads((work/'plan.json').read_text());desired=json.loads(post.read_text())
    if plan.get('schema_version')!=1 or desired.get('reconciliation_schema')!=1 or desired.get('load_placement_policy')!='reconcile-final':
        raise ValueError('Unrecognized reconciliation receipt schema/policy')
    libraries=[Path(p).resolve() for p in plan['libraries']]
    if len(set(libraries))!=3:raise ValueError('Incomplete three-corner reconciliation inputs')
    required=[base/'import/load-plan.tsv',work/'before/physical-pins.tsv',work/'before/primary-ports.tsv',work/'virtual-pins.tsv',
              *[work/(key+'.tsv') for key in ('keep','remove','add')],base/'postroute/load-plan.tsv',
              *[root.parent/'flow/scripts'/name for name in ('reconcile_loads.py','minimum_load.py','rebuild_loads.py')],*libraries]
    required={str(p.resolve()) for p in required}
    if set(plan['hashes'])!=required or set(desired['hashes'])!=required|{str((work/'plan.json').resolve())}:
        raise ValueError('Incomplete reconciliation input hashes')
    verify_hashes(plan['hashes']);verify_hashes(desired['hashes'])
    if (work/'completed.txt').read_text().strip()!=completion(plan):raise ValueError('Native reconciliation did not complete')
    return plan,desired


def final_files(root,top):
    work=root/'load-policy/reconcile'
    return [root/'load-policy/postroute/load-plan.json',work/'plan.json',work/'completed.txt',
            work/'final/physical-pins.tsv',work/'final/primary-ports.tsv',root/(top+'_gen3_pnr.v'),
            root/'reports/drc_gen3.rpt',root/'reports/conn_gen3.rpt',
            *[root/'corners'/(corner+'.sdf') for corner in ('typical','slow','fast')]]


def verify_final(root,top):
    root=root.resolve();base=root/'load-policy';work=base/'reconcile';post=base/'postroute/load-plan.json'
    plan,desired=bound_plan(root)
    before=work/'before';after=work/'final'
    original=read_rows(base/'import/load-plan.tsv');before_pins=read_rows(before/'physical-pins.tsv');before_ports=read_rows(before/'primary-ports.tsv')
    corners=minimum_load.libraries([Path(p) for p in plan['libraries']])
    expected=make_plan(corners,original,before_pins,before_ports,plan['driver'],plan['external_load_pf'])
    for key in ('keep','remove','add','final_loads','preferred_plan'):
        if plan[key]!=expected[key]:raise ValueError('Reconciliation is not the independently recomputed plan: '+key)
    if desired['loads']!=expected['final_loads']:raise ValueError('Saved final load plan differs')
    final_pins=read_rows(after/'physical-pins.tsv');final_ports=read_rows(after/'primary-ports.tsv')
    # Reuse the same all-corner single-input/unused-output ownership checks.
    removable(desired['loads'],final_pins,final_ports,corners,
              prefixes=('FLX_MINLOAD_import_','FLX_MINLOAD_reconcile_'))
    old_names={r['instance'] for r in original};new_names={r['instance'] for r in desired['loads']}
    canonical=lambda rows:sorted(tuple(sorted(r.items())) for r in rows)
    if canonical([r for r in before_pins if r['instance'] not in old_names])!=canonical([r for r in final_pins if r['instance'] not in new_names]):
        raise ValueError('Non-load connectivity or cell types changed after reconciliation')
    if canonical(before_ports)!=canonical(final_ports):raise ValueError('Primary port graph changed')
    files=final_files(root,top)
    certificate={'status':'VERIFIED_RECONCILIATION_GRAPH_NOT_FUNCTIONAL_OR_PHYSICAL_PASS',
                 'nonload_graph_unchanged':True,'final_load_multiset_matches_fresh_plan':True,
                 'counts':{k:len(plan[k]) for k in ('keep','remove','add','final_loads')},
                 'hashes':{**desired['hashes'],**input_hashes(files)}}
    (after/'evidence.json').write_text(json.dumps(certificate,indent=2)+'\n')
    print('HLS_LOAD_RECONCILE_GRAPH_VERIFIED_NOT_FUNCTIONAL_ACCEPTANCE')
    return certificate


def check_receipt(run):
    root=(Path(run)/'out').resolve();work=root/'load-policy/reconcile'
    plan,desired=bound_plan(root)
    config=json.loads((Path(run)/'configuration.json').read_text())
    evidence=json.loads((work/'final/evidence.json').read_text())
    if evidence['status']!='VERIFIED_RECONCILIATION_GRAPH_NOT_FUNCTIONAL_OR_PHYSICAL_PASS':
        raise ValueError('Missing final native reconciliation graph proof')
    if not evidence.get('nonload_graph_unchanged') or not evidence.get('final_load_multiset_matches_fresh_plan'):
        raise ValueError('Reconciliation graph proof is incomplete')
    if evidence.get('counts')!={key:len(plan[key]) for key in ('keep','remove','add','final_loads')}:
        raise ValueError('Reconciliation receipt counts differ from action lists')
    required=set(desired['hashes'])|{str(p.resolve()) for p in final_files(root,config['top'])}
    if set(evidence['hashes'])!=required:raise ValueError('Incomplete final reconciliation proof hashes')
    verify_hashes(evidence['hashes'])
    inventory=Path(run)/'power/physical-inventory.tsv'
    if inventory.exists():
        loads=[r for r in read_rows(inventory) if r['instance'].rsplit('/',1)[-1].startswith('FLX_MINLOAD_')]
        actual={r['instance']:r['cell'] for r in loads}
        if len(actual)!=len(loads):raise ValueError('Duplicate restored physical load')
        wanted={r['instance']:r['cell'] for r in json.loads((root/'load-policy/postroute/load-plan.json').read_text())['loads']}
        if actual!=wanted:raise ValueError('Restored physical loads differ from reconciliation plan')
    return evidence


def main():
    p=argparse.ArgumentParser(description='Plan/verify load reconciliation; never invokes EDA')
    modes=p.add_mutually_exclusive_group(required=True);modes.add_argument('--plan',action='store_true');modes.add_argument('--verify',action='store_true')
    p.add_argument('--root',type=Path,required=True);p.add_argument('--library',type=Path,action='append')
    p.add_argument('--driver');p.add_argument('--output-load-pf',type=float);p.add_argument('--top');a=p.parse_args()
    if a.plan:
        if not a.library or not a.driver or a.output_load_pf is None:p.error('Planning needs libraries, driver and external load')
        plan_native(a.root,a.library,a.driver,a.output_load_pf)
    else:
        if not a.top:p.error('Verification needs --top')
        verify_final(a.root,a.top)


if __name__=='__main__':main()
