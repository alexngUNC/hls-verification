#!/usr/bin/env python3
"""Explicit synthetic activity coverage; not a claim of application realism."""
from collections import Counter
import json
import math
from pathlib import Path
import random

from verify import fixtures

ROOT=Path(__file__).resolve().parent.parent


def features(name, rows, previous=None):
    found=Counter()
    for r in rows:
        tags=[]
        if name=='count10b':
            c=r['packed_command'];tags=['load' if not c&16 else 'up' if c&32 else 'down']
            if c&16 and c&32 and previous==9:tags+=['up-wrap']
            if c&16 and not c&32 and previous==0:tags+=['down-wrap']
        elif name in ('iir8','accumulator8'):
            shift=8 if name=='iir8' else 16;c=r['command'];mode=c>>shift
            tags=[('clear','load','update' if name=='iir8' else 'add','hold')[mode]]
            if name=='accumulator8' and mode==2 and previous is not None and previous+(c&255)>255:tags+=['add-wrap']
        elif name=='alu8':
            c=r['command'];a,b,op=c&255,(c>>8)&255,c>>16
            tags=[('add','abs','xor','min')[op]]
            if op in (1,3):tags+=[('abs' if op==1 else 'min')+('-lt' if a<b else '-ge')]
        elif name=='threshold8':tags=['below' if r['x']<r['t'] else 'equal' if r['x']==r['t'] else 'above']
        elif name=='decision_tree8':tags=['leaf-'+str(r['expected'])]
        elif name=='gcd8':
            c=r['command'];a,b=c&255,(c>>8)&255
            if not a or not b:tags+=['zero-input']
            if a==b:tags+=['equal']
            if a and b and a!=b:tags+=['a-gt' if a>b else 'a-lt']
            if a and b and math.gcd(a,b)==1:tags+=['coprime']
        elif name=='pingpong':tags=['wrap' if r['command']==255 else 'ordinary']
        elif name=='quadratic':tags=['zero' if r['x']==0 else 'maximum' if r['x']==255 else 'interior']
        elif name=='cubic':
            tags=['x-zero' if r['x']==0 else 'x-nonzero']
            if not any(r[k] for k in ['a','b','c','d']):tags+=['zero-coefficients']
            if all(r[k]==255 for k in ['x','a','b','c','d']):tags+=['maximum-inputs']
        elif name=='dot4_stream':
            products=[a*b for a,b in zip(r['a'],r['b'])];n=sum(p!=0 for p in products)
            tags=['zero' if n==0 else 'single-product' if n==1 else 'multiple-products']
            if all(x==255 for x in r['a']+r['b']):tags+=['maximum-inputs']
        else:raise ValueError('No semantic activity contract for '+name)
        found.update(tags);previous=r['expected']
    return found


REQUIRED={
    'count10b':['load','up','down','up-wrap','down-wrap'],
    'iir8':['clear','load','update','hold'],
    'accumulator8':['clear','load','add','hold','add-wrap'],
    'alu8':['add','abs','xor','min','abs-lt','abs-ge','min-lt','min-ge'],
    'threshold8':['below','equal','above'],
    'decision_tree8':['leaf-'+str(i) for i in range(1,9)],
    'gcd8':['zero-input','equal','a-gt','a-lt','coprime'],
    'pingpong':['wrap','ordinary'],'quadratic':['zero','maximum','interior'],
    'cubic':['x-zero','x-nonzero','zero-coefficients','maximum-inputs'],
    'dot4_stream':['zero','single-product','multiple-products','maximum-inputs']}


def validate(name, rows, warmup):
    design=json.loads((ROOT/'designs'/name/'design.json').read_text())
    fixtures(design,rows)  # independent expected-value oracle, preserving state
    if not 0<=warmup<len(rows):raise ValueError('Empty activity measurement')
    measured=rows[warmup:]
    coverage=features(name,measured,rows[warmup-1]['expected'] if warmup else None)
    missing=set(REQUIRED[name])-set(coverage)
    if missing:raise ValueError('Missing measured activity features: '+str(sorted(missing)))
    return {'scope':'Explicit synthetic operation/branch coverage, not representative application or formal coverage',
            'warmup_transactions':warmup,'measured_transactions':len(measured),
            'required_features':REQUIRED[name],'measured_features':dict(coverage)}


def make(name):
    pool=json.loads((ROOT/'designs'/name/'vectors.json').read_text())
    if name=='count10b':return json.loads((ROOT/'designs/count10b/activity-balanced.json').read_text()),4
    if name in ('iir8','accumulator8'):
        shift=8 if name=='iir8' else 16
        commands=[0,(1<<shift)|255,(2<<shift)|1,3<<shift]
        for j in range(16):
            sample=[0,1,127,128,254,255,85,170][j%8]
            commands += [0,(1<<shift)|sample,(2<<shift)|(255 if j%2 else 1),3<<shift]
        state=0;rows=[]
        for c in commands:
            mode=c>>shift;sample=c&255
            if mode==0:state=0
            elif mode==1:state=sample
            elif mode==2:state=(state+sample)//2 if name=='iir8' else (state+sample)%256
            rows.append({'command':c,'expected':state})
        return rows,4
    # Choose deterministic warmup that reaches every declared semantic feature.
    # Then include that coverage again *inside* the measured window, followed
    # by a deterministic sample. Never sample stateful commands independently.
    missing=set(REQUIRED[name]);warm=[]
    for row in pool:
        got=set(features(name,[row]))&missing
        if got:warm.append(row);missing-=got
        if not missing:break
    if missing:raise ValueError('Fixture lacks activity coverage: '+name)
    measured=list(warm)
    rng=random.Random(573)
    for i in rng.sample(range(len(pool)),len(pool)):
        if len(measured)>=64:break
        measured.append(pool[i])
    if len(measured)!=64:raise ValueError('Expected 64 measured operations')
    return warm+measured,len(warm)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--write',action='store_true');a=p.parse_args()
    for name in REQUIRED:
        rows,warmup=make(name);coverage=validate(name,rows,warmup)
        if a.write:
            (ROOT/'designs'/name/'activity-comparison-v2.json').write_text(json.dumps(rows,indent=2)+'\n')
            (ROOT/'designs'/name/'activity-comparison-v2.contract.json').write_text(json.dumps(coverage,indent=2)+'\n')
        print(name,coverage['measured_transactions'],dict(coverage['measured_features']))
