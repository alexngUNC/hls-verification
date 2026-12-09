#!/usr/bin/env python3
"""Publish a completed immutable prompt-receiver power study; no EDA tools."""
import argparse
import csv
import json
from pathlib import Path

from execution import sha
from power import validate_evidence,parse_power,effective_activity
from response_times import events
from power_receiver_study import check_rate

BACKENDS=['balsa-bundled-data','balsa-dual-rail','flaxc']
NAMES=['Balsa bundled','Balsa DR','FlaxC DR']


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('study',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=json.loads((a.study/'results.json').read_text());manifest=json.loads((a.study/'manifest.json').read_text())
    periods=json.loads((a.study/'periods.json').read_text());rows=source['rows']
    if len(rows)!=54 or len({(r['design'],r['backend'],r['workload']) for r in rows})!=54:
        raise ValueError('Expected 27 complete pairs of power controls')
    for c in manifest['cases']:
        run=Path(c['run']);suffix=manifest['label']
        calibration=manifest.get('calibration_label',suffix)
        full=run/'verification'/('route-typical-'+calibration+'-prompt-full/evidence.json')
        e=validate_evidence(full,run)
        events(full.parent/'console.log',e['expected'])
        if e['status']!='PASS' or e['actual']!=e['expected']:raise ValueError('Full prompt fixture did not pass')
        for kind in ('prompt','fixed'):
            row=next(r for r in rows if (r['design'],r['backend'],r['workload'])==(c['design'],c['backend'],kind))
            power=run/('power-'+suffix+'-'+kind)
            activity=run/'verification'/('route-typical-activity-'+(calibration if kind=='prompt' else suffix)+'-'+kind)
            for key,path in [('power',power/'evidence.json'),('activity',activity/'evidence.json'),('load_attribution',power/'load-leakage.json')]:
                if sha(path)!=row['hashes'][key]:raise ValueError('Study evidence changed: '+str(path))
            pe=json.loads((power/'evidence.json').read_text());ae=validate_evidence(activity/'evidence.json',run)
            check_rate(ae,events(activity/'console.log',ae['expected']),row['period_ns'])
            if sha(activity/'activity.vcd')!=pe['activity_sha256'] or pe['activity_evidence_sha256']!=sha(activity/'evidence.json'):
                raise ValueError('Power input activity changed')
            for key,path in [('report_sha256',power/'reports/power.rpt'),('power_detail_sha256',power/'power-detail.rpt'),('power_script_sha256',power/'power.tcl')]:
                if sha(path)!=pe[key]:raise ValueError('Power report or script changed')
            if parse_power(power/'reports/power.rpt',power/'console.log',ae)!=pe['values']:
                raise ValueError('Power values changed')
            effective_activity((power/'power-detail.rpt').read_text())
            attribution=json.loads((power/'load-leakage.json').read_text())
            row['dedicated_load_static_uw']=attribution['load_leakage_uw']
            row['remaining_static_uw']=attribution['remaining_leakage_uw']
            if ae['status']!='PASS' or ae['actual']!=ae['expected']:raise ValueError('Workload did not pass')
            if row['measured_transactions']!=64 or pe['effective_activity']['effective_activity_percent']!=100:
                raise ValueError('Incomplete measured workload or effective activity')
            if kind=='fixed' and abs(row['window_ns']-64*periods[c['design']])>.002:raise ValueError('Unequal period window')
    if a.output.exists():raise ValueError('Preserve earlier publication')
    a.output.mkdir(parents=True);fig=a.output/'figures';fig.mkdir()
    (a.output/'results.json').write_text(json.dumps(source,indent=2)+'\n')
    fields=[k for k in rows[0] if k!='hashes']
    with (a.output/'results.csv').open('w') as f:
        w=csv.DictWriter(f,fields,extrasaction='ignore');w.writeheader();w.writerows(rows)
    (a.output/'periods.json').write_text(json.dumps(periods,indent=2)+'\n')
    timing=[]
    for c in manifest['cases']:
        run=Path(c['run']);calibration=manifest.get('calibration_label',manifest['label'])
        labels={'full_prompt_verification':'verification/route-typical-'+calibration+'-prompt-full',
            'prompt_activity':'verification/route-typical-activity-'+calibration+'-prompt',
            'fixed_activity':'verification/route-typical-activity-'+manifest['label']+'-fixed',
            'prompt_power':'power-'+manifest['label']+'-prompt',
            'fixed_power':'power-'+manifest['label']+'-fixed'}
        item={'design':c['design'],'backend':c['backend']}
        for key,label in labels.items():
            item[key+'_seconds']=json.loads((run/label/'console.log.execution.json').read_text())['elapsed_wall_seconds']
        item['native_seconds_total']=sum(v for k,v in item.items() if k.endswith('_seconds'))
        timing.append(item)
    with (a.output/'runtimes.csv').open('w') as f:
        w=csv.DictWriter(f,list(timing[0]));w.writeheader();w.writerows(timing)
    provenance={k:v for k,v in manifest.items() if k not in ('qualified_runner_root','producer_hashes','cases')}
    provenance['producer_hashes']={Path(k).name:v for k,v in manifest['producer_hashes'].items()}
    provenance['cases']=[{k:v for k,v in c.items() if k!='run'} for c in manifest['cases']]
    provenance['raw_manifest_sha256']=sha(a.study/'manifest.json')
    provenance['raw_results_sha256']=sha(a.study/'results.json')
    provenance['publisher_sha256']=sha(Path(__file__))
    (a.output/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    designs=list(periods)
    for key,oldkey,title,units,filename in [
        ('power_uw','old_power_uw','Total modeled power','µW','01_total_power'),
        ('dynamic_power_uw','old_dynamic_power_uw','Dynamic modeled power','µW','02_dynamic_power'),
        ('energy_nj_per_operation','old_energy_nj_per_operation','Modeled energy per operation','nJ/operation','03_energy')]:
        f,axes=plt.subplots(3,1,figsize=(13,10),sharex=True)
        for ax,backend,name in zip(axes,BACKENDS,NAMES):
            selected={(r['design'],r['workload']):r for r in rows if r['backend']==backend}
            x=np.arange(len(designs));width=.25
            for offset,kind,label,color in [(-1,'old','Original: 100 µs hold','#a0a7b4'),
                    (0,'prompt','Prompt: unpaced','#df9b37'),(1,'fixed','Prompt: common rate','#267d91')]:
                values=[selected[(d,'fixed')][oldkey] if kind=='old' else selected[(d,kind)][key] for d in designs]
                ax.bar(x+offset*width,values,width,label=label,color=color)
            ax.set_title(name,loc='left');ax.set_ylabel(units);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)
        axes[0].legend(frameon=False,ncol=3,fontsize=9)
        axes[-1].set_xticks(np.arange(len(designs)),[d.replace('decision_tree8','decision tree').replace('dot4_stream','dot product') for d in designs],rotation=25,ha='right')
        f.suptitle(title+' — unchanged layouts, nominal clamped-SDF workloads',fontsize=13)
        f.tight_layout(rect=(0,0,1,.97))
        for ext in ('png','svg','pdf'):f.savefig(fig/(filename+'.'+ext),dpi=180)
        plt.close(f)
    fixed=[r for r in rows if r['workload']=='fixed'];prompt={(r['design'],r['backend']):r for r in rows if r['workload']=='prompt'}
    changes=[r['power_change_percent'] for r in fixed]
    static_fixed=[100*r['static_power_uw']/r['power_uw'] for r in fixed]
    static_prompt=[100*r['static_power_uw']/r['power_uw'] for r in prompt.values()]
    def wins(field,kind):
        selected={}
        for d in designs:
            selected[d]={b:(prompt[(d,b)] if kind=='prompt' else next(r for r in fixed if (r['design'],r['backend'])==(d,b))) for b in BACKENDS}
        return sum(selected[d]['flaxc'][field]<selected[d]['balsa-dual-rail'][field] for d in designs)
    lines=['# Prompt receiver and common-rate power comparison','',
        '**All 27 implementations passed the full nominal routed fixture with a prompt receiver.** '
        'Both 64-operation power workloads also passed for all 27; every native power report used 100% effective net-activity coverage. '
        'Existing layouts and the original results were preserved.','',
        'These are nominal Liberty/extracted-RC modeled averages, using accepted negative-delay clamping. '
        'They are not silicon measurements or timing-model qualification.','',
        '## Main observations','',
        f'- At the common rate, total power changes by **{min(changes):+.2f}% to {max(changes):+.2f}%** relative to the original workload.',
        f'- Static power accounts for **{min(static_fixed):.2f}%–{max(static_fixed):.2f}%** at the common rate, '
        f'and **{min(static_prompt):.2f}%–{max(static_prompt):.2f}%** with the unpaced prompt receiver.',
        f'- FlaxC has lower total modeled power than Balsa DR in **{wins("power_uw","fixed")}/9** circuits at the common rate, '
        f'compared with **{wins("old_power_uw","fixed")}/9** in the original workload and **{wins("power_uw","prompt")}/9** with unpaced prompt acknowledgement.',
        '- Read the per-circuit changes below: altered static state occupancy and switching rate need not affect all implementations equally.','',
        '## What changed','',
        '- Original: 100 µs receiver hold; no common pacing.',
        '- Prompt/unpaced: independent receiver acknowledges 20 ns after output-valid.',
        '- Prompt/common rate: the same receiver, with a shared period within each circuit triplet. '
        'The period is 1.25× the slowest ready-to-repeat interval in the full prompt fixtures, rounded up to 1 µs.',
        '- Same supplier delay (1,750 ns), data setup (2 ns), saved netlists, original ordered vectors, warmup and 64 measured operations. '
        'The common-rate activity window includes exactly 64 complete periods, including final idle time.','',
        '## Total modeled power','',
        '| Circuit | Flow | Original µW | Prompt/unpaced µW | Prompt/common-rate µW | Change vs original |',
        '|---|---|---:|---:|---:|---:|']
    for r in fixed:
        q=prompt[(r['design'],r['backend'])]
        lines.append(f"| {r['design']} | {NAMES[BACKENDS.index(r['backend'])]} | {r['old_power_uw']:.3f} | {q['power_uw']:.3f} | {r['power_uw']:.3f} | {r['power_change_percent']:+.2f}% |")
    lines+=['','![Total power](figures/01_total_power.png)','','## Common transaction rates','',
        '| Circuit | Period (µs) | Offered operations/s |','|---|---:|---:|']
    for design,period in periods.items():lines.append(f'| {design} | {period/1000:,.1f} | {1e9/period:,.1f} |')
    lines+=['','These conservative periods cover the tested fixture. They are not a proof of an all-input maximum rate. '
        'Faster implementations spend more time idle at the common rate, as intended for an equal-throughput workload.','',
        '## Static versus dynamic','',
        '| Circuit | Flow | Original dynamic µW | Common-rate dynamic µW | Original static % | Common-rate static % |',
        '|---|---|---:|---:|---:|---:|']
    for r in fixed:
        lines.append(f"| {r['design']} | {NAMES[BACKENDS.index(r['backend'])]} | {r['old_dynamic_power_uw']:.4f} | {r['dynamic_power_uw']:.4f} | {100*r['old_static_power_uw']/r['old_power_uw']:.2f}% | {100*r['static_power_uw']/r['power_uw']:.2f}% |")
    lines+=['','![Dynamic power](figures/02_dynamic_power.png)','','![Energy](figures/03_energy.png)','',
        '## How to interpret this control','',
        '- The old and new totals include state-dependent static power, not just switching. '
        'Removing a long valid-data hold changes state dwell times as well as the number of transitions per second.',
        '- Prompt/unpaced versus original measures the changed receiver environment; it includes concurrent receiver servicing. '
        'Prompt/common-rate versus prompt/unpaced adds equal-rate pacing.',
        '- Compare energy per operation at the common rate using the complete measured window. '
        'Do not multiply average power by a median response time; that is a different interval.',
        '- At the common rate, energy per operation is average power × the shared period. '
        'It is not an independent measurement of latency or maximum throughput.',
        '- This experiment changes the environment, not either compiler or physical layout. '
        'It cannot by itself attribute every remaining difference to a particular synthesis method.','',
        '## Evidence and reproduction','',
        '- [CSV: all components, energy and before/after values](results.csv).',
        '- [Runtime breakdown](runtimes.csv): full prompt verification, both activity captures and both native power queries; excludes wrapper/hash/collection overhead.',
        '- [Hash-bound results](results.json), [provenance](provenance.json), [periods](periods.json).',
        '- [Study procedure and resume command](../../docs/PROMPT-RECEIVER-POWER-STUDY.md).',
        '- [Preserved original comparison](../current-comparison-2026-12-02/README.md).',
        '- Raw simulator, VCD, native power and load-state evidence stays in the ignored per-layout run directories.','']
    (a.output/'README.md').write_text('\n'.join(lines))
    print('Published',len(fixed),'complete saved-layout comparisons to',a.output)


if __name__=='__main__':main()
