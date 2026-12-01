#!/usr/bin/env python3
"""Activity-derived average power after exact routed functional verification."""
import argparse
import json
import math
import os
from pathlib import Path
import re
from execution import execute, sha, checked_tool_log, verified_utilization, verified_feedback_handoff, lock_directory
from verify import fixtures
from feedback_audit import check_routed_cut_arcs


def validate_evidence(path, run, expected_count=None):
    d=json.loads(path.read_text())
    if d.get('diagnostic_only'):raise ValueError('Diagnostic probes cannot qualify measurements: '+str(path))
    config=json.loads((run/'configuration.json').read_text())
    if d['status']!='PASS' or d['actual']!=d['expected'] or not d['actual']:
        raise ValueError('Verification did not pass: '+str(path))
    if expected_count is not None and d['transactions']!=expected_count:
        raise ValueError('Full fixture not replayed: '+str(path))
    if d['physical_input_sha256']!=sha(run/'input'/(config['top']+'.v')):
        raise ValueError('Physical source changed after verification')
    for name,digest in d['hashes'].items():
        if sha(name)!=digest:raise ValueError('Evidence input changed: '+name)
    return d


def effective_activity(detail):
    summary=re.search(r'Activity annotation summary:(.*?)(?:Ended Processing Signal Activity|Begin Power Computation)',detail,re.S)
    if not summary:raise ValueError('Missing power-engine activity summary')
    total=re.search(r'Total Nets\s*:\s*(\d+)/(\d+)\s*=\s*([\d.]+)%',summary[1])
    if not total or int(total[2])==0 or int(total[1])!=int(total[2]) or float(total[3])!=100:
        raise ValueError('Power computation did not use activity for all design nets')
    return {'effective_annotated_nets':int(total[1]),'effective_total_nets':int(total[2]),'effective_activity_percent':float(total[3])}


def prerequisites(run, activity_label):
    verified_feedback_handoff(run)
    verified_utilization(run)
    for tool in ('genus','innovus'):checked_tool_log(run/(tool+'-console.log'))
    design=json.loads((run/'design.json').read_text());rows=json.loads((run/'vectors.json').read_text())
    fixtures(design,rows)  # independently check the saved oracle
    electrical=json.loads((run/'out/electrical.json').read_text())
    if not electrical['accepted_for_requested_purpose']:
        raise ValueError('Electrical/geometry precheck failed')
    for name,digest in electrical['hashes'].items():
        if sha(name)!=digest:raise ValueError('Physical audit input changed: '+name)
    for corner in ('typical','slow','fast'):
        check_routed_cut_arcs(run,run/'out/corners'/(corner+'.sdf'))
        validate_evidence(run/'verification'/('route-'+corner)/'evidence.json',run,len(rows))
    a=validate_evidence(run/'verification'/activity_label/'evidence.json',run)
    vcd=run/'verification'/activity_label/'activity.vcd'
    if not vcd.is_file() or sha(vcd)!=a['activity_sha256']:
        raise ValueError('Missing or changed activity capture')
    return a,vcd


