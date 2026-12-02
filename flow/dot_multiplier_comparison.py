#!/usr/bin/env python3
"""Bind new multiplier controls to the preserved, qualified dot reference.

No EDA is launched. New rows must come from source_copy_collect; historical
reference rows retain their original qualification and artifact identities.
"""
import argparse
from collections import Counter
import csv
import json
import math
from pathlib import Path
import re

from and_gate_roles import hierarchy
from execution import sha
from methodology_report import command_hash
from source_copy_publish import GOOD, index_rows

ROOT = Path(__file__).resolve().parent.parent


def structure_and_area(run, row):
    config = json.loads((run/'configuration.json').read_text())
    source = run/'input'/(config['top']+'.v')
    logical = hierarchy(source.read_text(), config['top'])
    primitive_counts = Counter(n['primitive'] for n in logical.values())
    if config['backend']=='flaxc':
        stats=json.loads((run/'input'/(config['top']+'.stats.json')).read_text())
        variable_bits=sum(m['register_bits']*m['instances'] for m in stats['modules'].values())
    else:
        variable_bits=sum(int(n['primitive'].split('_')[1]) for n in logical.values()
                          if n['primitive'].startswith(('BrzVariable_','BrzInitVariable_')))
    groups = {}
    with (run/'power/physical-inventory.tsv').open() as stream:
        inventory = list(csv.DictReader(stream, delimiter='\t'))
    for cell in inventory:
        if cell['cell'].startswith('FILL'):
            continue
        path = cell['instance']
        name = path.rsplit('/',1)[-1]
        # Disjoint classification: inserted loads/delays/ties first; a remaining
        # gate inherits its closest recognizable generated semantic ancestor.
        if name.startswith('FLX_MINLOAD_'):
            group = 'dedicated loads'
        elif cell['cell'].startswith('TIE'):
            group = 'tie cells'
        elif cell['cell'] == 'DLY4_X1RL_T5':
            group = 'protected delays'
        else:
            while path and path not in logical:
                path = path.rsplit('/',1)[0] if '/' in path else ''
            node = logical.get(path)
            ancestry = ([node['primitive'], *reversed(node['ancestors'])] if node else [])
            if any(k.startswith(('BrzVariable_', 'BrzInitVariable_')) for k in ancestry):
                group = 'variable interfaces including storage/read/write completion'
            elif any(k.startswith(('BrzBinaryFunc', 'BrzUnaryFunc')) for k in ancestry):
                group = 'computational operator templates'
            elif 'AL_SRL' in ancestry:
                group = 'FlaxC storage primitive'
            elif node and node['primitive'] in ['AL_AND2','AL_OR2','AL_NOR2','AL_INV'] and node['comment'].endswith((' and',' or',' not')):
                group = 'FlaxC expression logic'
            else:
                group = 'other control/selection/completion/buffers'
        target = groups.setdefault(group, {'cells':0, 'area_mm2':0.0})
        target['cells'] += 1
        target['area_mm2'] += float(cell['area_um2'])/1e6
    if sum(g['cells'] for g in groups.values()) != row['active_cells'] or not math.isclose(
            sum(g['area_mm2'] for g in groups.values()), row['area_mm2'], abs_tol=1e-10):
        raise ValueError('Disjoint area partition does not close')
    return {'groups':groups, 'logical_variable_bits':variable_bits,
            'generated_primitive_inventory':dict(primitive_counts),
            'hashes':{'generated_netlist':sha(source),
                      'native_inventory':sha(run/'power/physical-inventory.tsv')}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('collection', type=Path)
    p.add_argument('--reference-root', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('Preserve previous publications')
    reference_file = a.reference_root/'published-results/reference-v2-2026-12-01/results.json'
    reference = json.loads(reference_file.read_text())
    new_file = a.collection/'results.json'
    new = json.loads(new_file.read_text())
    fresh = new['rows']; index_rows(fresh)
    if {(r['design'],r['backend'],r['profile']) for r in fresh} != {
        ('dot4_stream',b,'unrolled-multiply') for b in ['balsa-bundled-data','balsa-dual-rail']}:
        raise ValueError('Unexpected architecture-control cohort')
    for key_old,key_new in [('area_library_sha256','area_library_sha256'),
                            ('library_views','library_views'),
                            ('active_constraints_sha256','constraints_sha256'),
                            ('external_environment','external_environment')]:
        if any(r['status']==GOOD for r in fresh) and reference[key_old] != new[key_new]:
            raise ValueError('Reference/control context differs: '+key_old)
    historical = [dict(r, profile='iterative' if r['backend']!='flaxc' else 'native-multiply')
                  for r in reference['rows'] if r['design']=='dot4_stream']
    if len(historical)!=3 or any(r['status']!=GOOD for r in historical):
        raise ValueError('Historical dot reference is not fully qualified')
    for r in historical:
        run = a.reference_root/r['run_relative']
        config = json.loads((run/'configuration.json').read_text())
        files = {'configuration':run/'configuration.json',
                 'mapping':run/'flow/cells_g3sc.v',
                 'elaboration_inventory':run/'out/elaboration-instances.tsv',
                 'area_inventory':run/'power/physical-inventory.tsv',
                 'power':run/'power-comparison-v2/evidence.json',
                 'routed_netlist':run/'out'/(config['top']+'_gen3_pnr.v'),
                 'full_vectors':run/'verification/route-typical/vectors.hex',
                 'activity_vectors':run/'verification/route-typical-activity-comparison-v2/vectors.hex'}
        if any(sha(path)!=r['hashes'][key] for key,path in files.items()):
            raise ValueError('Historical reference artifact changed')
    rows=[];audits=[];context=[]
    for r in [*historical,*fresh]:
        old = r['profile']!='unrolled-multiply'
        run = ((a.reference_root if old else ROOT)/r['run_relative'] if old or r['status']==GOOD else
               ROOT/'runs/demos'/r['run_id']/r['design']/r['backend'])
        r = dict(r)
        r['evidence_cohort'] = 'preserved-reference-v2' if old else 'new-independent-source-collection'
        if r['status']==GOOD:
            config = json.loads((run/'configuration.json').read_text())
            if any(config[k]!=v for k,v in reference['policies'].items()) or config['initial_utilization']!=.5:
                raise ValueError('Physical policy differs from reference')
            if not old:
                base = next(x for x in historical if x['backend']==r['backend'])
                parent_run = a.reference_root/base['run_relative']
                parent_config = json.loads((parent_run/'configuration.json').read_text())
                if sha(run/'flow/cells_g3sc.v')!=base['hashes']['mapping']:
                    raise ValueError('Backend mapping differs')
                if config.get('optional_espresso_available')!=parent_config.get('optional_espresso_available'):
                    raise ValueError('Balsa optimizer environment differs')
                if r['hashes']['full_vectors']!=base['hashes']['full_vectors'] or r['hashes']['activity_vectors']!=base['hashes']['activity_vectors']:
                    raise ValueError('Full or activity stimuli differ')
                if r['activity_coverage']!=base['activity_coverage']:
                    raise ValueError('Covered workload differs')
                # Preserve script differences rather than equating scripts solely
                # because their declared policy names are the same.
                changed=[]
                for f in sorted((run/'flow').rglob('*')):
                    if not f.is_file() or '__pycache__' in f.parts:continue
                    rel=f.relative_to(run/'flow');parent=parent_run/'flow'/rel
                    if parent.is_file() and sha(f)!=sha(parent):
                        changed.append({'file':str(rel),'reference_sha256':sha(parent),'new_sha256':sha(f)})
                context.append({'backend':r['backend'],'changed_copied_flow_files':changed,
                                'constraints_match':command_hash(run/'flow/constraints.sdc','#')==reference['active_constraints_sha256']})
            r['area_partition'] = structure_and_area(run,r)
            audits.append({'backend':r['backend'],'profile':r['profile'],**r['area_partition']})
        elif (run/'out/electrical.json').exists():
            certificate=run/'out/electrical.json';native=json.loads(certificate.read_text())
            log=run/'innovus-console.log';text=log.read_text()
            report=run/'out/reports/drc_gen3.rpt'
            before=text.split('HLS_LOAD_POLICY rebuild-final',1)[0]
            prior=re.findall(r'#Total number of DRC violations = (\d+)',before)
            r['native_rejection']={
                'geometry':native['geometry'],
                'electrical_limits_passed':{x['corner']:x['electrical_limits_passed'] for x in native['corners']},
                'last_drc_count_before_final_load_rebuilding':int(prior[-1]) if prior else None,
                'final_short_count':len(re.findall(r'^SHORT:',report.read_text(),re.M)),
                'hashes':{'electrical_certificate':sha(certificate),'drc_report':sha(report),'native_log':sha(log)},
                'scope':'Rejected geometry, not qualified physical metrics. Counts do not identify which individual shorts persisted or arose later.'}
        rows.append(r)
    changes=[]
    for r in fresh:
        if r['status']!=GOOD:continue
        base=next(x for x in historical if x['backend']==r['backend'])
        changes.append({'backend':r['backend'],**{k:100*(r[k]/base[k]-1)
                         for k in ['area_mm2','power_uw','active_cells','mapped_before_constraints_area_mm2']}})
    data={'scope':'Whole dot-product architecture controls; finite clamped verification, modeled power, not signoff',
          'hashes':{'reference_publication':sha(reference_file),'new_collection':sha(new_file),'producer':sha(Path(__file__))},
          'policies':reference['policies'],'rows':rows,'within_balsa_percent_changes':changes,'context_audit':context}
    def clean(value):
        if isinstance(value,str):
            return value.replace(str(ROOT)+'/', '').replace(str(a.reference_root.resolve())+'/', 'reference-checkout/')
        if isinstance(value,list):return [clean(x) for x in value]
        if isinstance(value,dict):return {k:clean(v) for k,v in value.items()}
        return value
    data=clean(data)
    a.output.mkdir(parents=True)
    (a.output/'results.json').write_text(json.dumps(data,indent=2)+'\n')
    fields=['backend','profile','status','active_cells','area_mm2','load_area_mm2','power_uw','leakage_power_uw','dynamic_power_uw','full_transactions_per_corner','evidence_cohort']
    with (a.output/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore',lineterminator='\n');w.writeheader();w.writerows(rows)
    with (a.output/'area-partition.csv').open('w') as f:
        w=csv.DictWriter(f,['backend','profile','category','cells','area_mm2'],lineterminator='\n');w.writeheader()
        for r in rows:
            for category,value in r.get('area_partition',{}).get('groups',{}).items():
                w.writerow({'backend':r['backend'],'profile':r['profile'],'category':category,**value})
    lines=['# Dot product: multiplier architecture control','',
           '[CSV](results.csv) · [Evidence and script differences](results.json) · [Native area partition](area-partition.csv) · [Study protocol](../../docs/DOT-MULTIPLIER-ARCHITECTURE.md)','',
           '| Flow | Multiplier | Source code | Logical variable bits | Active cells | Mapped area mm² | Routed cell area mm² | Modeled µW | Qualification |',
           '|---|---|---|---:|---:|---:|---:|---:|---|']
    for r in rows:
        good=r['status']==GOOD
        path=('designs/dot4_stream/dot.flx' if r['backend']=='flaxc' else
              'designs/dot4_stream/variants/unrolled-multiply.balsa' if r['profile']=='unrolled-multiply' else
              'designs/dot4_stream/dot_stream.balsa')
        if not (ROOT/path).is_file():raise ValueError('Missing implementation source: '+path)
        values=[r['backend'],r['profile'],f'[Source](../../{path})',str(r['area_partition']['logical_variable_bits']) if good else '—',
                str(r['active_cells']) if good else '—',f"{r['mapped_before_constraints_area_mm2']:.5f}" if good else '—',
                f"{r['area_mm2']:.5f}" if good else '—',f"{r['power_uw']:.5f}" if good else '—','PASS' if good else r['status']]
        lines.append('| '+' | '.join(values)+' |')
    lines+=['','Balsa bundled and DR use the same source per multiplier architecture; their encoding differs during netlisting. Source links do not imply physical qualification for the rejected expanded-DR row.','',
            '## Within-Balsa architecture changes','',
            'These compare the new expanded multiplier against the preserved iterative baseline, separately for each encoding.','',
            '| Encoding | Mapped area change | Routed area change | Active-cell change | Modeled-power change |',
            '|---|---:|---:|---:|---:|']
    for r in changes:
        lines.append('| '+' | '.join([r['backend'],*[f"{r[k]:+.2f}%" for k in ['mapped_before_constraints_area_mm2','area_mm2','active_cells','power_uw']]])+' |')
    lines+=['','## What PASS means','',
            'New rows independently pass full 816-frame expected-output replay at each routed timing corner, native electrical/DRC/connectivity and graph/load checks, real cut-input SDF handling, covered nominal workload power and known dedicated-load input states. Historical rows retain their earlier independent qualification; saved configuration, mapping, elaboration/native inventory, routed netlist, named power and stimulus hashes are checked against that publication. Failed new rows have no primary physical metrics.','',
            'The multiplier separately passes all 65,536 byte-operand pairs in Breeze, plus 816 full frames. Both generated Balsa encodings pass structural Xcelium and an architecture audit of seven 16-bit adds, eight byte-wide ANDs, no explicit multiplier variables and no runtime multiplier loop. [Functional evidence and waveforms](../dot-multiplier-functional-2026-12-02/README.md).','',
            'All physical rows use 50% initial utilization, ungrouped placement, explicit feedback cuts and rebuild-final minimum loading. The same library views, active constraints, driver/load settings and full/covered stimuli are checked. Backend mapping and optional expression-optimizer availability match each historical Balsa parent. Changed copied scripts are recorded explicitly in results.json; policy equality alone is not byte-identical script provenance.','',
            'The newer APR script adds reconcile-final branches, but these runs select rebuild-final; its active reconstruction/placement sequence matches the baseline. runtime.tcl adds an accepted policy name. rebuild_loads.py adds an optional namespace parameter whose default remains the original import-load namespace. These differences are disclosed rather than described as identical source files.','',
            'Power is nominal Liberty/extracted-RC modeled power over the same 64 measured operations after three warmups. Negative-delay clamping is accepted. Finite tests are not formal, analog, timing-model, antenna or bending signoff; no qualified performance ranking is implied.','',
            'Cell area is the sum of active native cells, including required load/tie/delay cells and excluding fillers. This is not die/core area. Logical storage bits are not physical cell counts. Operator groups and variable interfaces have different backend protocol boundaries; their current costs are not guaranteed savings.','',
            'The architecture control matches the partial-product/addition chain rather than physical gates: FlaxC AIG simplification and Balsa generic arithmetic/indication templates remain different. No original preset or compiler was edited. Both Balsa design points remain available.']
    lines+=['','## Expanded dual rail: rejected layout','',
            'Structural Xcelium passes, but final native DRC reports three shorts (one MT1, two MT2). Connectivity and all three corners\' accepted electrical-limit checks pass. The router already reported two shorts before final load rebuilding; final count is three. Counts do not prove which specific defects persisted or which command caused a new defect. Routed simulation and power remain unperformed for this rejected case. No retry, waiver, density change or target repair was applied. See the retained local native report and the rejection-certificate hashes in results.json.']
    (a.output/'README.md').write_text('\n'.join(lines)+'\n')
    print('Published',len(rows),'rows;',sum(r['status']==GOOD for r in rows),'qualified')


if __name__=='__main__':
    main()
