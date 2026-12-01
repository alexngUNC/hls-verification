#!/usr/bin/env python3
"""General capacity retry: identical mapped logic/SDC, lower initial utilization."""
import argparse
import json
import re
from pathlib import Path
import shutil
from execution import sha, checked_tool_log
from power import validate_evidence

HERE=Path(__file__).resolve().parent


def entry_with_utilization(script, value):
    # A retry can inherit another retry's explicit setting. Remove old setters
    # rather than prepend a value that a later line would silently override.
    script=re.sub(r'^set ::env\(HLS_UTILIZATION\)[^\n]*(?:\n|$)', '', script, flags=re.M)
    return 'set ::env(HLS_UTILIZATION) '+str(value)+'\n'+script


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path)
    p.add_argument('--run',type=Path,required=True);p.add_argument('--utilization',type=float,default=.50)
    p.add_argument('--flow-fix',action='store_true',help='Refresh complete generic flow after a recorded native configuration failure')
    p.add_argument('--cleanup-only',action='store_true',help='Use updated generic final DRC cleanup at unchanged utilization')
    a=p.parse_args();source=a.source.resolve();run=a.run.resolve()
    if run.exists():p.error('Retry must have a new directory')
    if a.cleanup_only or a.flow_fix:a.utilization=json.loads((source/'configuration.json').read_text()).get('initial_utilization',.70)
    elif not .1<=a.utilization<.7:p.error('This bounded capacity retry must reduce the original 70% utilization')
    failed_exit=source/'innovus-exit-status.txt'
    recorded_failure=failed_exit.exists() and failed_exit.read_text().strip() not in ('','0')
    if not (source/'timeout.json').exists() and not recorded_failure:
        report=source/'out/electrical.json'
        if not report.exists() or json.loads(report.read_text())['accepted_for_requested_purpose']:
            p.error('Use capacity retries for a recorded timeout or failed physical check, not to select a convenient result')
    config=json.loads((source/'configuration.json').read_text());top=config['top']
    rows=json.loads((source/'vectors.json').read_text())
    validate_evidence(source/'verification/abstract/evidence.json',source,len(rows))
    checked_tool_log(source/'genus-console.log')
    run.mkdir(parents=True)
    shutil.copytree(source/'input',run/'input')
    shutil.copytree(HERE/'common',run/'flow',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy2(source/'flow/cells_g3sc.v',run/'flow/cells_g3sc.v')
    for name in ('design.json','vectors.json','compiler.log'):
        shutil.copy2(source/name,run/name)
    (run/'verification').mkdir();shutil.copytree(source/'verification/abstract',run/'verification/abstract')
    (run/'out').mkdir();reuse={}
    for suffix in ('_syn.v','_syn_apr.v','_syn.sdc'):
        path=source/'out'/(top+suffix);shutil.copy2(path,run/'out'/path.name);reuse[str(path)]=sha(path)
    shutil.copy2(source/'genus-console.log',run/'genus-console.log')
    (run/'genus-exit-status.txt').write_text('0\n')
    for tool in ('genus','innovus'):
        script=(source/(tool+'-entry.tcl')).read_text()
        (run/(tool+'-entry.tcl')).write_text(entry_with_utilization(script,a.utilization))
    if sha(source/'input'/(top+'.v'))!=sha(run/'input'/(top+'.v')):raise ValueError('Physical input changed')
    config.update(routing_retry_from=str(source),initial_utilization=a.utilization,
                  synthesis_reused_not_rerun=True,verified_source_unchanged=True,instance_specific_repairs=[],
                  retry_reason=('Generic common flow revision after configuration/geometry failure; preserve utilization' if a.flow_fix else 'Generic final DRC cleanup after late load insertion; unchanged utilization' if a.cleanup_only else 'Capacity adjustment after routing timeout/failure; no individual net/cell edits'))
    config['hashes']={str(f.relative_to(run)):sha(f) for f in sorted(run.rglob('*')) if f.is_file() and '__pycache__' not in f.parts}
    (run/'configuration.json').write_text(json.dumps(config,indent=2)+'\n')
    (run/'synthesis-reuse.json').write_text(json.dumps({'source_profile':str(source),'mapped_files':reuse,
        'source_configuration_sha256':sha(source/'configuration.json'),
        'structural_certificate_reused_from':str(source/'verification/abstract/evidence.json'),
        'structural_certificate_sha256':sha(source/'verification/abstract/evidence.json'),
        'no_new_synthesis_execution_claimed':True,'physical_parameter_change':{'initial_utilization':a.utilization}},indent=2)+'\n')
    print(run)


if __name__=='__main__':main()
