#!/usr/bin/env python3
"""Collect declared controlled cases, revalidating native/replay/power evidence."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re

from common.scripts.minimum_load import libraries
from execution import sha
from power import effective_activity, parse_power, prerequisites
from report import area


def command_hash(path, comment):
    """Ignore only standalone comments/blank lines, never active statements."""
    text='\n'.join(line.strip() for line in path.read_text().splitlines()
                   if line.strip() and not line.lstrip().startswith(comment))
    return hashlib.sha256(text.encode()).hexdigest()


def validate_parent_controls(rows):
    by_id={r['id']:r for r in rows}
    if len(by_id)!=len(rows):raise ValueError('Duplicate controlled case ID')
    for row in rows:
        if not row.get('control_parent_id'):continue
        parent=by_id[row['control_parent_id']]
        factor=row.get('control_factor','placement')
        if factor not in ('placement','loading'):raise ValueError('Unknown controlled factor')
        if parent.get('feedback_policy','explicit-cuts')!=row.get('feedback_policy','explicit-cuts'):
            raise ValueError('Parent differs in feedback policy')
        fixed='load_policy' if factor=='placement' else 'placement_policy'
        if row.get(fixed)!=parent.get(fixed):raise ValueError('Parent differs in '+fixed)
        if factor=='loading':
            for key in ['pre_final_load_graph','pre_final_load_ports']:
                if row['hashes'][key]!=parent['hashes'][key]:
                    raise ValueError('Loading parent differs in pre-rebuild native topology')
        for key in ['source','mapping','active_constraint_commands','normalized_mapped_verilog',
                    'normalized_exported_sdc','full_vectors','activity_vectors']:
            if row['hashes'][key]!=parent['hashes'][key]:
                raise ValueError('Controlled parent differs in '+key+': '+row['id'])
        if row['utilization']!=parent['utilization'] or row['eval_style']!=parent['eval_style']:
            raise ValueError('Controlled parent differs in density/indication style')
        for key in ['core_area_mm2','die_area_mm2']:
            if not math.isclose(row[key],parent[key],abs_tol=1e-12):
                raise ValueError('Controlled parent differs in floorplan geometry')


def collect(root, manifest, lib):
    pins, areas = libraries([lib])[0]
    result = []
    workloads = {}
    corner_views = None
    mappings = {}
    constraints = None
    for case in manifest['cases']:
        batch = root / case['batch']
        run = batch / case['design'] / case['backend']
        config = json.loads((run/'configuration.json').read_text())
        data = json.loads((batch/'reports/comparison.json').read_text())
        row = next(r for r in data['rows'] if r['design']==case['design'] and r['backend']==case['backend'])
        if row['status'] != 'VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION':
            raise ValueError('Case not qualified: '+case['id'])
        if data['area_library_sha256'] != sha(lib):
            raise ValueError('Area library changed')
        if config['source_sha256'] != sha(root/case['source']):
            raise ValueError('Source experiment changed: '+case['id'])
        if config['initial_utilization'] != case['utilization'] or config.get('feedback_policy')!='explicit-cuts':
            raise ValueError('Wrong physical control: '+case['id'])
        placement=config.get('placement_policy','hierarchy-guides')
        if placement != case.get('placement_policy','hierarchy-guides'):
            raise ValueError('Wrong placement policy: '+case['id'])
        loading=config.get('load_policy','incremental')
        if loading!=case.get('load_policy','incremental'):raise ValueError('Wrong load policy')
        physical_log=(run/'innovus-console.log').read_text()
        guide_columns=physical_log.count('-> guide column')
        if placement=='ungrouped' and ('HLS_PLACEMENT_POLICY ungrouped' not in physical_log or guide_columns):
            raise ValueError('Ungrouped policy was not actually applied')
        if config.get('drc_cleanup_passes',0):
            raise ValueError('Diagnostic routing cleanup is not a controlled accepted case')
        if 'HLS_GLOBAL_DRC_CLEANUP' in physical_log:
            raise ValueError('Diagnostic routing cleanup executed in accepted case')
        plan_record=json.loads((run/'out/load-policy/import/load-plan.json').read_text())
        views=sorted((Path(name).name,digest) for name,digest in plan_record['hashes'].items() if name.endswith('.lib'))
        if len(views)!=3 or (corner_views is not None and views!=corner_views):
            raise ValueError('PVT library views differ across controlled cases')
        corner_views=views
        mapping=sha(run/'flow/cells_g3sc.v')
        if case['backend'] in mappings and mappings[case['backend']]!=mapping:
            raise ValueError('Technology mapping changed across controlled cases')
        mappings[case['backend']]=mapping
        constraint=sha(run/'flow/constraints.sdc')
        active_constraints=command_hash(run/'flow/constraints.sdc','#')
        if constraints is not None and active_constraints!=constraints:
            raise ValueError('Common constraint policy changed across cases')
        constraints=active_constraints
        if case['backend']=='flaxc' and config.get('flaxc_eval_style','dr') != case['eval_style']:
            raise ValueError('Wrong indication style: '+case['id'])
        power = json.loads((run/'power/evidence.json').read_text())
        activity, vcd = prerequisites(run, power.get('activity_label','route-typical-activity'))
        measured = area(run, areas)
        if not measured['native_inventory_crosschecked'] or not math.isclose(measured['area_mm2'],row['area_mm2'],abs_tol=1e-10):
            raise ValueError('Native area mismatch: '+case['id'])
        for field, name in [('report_sha256','reports/power.rpt'),('power_detail_sha256','power-detail.rpt'),('power_script_sha256','power.tcl')]:
            if power[field] != sha(run/'power'/name):
                raise ValueError('Power input changed: '+case['id'])
        values = parse_power(run/'power/reports/power.rpt',run/'power/console.log',activity)
        effective_activity((run/'power/power-detail.rpt').read_text())
        if not math.isclose(values['total_w']*1e6,row['total_power_uw'],rel_tol=1e-12):
            raise ValueError('Power value mismatch')
        hashes = tuple(sha(run/'verification'/label/'vectors.hex') for label in ['route-typical',power.get('activity_label','route-typical-activity')])
        if case['design'] in workloads and workloads[case['design']] != hashes:
            raise ValueError('Workload mismatch: '+case['design'])
        workloads[case['design']] = hashes
        if case['backend']=='flaxc':
            stats=json.loads((run/'input'/(config['top']+'.stats.json')).read_text())
            variable_bits=sum(m['register_bits']*m['instances'] for m in stats['modules'].values())
        else:
            # These declared cases have one instance of each source procedure.
            source=Path(config['compile_commands'][0][-1])
            breeze=(run/'input'/source.with_suffix('.breeze')).read_text()
            variable_bits=sum(map(int,re.findall(r'\(component "\$BrzVariable" \((\d+)\s',breeze)))
        log=(run/'genus-console.log').read_text()
        initial=re.search(r'^INFO: preserved (\d+) G3SC_T5 instances',log,re.M)
        categories={k:{'cells':0,'area_mm2':0.0} for k in
                    ['C-element mapped gates','Ordinary drive buffers','Dedicated loads','Protected delays','Remaining active']}
        with (run/'power/physical-inventory.tsv').open() as stream:
            for cell in csv.DictReader(stream,delimiter='\t'):
                if cell['cell'].startswith('FILL'):continue
                name=cell['instance'].rsplit('/',1)[-1]
                if 'cdn_loop_breaker' in cell['instance']:
                    raise ValueError('Automatic loop buffers reappeared in physical layout')
                kind=('Dedicated loads' if name.startswith('FLX_MINLOAD_') else
                      'Protected delays' if cell['cell']=='DLY4_X1RL_T5' else
                      'C-element mapped gates' if name in ('c_or','c_and','c_fb','c_out','n_fb','n_hold') else
                      'Ordinary drive buffers' if cell['cell'].startswith('CLKBUF') else 'Remaining active')
                categories[kind]['cells']+=1
                categories[kind]['area_mm2']+=float(cell['area_um2'])/1e6
        if sum(v['cells'] for v in categories.values())!=measured['active_cells'] or not math.isclose(
                sum(v['area_mm2'] for v in categories.values()),measured['area_mm2'],abs_tol=1e-10):
            raise ValueError('Area categories do not account for native layout')
        result.append({
            'id':case['id'],'group':case['group'],'design':case['design'],
            'backend':case['backend'],'profile':case['profile'],'eval_style':case.get('eval_style'),
            'placement_policy':placement,'load_policy':loading,'feedback_policy':config['feedback_policy'],
            'control_factor':case.get('control_factor','placement'),'control_parent_id':case.get('control_parent_id'),
            'guide_columns':guide_columns,
            'utilization':case['utilization'],'source_variable_bits':variable_bits,
            'initial_mapped_cells':int(initial[1]),'active_cells':measured['active_cells'],
            'area_mm2':measured['area_mm2'],'total_power_uw':values['total_w']*1e6,
            'core_area_mm2':measured['core_area_mm2'],'die_area_mm2':measured['die_area_mm2'],
            'final_active_utilization':measured['area_mm2']/measured['core_area_mm2'],
            'modeled_energy_nj_per_operation':values['modeled_energy_j_per_operation']*1e9,
            'load_cells':measured['dedicated_load_cells'],'delay_cells':measured['preserved_delay_cells'],
            'status':'VERIFIED_WITH_CLAMPING_POWER_ESTIMATED',
            'area_categories':categories,
            'run_relative':str(run.relative_to(root)),
            'hashes':{'configuration':sha(run/'configuration.json'),'source':sha(root/case['source']),
                      'mapping':mapping,'common_constraints':constraint,
                      'active_constraint_commands':active_constraints,
                      'normalized_mapped_verilog':command_hash(run/'out'/(config['top']+'_syn_apr.v'),'//'),
                      'normalized_exported_sdc':command_hash(run/'out'/(config['top']+'_syn.sdc'),'#'),
                      'power_evidence':sha(run/'power/evidence.json'),'routed_netlist':measured['netlist_sha256'],
                      'full_vectors':hashes[0],'activity_vectors':hashes[1],
                      'pre_final_load_graph':sha(run/'out/load-policy'/{'rebuild-final':'rebuild','reconcile-final':'reconcile/before'}.get(loading,'postroute')/'physical-pins.tsv'),
                      'pre_final_load_ports':sha(run/'out/load-policy'/{'rebuild-final':'rebuild','reconcile-final':'reconcile/before'}.get(loading,'postroute')/'primary-ports.tsv')},
        })
    validate_parent_controls(result)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',type=Path);parser.add_argument('--library',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():parser.error('Preserve existing reports; choose a fresh output directory')
    root=Path(__file__).resolve().parent.parent
    manifest=json.loads(args.cases.read_text())
    data=collect(root,manifest,args.library)
    args.output.mkdir(parents=True)
    report={'scope':'Controlled finite verification with clamping; modeled power; not formal/timing/analog signoff',
            'producer_sha256':sha(Path(__file__)),
            'cases_manifest_sha256':sha(args.cases),'area_library_sha256':sha(args.library),
            'preserved_failures':manifest.get('preserved_failures',[]),'cases':data}
    (args.output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    fields=[k for k in data[0] if k not in ('hashes','run_relative','area_categories')]
    with (args.output/'results.csv').open('w') as stream:
        writer=csv.DictWriter(stream,fields,extrasaction='ignore');writer.writeheader();writer.writerows(data)
    with (args.output/'area-breakdown.csv').open('w') as stream:
        writer=csv.DictWriter(stream,['id','category','cells','area_mm2']);writer.writeheader()
        for row in data:
            for category,values in row['area_categories'].items():
                writer.writerow({'id':row['id'],'category':category,**values})
    print('Validated cases:',len(data),'output:',args.output)
