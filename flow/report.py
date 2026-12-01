#!/usr/bin/env python3
"""Publish gated area/power results while retaining failed/incomplete rows."""
import argparse
from collections import Counter
import csv
import importlib.util
import json
import os
from pathlib import Path
import re
from execution import sha
from power import effective_activity, prerequisites

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('liberty_reader',HERE/'common/scripts/minimum_load.py')
liberty=importlib.util.module_from_spec(spec);spec.loader.exec_module(liberty)


def leaves(text,top):
    modules=dict(re.findall(r'\bmodule\s+(\w+)\b(.*?)\bendmodule',text,re.S))
    result=[]
    def walk(name,path):
        for cell,instance in re.findall(r'^\s*(\w+)\s+(\S+)\s*\(',modules[name],re.M):
            child=path+'/'+instance
            if cell in modules:walk(cell,child)
            elif cell.endswith('_T5'):result.append((cell,child))
    walk(top,'');return result


def area(run,areas):
    config=json.loads((run/'configuration.json').read_text());netlist=run/'out'/(config['top']+'_gen3_pnr.v')
    flat=leaves(netlist.read_text(),config['top'])
    active=[(cell,path) for cell,path in flat if not cell.startswith('FILL')]
    loads=[(cell,path) for cell,path in active if path.rsplit('/',1)[-1].startswith('FLX_MINLOAD_')]
    delays=[(cell,path) for cell,path in active if cell=='DLY4_X1RL_T5']
    ties=[(cell,path) for cell,path in active if cell.startswith('TIE')]
    sdc=(run/'out'/(config['top']+'_syn.sdc')).read_text()
    budgets=sorted(set(map(float,re.findall(r'set_max_delay\s+([\d.]+)',sdc))))
    native_verified=False
    native=run/'power/physical-inventory.tsv'
    if native.exists():
        with native.open() as f:physical=[r for r in csv.DictReader(f,delimiter='\t') if not r['cell'].startswith('FILL')]
        if Counter(r['cell'] for r in physical)!=Counter(c for c,p in active):raise ValueError('Physical inventory/netlist cell histogram mismatch')
        if abs(sum(float(r['area_um2']) for r in physical)-sum(areas[c] for c,p in active))>1e-6:raise ValueError('Physical/Liberty active area mismatch')
        native_verified=True
    geometry={}
    if (run/'power/geometry.tsv').exists():
        for line in (run/'power/geometry.tsv').read_text().splitlines():
            name,values=line.split('\t');x1,y1,x2,y2=map(float,values.split())
            geometry[name.replace('_box_um','_area_mm2')]=(x2-x1)*(y2-y1)/1e6
    return {**geometry,'native_inventory_crosschecked':native_verified,'active_cells':len(active),'area_mm2':sum(areas[c] for c,p in active)/1e6,
            'dedicated_load_cells':len(loads),'load_area_mm2':sum(areas[c] for c,p in loads)/1e6,
            'preserved_delay_cells':len(delays),'delay_area_mm2':sum(areas[c] for c,p in delays)/1e6,
            'tie_cells':len(ties),'tie_area_mm2':sum(areas[c] for c,p in ties)/1e6,'cell_histogram':dict(Counter(c for c,p in active)),
            'port_path_optimization_objectives_ns':budgets,'netlist_sha256':sha(netlist)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('batch',type=Path)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--design',action='append');a=p.parse_args()
    lib=Path(os.environ['FLX_PDK'])/'std_cells/G3SC_T5_v1.0.1/liberty/G3SC_T5_typ_nom_1p50v_25c_nldm.lib'
    areas={name:float(re.search(r'\barea\s*:\s*([\d.]+)',body)[1]) for name,body in liberty.groups(lib.read_text(),'cell')}
    selected_path=a.batch/'selected-runs.json'
    selected=json.loads(selected_path.read_text()).get('profiles',{}) if selected_path.exists() else {}
    rows=[]
    registry=json.loads((HERE/'designs.json').read_text())
    cohort=a.batch/'batch-designs.json'
    designs=a.design or (json.loads(cohort.read_text())['designs'] if cohort.exists() else sorted(d for d in registry if (a.batch/d).is_dir()))
    for design in designs:
        for backend in ('balsa-bundled-data','balsa-dual-rail','flaxc'):
            run=a.batch.resolve()/selected.get(design+'/'+backend,design+'/'+backend)
            row={'design':design,'backend':backend,'evidence':str(run),'status':'INCOMPLETE','area_mm2':None,'active_cells':None,
                 'dedicated_load_cells':None,'preserved_delay_cells':None,'total_power_uw':None,
                 'leakage_power_uw':None,'dynamic_power_uw':None,'modeled_energy_nj_per_operation':None}
            try:
                config=json.loads((run/'configuration.json').read_text())
                row['feedback_policy']=config.get('feedback_policy','legacy')
                row['source_variant']=Path(config['source_override']).name if config.get('source_override') else 'preset'
                row['source_sha256']=config['source_sha256']
                row['flaxc_eval_style']=config.get('flaxc_eval_style','dr') if backend=='flaxc' else None
                row['placement_policy']=config.get('placement_policy','hierarchy-guides')
                row['load_policy']=config.get('load_policy','incremental')
                if row['feedback_policy']=='explicit-cuts':
                    row['feedback_handoff_certificate_sha256']=sha(run/'out/feedback-handoff.json')
                power_file=run/'power/evidence.json'
                activity_label=json.loads(power_file.read_text()).get('activity_label','route-typical-activity') if power_file.exists() else 'route-typical-activity'
                activity,vcd=prerequisites(run,activity_label)
                row['activity_vector_sha256']=sha(run/'verification'/activity_label/'vectors.hex')
                row['full_vector_sha256']=sha(run/'verification/route-typical/vectors.hex')
                measured_area=area(run,areas);row.update(measured_area)
                row['status']='VERIFIED_AREA_POWER_PENDING'
                if (run/'power/evidence.json').exists():
                    if not measured_area['native_inventory_crosschecked']:raise ValueError('Native area crosscheck not complete')
                    power=json.loads((run/'power/evidence.json').read_text())
                    if power['physical_netlist_sha256']!=measured_area['netlist_sha256'] or power['activity_sha256']!=sha(vcd):
                        raise ValueError('Power evidence does not match routed activity/netlist')
                    if power['report_sha256']!=sha(run/'power/reports/power.rpt'):
                        raise ValueError('Power report changed')
                    detail_path=run/'power/power-detail.rpt'
                    if power.get('power_detail_sha256') and sha(detail_path)!=power['power_detail_sha256']:
                        raise ValueError('Power detail report changed')
                    row.update(effective_activity(detail_path.read_text()))
                    values=power['values'];row.update(total_power_uw=values['total_w']*1e6,
                        leakage_power_uw=values['leakage_w']*1e6,dynamic_power_uw=values['dynamic_w']*1e6,
                        modeled_energy_nj_per_operation=values['modeled_energy_j_per_operation']*1e9,
                        activity_annotation_percent=values['activity_annotation_percent'],
                        measured_operations=values['measured_operations'],status='VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION')
                recovery=run/'innovus-completion-recovery.json'
                if recovery.exists():
                    from recover_completion import validate_recovery
                    validate_recovery(run)
                    row['native_completion_recovered_without_exit_status']=True
                    row['native_recovery_sha256']=sha(recovery)
                row['initial_utilization']=config.get('initial_utilization',.70)
                row['optional_espresso_available']=config.get('optional_espresso_available') if backend!='flaxc' else None
                row['timing_model_qualified']=False
                row['full_routed_transactions_per_corner']=len(json.loads((run/'vectors.json').read_text()))
                row['evidence']=str(run)
            except (OSError,ValueError,KeyError) as exc:
                row['issue']=str(exc)
            rows.append(row)
    for design in designs:
        cohort=[r for r in rows if r['design']==design and r.get('activity_vector_sha256')]
        if len({r['activity_vector_sha256'] for r in cohort})>1 or len({r['full_vector_sha256'] for r in cohort})>1:
            raise ValueError('Cross-flow workload mismatch for '+design)
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    failed_attempts=json.loads(selected_path.read_text()).get('failed_attempts',[]) if selected_path.exists() else []
    for status_file in ('finish-batch-status.json','flow-fix-retries-status.json','resume-physical-status.json','extra-physical-status.json','extra-physical-fixed-status.json','dot-physical-status.json'):
        path=a.batch/status_file
        if path.exists():
            failed_attempts += [item['profile'] for item in json.loads(path.read_text()) if item.get('exit_code') and item.get('profile')]
    failed_attempts=list(dict.fromkeys(failed_attempts))
    result={'scope':'Selected implementations, three-corner finite functional verification; clamping assumed acceptable; estimated workload power; not analog/full timing qualification',
            'area_library_sha256':sha(lib),'selection_manifest':str(selected_path) if selected_path.exists() else None,
            'selection_manifest_sha256':sha(selected_path) if selected_path.exists() else None,
            'failed_attempts':failed_attempts,'rows':rows}
    (out/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
    fields=['design','backend','feedback_policy','placement_policy','load_policy','source_variant','source_sha256','flaxc_eval_style','status','area_mm2','active_cells','dedicated_load_cells','preserved_delay_cells',
            'total_power_uw','leakage_power_uw','dynamic_power_uw','modeled_energy_nj_per_operation','core_area_mm2','die_area_mm2','initial_utilization']
    with (out/'comparison.csv').open('w') as f:
        writer=csv.DictWriter(f,fields,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
    lines=['# Physical implementation comparison','',result['scope']+'.','',
           '| Circuit | Flow | Source | Eval style | Feedback policy | Active cells | Load cells | Area (mm²) | Total power (µW) | Leakage (µW) | Dynamic (µW) | Status |',
           '| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |']
    for row in rows:
        values=[row['design'],row['backend'],row.get('source_variant','unknown'),row.get('flaxc_eval_style') or '—',row.get('feedback_policy','unknown')]+[('—' if row[k] is None else format(row[k],'.6g')) for k in ('active_cells','dedicated_load_cells','area_mm2','total_power_uw','leakage_power_uw','dynamic_power_uw')]+[row['status']]
        lines.append('| '+' | '.join(values)+' |')
    lines+=['','Area includes actual logic/load/reset/delay/buffer/tie cells and excludes physical fillers.',
            'Power uses the same nominal 1.50 V / 25 C Liberty/RC target, serial closed-loop stimulus, 1,750 ns supplier response and 100,000 ns receiver wait.',
            'A deterministic checked subset (default 64 vectors) is used; two warm-up operations are excluded. The exact operation count is recorded per row. Activity coverage must be 100% of reported design nets.',
            'Static average power uses VCD switching/duty activity and library power tables; it is an estimate, not transistor/peak-power or IR-drop signoff.',
            'Cubic and streaming-dot multiplier architectures differ: Balsa uses explicit iterative helpers; FlaxC synthesizes native arithmetic expressions. This is not an isolated compiler-efficiency ranking.',
            'The common inherited port-path optimization objective is 75,000 ns, without a clock; it can influence sizing and is not an achieved performance guarantee.',
            'Espresso was unavailable for these Balsa compilations (passthrough fallback); this configuration is recorded rather than claimed fully optimized.','']
    if result['failed_attempts']:
        lines+=['','Preserved superseded/failed attempts (excluded from measurements): '+', '.join(result['failed_attempts'])+'.','']
    for row in rows:
        if row.get('issue'):lines += ['- '+row['design']+'/'+row['backend']+': '+row['issue']]
    (out/'COMPARISON.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(row['design']+' '+row['backend']+' '+row['status'] for row in rows))


if __name__=='__main__':main()
