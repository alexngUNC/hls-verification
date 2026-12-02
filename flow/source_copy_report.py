#!/usr/bin/env python3
"""Audit named source-copy controls without invoking synthesis, APR or simulation.

Counts are abstract FlaxC primitives, never physical standard-cell area.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

from execution import sha
from verify import fixtures

ROOT=Path(__file__).resolve().parent.parent


def audit(relative):
    run=ROOT/relative
    c=json.loads((run/'configuration.json').read_text())
    if c['backend']!='flaxc' or c['flaxc_eval_style']!='dr':raise ValueError('Expected FlaxC DR')
    for name,digest in c['hashes'].items():
        if sha(run/name)!=digest:raise ValueError('Prepared input changed: '+name)
    top=c['top'];net=run/'input'/(top+'.v');stats=run/'input'/(top+'.stats.json')
    data=json.loads(stats.read_text())
    actual=Counter(re.findall(r'^\s+(AL_\w+)\b',net.read_text(),re.M))
    # These controls each contain exactly one process instance. Reject an
    # unexpected hierarchy rather than treating definition counts as flat ones.
    if len(data['modules'])!=1 or next(iter(data['modules'].values()))['instances']!=1:
        raise ValueError('Control requires one process instance')
    declared={k:v for k,v in data['total_cells'].items() if v}
    if actual!=declared or sum(actual.values())!=data['total_cells_flat']:
        raise ValueError('Compiler statistics disagree with generated primitive inventory')
    design=json.loads((run/'design.json').read_text());rows=json.loads((run/'vectors.json').read_text())
    fixtures(design,rows)  # Validate the oracle, not circuit behavior.
    return {'source_sha256':c['source_sha256'],'register_bits':next(iter(data['modules'].values()))['register_bits'],
            'abstract_cells':data['total_cells_flat'],'primitive_histogram':dict(sorted(actual.items())),
            'aig_and_nodes':next(iter(data['modules'].values()))['aig_and_nodes'],
            'oracle_vectors':len(rows),'vectors_sha256':sha(run/'vectors.json'),
            'compiler_binary_sha256':sha(Path(c['compile_commands'][0][0])),
            'policies':{k:c[k] for k in ['feedback_policy','placement_policy','load_policy','initial_utilization']},
            'hashes':{'configuration':sha(run/'configuration.json'),'statistics':sha(stats),'structural_netlist':sha(net)}}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Preserve earlier reports')
    plan=json.loads(a.plan.read_text());result=[]
    for entry in plan['cases']:
        before,after=audit(entry['baseline_run']),audit(entry['candidate_run'])
        for key in ['compiler_binary_sha256','vectors_sha256','oracle_vectors','policies']:
            if before[key]!=after[key]:raise ValueError('Unmatched control: '+key)
        if after['source_sha256']!=sha(ROOT/entry['source']):raise ValueError('Variant changed after compilation')
        design=json.loads((ROOT/'designs'/entry['design']/'design.json').read_text())
        if before['source_sha256']!=sha(ROOT/design['flaxc_source']):raise ValueError('Baseline is not preset')
        result.append(dict(entry,status='COMPILED_ONLY_NOT_FUNCTIONALLY_OR_PHYSICALLY_VERIFIED',baseline=before,candidate=after))
    pins=json.loads((ROOT/'toolchains.lock.json').read_text())
    actual=subprocess.check_output(['git','-C',str(ROOT/'third_party/async-hls'),'rev-parse','HEAD'],text=True).strip()
    if actual!=pins['async-hls']['commit']:raise ValueError('Compiler checkout pin mismatch')
    evidence={'scope':plan['scope'],'producer_sha256':sha(Path(__file__)),'plan_sha256':sha(a.plan),'compiler_source_pin':actual,'rows':result}
    a.output.mkdir(parents=True);(a.output/'results.json').write_text(json.dumps(evidence,indent=2)+'\n')
    text=['# Source-copy controls: compiled evidence','',plan['scope'],'',
          '| Circuit / variant | Register bits: preset → variant | Abstract primitives: preset → variant | Functional / physical status |',
          '|---|---:|---:|---|']
    for r in result:
        b,c=r['baseline'],r['candidate']
        text.append(f"| {r['design']} / {r['variant']} | {b['register_bits']} → {c['register_bits']} | {b['abstract_cells']} → {c['abstract_cells']} | Not yet verified |")
    text+=['','The compiler binary, full oracle fixture and physical policy settings match within each pair. Primitive inventories independently match compiler statistics. Oracle validation does not simulate the generated circuit. Abstract counts are not mapped cell counts or area/power savings. No Balsa or FlaxC compiler was edited.']
    (a.output/'README.md').write_text('\n'.join(text)+'\n');print('Audited',len(result),'compiled controls; zero new functional or physical qualification claims')


if __name__=='__main__':main()
