#!/usr/bin/env python3
"""Read-only dummy-load leakage attribution from Liberty states and verified VCD.

This is a reconstruction of the nominal library model, not new analog simulation
or a power qualification. Native checked total power remains authoritative.
"""
import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
import re

from common.scripts.minimum_load import groups
from execution import sha
from power import prerequisites


def input_duties(path, instances, window):
    start, end = window
    if not 0 <= start < end:raise ValueError('Invalid activity interval')
    scopes=[];codes={};current=0.;scale=None
    state={};last={};durations=defaultdict(lambda:defaultdict(float))
    def accumulate(code, finish):
        duration=max(0.,min(finish,end)-max(last.get(code,0.),start))
        if duration:durations[code][state.get(code,'x')]+=duration
        last[code]=finish
    with path.open() as stream:
        header=True;timescale=False
        for raw in stream:
            line=raw.strip()
            if header:
                if line.startswith('$timescale'):timescale=True
                if timescale:
                    match=re.search(r'\b(\d+)\s*(fs|ps|ns)\b',line)
                    if match:scale=int(match[1])*{'fs':1e-6,'ps':1e-3,'ns':1}[match[2]]
                    if '$end' in line and not line.startswith('$timescale'):timescale=False
                if line.startswith('$scope'):scopes.append(line.split()[2].lstrip('\\'))
                elif line.startswith('$upscope'):scopes.pop()
                elif line.startswith('$var'):
                    fields=line.split()
                    if scopes and scopes[-1] in instances and fields[4]=='A':
                        if fields[2]!='1' or scopes[-1] in codes:raise ValueError('Ambiguous load input VCD')
                        codes[scopes[-1]]=fields[3]
                elif line.startswith('$enddefinitions'):
                    if set(codes)!=set(instances) or scale is None:raise ValueError('Missing load input/timescale in VCD')
                    wanted=set(codes.values());header=False
                continue
            if line.startswith('#'):
                current=int(line[1:])*scale
                if current>end:break
            elif line and line[0].lower() in '01xz' and line[1:] in wanted:
                code=line[1:];accumulate(code,current);state[code]=line[0].lower()
    if header:raise ValueError('Incomplete VCD header')
    for code in wanted:accumulate(code,end)
    result={}
    for name,code in codes.items():
        d=durations[code]
        if d.get('x',0)+d.get('z',0)>1e-6:raise ValueError('Unknown dummy-load input in activity window: '+name)
        if abs(sum(d.values())-(end-start))>1e-5:raise ValueError('Incomplete load duty interval')
        result[name]=d.get('1',0)/(end-start)
    return result


def leakage_states(path, cells):
    text=path.read_text()
    if not re.search(r'leakage_power_unit\s*:\s*"1nW"',text):raise ValueError('Expected nW leakage library')
    result={}
    for cell,body in groups(text,'cell'):
        if cell not in cells:continue
        states={}
        for _,block in groups(body,'leakage_power'):
            when=re.search(r'\bwhen\s*:\s*"([^"]+)"',block)
            if not when:continue
            condition=re.sub(r'[\s()]','',when[1])
            if condition not in ('A','!A'):raise ValueError('Unsupported inverter leakage state')
            value=float(re.search(r'\bvalue\s*:\s*([\d.eE+-]+)',block)[1])
            if condition in states:raise ValueError('Ambiguous leakage rail/state')
            states[condition]=value/1000. # nW -> µW
        if set(states)!= {'A','!A'}:raise ValueError('Incomplete inverter state leakage')
        result[cell]=states
    if set(result)!=set(cells):raise ValueError('Uncharacterized load cell')
    return result


def audit(run, library, power_directory="power"):
    work=run/power_directory
    power=json.loads((work/'evidence.json').read_text())
    # Attribution must use the same nominal characterization as the native job,
    # not an arbitrary corner or similarly named library supplied at collection.
    recorded=json.loads((run/'out/load-policy/import/load-plan.json').read_text())['hashes']
    nominal=[digest for name,digest in recorded.items()
             if Path(name).name=='G3SC_T5_typ_nom_1p50v_25c_nldm.lib']
    if len(nominal)!=1 or sha(library)!=nominal[0]:
        raise ValueError('Attribution library differs from native nominal characterization')
    activity,vcd=prerequisites(run,power.get('activity_label','route-typical-activity'))
    with (work/'physical-inventory.tsv').open() as stream:
        loads={r['instance']:r['cell'] for r in csv.DictReader(stream,delimiter='\t')
               if r['instance'].startswith('FLX_MINLOAD_')}
    duties=input_duties(vcd,loads,activity['activity_window_ns'])
    models=leakage_states(library,set(loads.values()));categories={}
    for name,cell in loads.items():
        fraction=duties[name];model=models[cell]
        p=fraction*model['A']+(1-fraction)*model['!A']
        item=categories.setdefault(cell,{'count':0,'sum_high_fraction':0.,'modeled_leakage_uw':0.,
                                        'input_low_leakage_uw':model['!A'],'input_high_leakage_uw':model['A']})
        item['count']+=1;item['sum_high_fraction']+=fraction;item['modeled_leakage_uw']+=p
    total=sum(v['modeled_leakage_uw'] for v in categories.values())
    native=power['values']['leakage_w']*1e6
    if total>native+1e-3:raise ValueError('Reconstructed load leakage exceeds native whole-design leakage')
    return {'scope':'Nominal Liberty/VCD leakage reconstruction; checked native total remains authoritative',
            'load_cells':len(loads),'load_leakage_uw':total,'native_total_leakage_uw':native,
            'remaining_leakage_uw':native-total,'cells':categories,
            'hashes':{'library':sha(library),'activity':sha(vcd),'power_evidence':sha(work/'evidence.json'),
                      'inventory':sha(work/'physical-inventory.tsv'),'producer':sha(Path(__file__))}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('run',type=Path);p.add_argument('--library',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--power-label',default='')
    a=p.parse_args()
    if a.power_label and not re.fullmatch(r'[A-Za-z0-9_-]+',a.power_label):p.error('Invalid power label')
    if a.output.exists():p.error('Preserve existing attribution evidence')
    result=audit(a.run.resolve(),a.library,'power-'+a.power_label if a.power_label else 'power')
    a.output.write_text(json.dumps(result,indent=2)+'\n')
    print('Reconstructed dummy-load leakage, µW:',result['load_leakage_uw'])