def parse_power(report, console, activity):
    text=report.read_text();log=console.read_text()
    match=re.search(r'Power Units\s*=\s*([\d.eE+-]+)\s*([munp]?W)',text)
    if not match:raise ValueError('Unknown power units')
    scale=float(match[1])*{'W':1,'mW':1e-3,'uW':1e-6,'nW':1e-9,'pW':1e-12}[match[2]]
    values={}
    for key,title in [('internal','Internal'),('switching','Switching'),('leakage','Leakage'),('total','')]:
        m=re.search(r'Total '+(title+' ' if title else '')+r'Power:\s*([-+\d.eE]+)',text)
        if not m:raise ValueError('Missing power component '+key)
        values[key+'_w']=float(m[1])*scale
    if not all(math.isfinite(v) and v>=0 for v in values.values()):
        raise ValueError('Nonfinite or negative reported power requires investigation')
    if abs(values['total_w']-sum(values[k+'_w'] for k in ('internal','switching','leakage')))>max(5e-8*scale,values['total_w']*1e-5):
        raise ValueError('Power components do not sum to reported total')
    coverage=re.search(r'Total annotation coverage for all files of type VCD:\s*(\d+)/(\d+)\s*=\s*([\d.]+)%',log)
    if not coverage or int(coverage[1])!=int(coverage[2]) or int(coverage[2])==0:
        raise ValueError('Power activity did not cover every reported design net')
    if re.search(r'\*\*ERROR:|HLS_STAGE_FAILED',log):raise ValueError('Power tool error')
    begin,end=activity['activity_window_ns'];operations=activity['activity_transactions']
    if not (end>begin and operations>0):raise ValueError('Invalid activity window')
    values.update({'dynamic_w':values['internal_w']+values['switching_w'],
                   'activity_annotation_percent':float(coverage[3]),'annotated_design_nets':int(coverage[1]),
                   'activity_start_ns':begin,'activity_end_ns':end,'measured_operations':operations,
                   'modeled_energy_j_per_operation':values['total_w']*(end-begin)*1e-9/operations})
    return values


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path)
    p.add_argument('--cpu',type=int,default=3);p.add_argument('--activity-label',default='route-typical-activity')
    p.add_argument('--output-label',default='',help='Write a separate immutable named power estimate using the same routed design')
    a=p.parse_args()
    if a.output_label and not re.fullmatch(r'[A-Za-z0-9_-]+',a.output_label):p.error('Invalid output label')
    run=a.run.resolve();config=json.loads((run/'configuration.json').read_text())
    activity,vcd=prerequisites(run,a.activity_label)
    work=run/('power-'+a.output_label if a.output_label else 'power');work.mkdir(exist_ok=False)
    begin,end=activity['activity_window_ns']
    lines=['setMultiCpuUsage -localCpu 1','source {'+str(run/'out'/(config['top']+'_gen3.enc'))+'}',
           'setMultiCpuUsage -localCpu 1',
           'set af [open physical-inventory.tsv w]',
           'puts $af "instance\\tcell\\tarea_um2"',
           'foreach inst [dbGet top.insts] {puts $af "[lindex [dbGet $inst.name] 0]\\t[lindex [dbGet $inst.cell.name] 0]\\t[lindex [dbGet $inst.area] 0]"}',
           'close $af',
           'set gf [open geometry.tsv w]',
           'puts $gf "core_box_um\\t[lindex [dbGet top.fPlan.coreBox] 0]"',
           'puts $gf "die_box_um\\t[lindex [dbGet top.fPlan.box] 0]"',
           'close $gf','set_power_analysis_mode -reset',
           'set_power_analysis_mode -method static -generate_activity_mapping_report true -annotation_detail_report true -honor_net_activity true -state_dependent_leakage true',
           'set_default_switching_activity -input_activity 0',
           f'read_activity_file -format VCD -scope tb.dut.raw -start {begin}ns -end {end}ns '+'{'+str(vcd)+'}',
           'report_power -view AV_typical -output [pwd]/reports > power-detail.rpt',
           'puts "HLS_WORKLOAD_POWER_REPORT_DONE"','exit 0']
    (work/'power.tcl').write_text('\n'.join(lines)+'\n')
    execution=execute(['innovus','-no_gui','-batch','-files','power.tcl'],work,work/'console.log',[a.cpu],600,physical_lease=lock_directory()/'native-job.json')
    if execution['exit_code'] or 'HLS_WORKLOAD_POWER_REPORT_DONE' not in (work/'console.log').read_text():
        raise ValueError('Power tool did not complete; see '+str(work/'console.log'))
    values=parse_power(work/'reports/power.rpt',work/'console.log',activity)
    detail=(work/'power-detail.rpt').read_text()
    effective=effective_activity(detail)
    missing_both=re.search(r'missing both power/leakage table:\s*(\d+)',detail)
    missing_leakage=re.search(r'missing leakage table:\s*(\d+)',detail)
    if not missing_both or not missing_leakage or int(missing_both[1]) or int(missing_leakage[1]):
        raise ValueError('Missing power/leakage characterization requires investigation')
    section=detail.split('Missing Table(s)',1)[1].split('Starting Calculating power',1)[0] if 'Missing Table(s)' in detail else ''
    missing_cells=re.findall(r'^([A-Za-z0-9_]+_T5)\s+internal power',section,re.M)
    if set(missing_cells)-{'TIEHI_T5','TIELO_T5'}:
        raise ValueError('Nonconstant cell lacks internal-power characterization')
    evidence={'status':'WORKLOAD_POWER_ESTIMATE','method':'Liberty+extracted RC, static average using VCD switching/duty activity; not analog or peak-power signoff',
              'effective_activity':effective,'power_detail_sha256':sha(work/'power-detail.rpt'),
              'power_output_label':a.output_label,'activity_label':a.activity_label,'corner':'typical 1.50 V 25 C','clamped_sdf_activity_assumed_acceptable':True,
              'full_timing_model_qualified':False,'values':values,
              'known_missing_internal_power_tables':missing_cells,
              'activity_evidence_sha256':sha(run/'verification'/a.activity_label/'evidence.json'),
              'activity_sha256':sha(vcd),'physical_netlist_sha256':sha(run/'out'/(config['top']+'_gen3_pnr.v')),
              'report_sha256':sha(work/'reports/power.rpt'),'power_script_sha256':sha(work/'power.tcl')}
    (work/'evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    print(config['circuit'],config['backend'],'estimated total power uW',values['total_w']*1e6)


if __name__=='__main__':main()
