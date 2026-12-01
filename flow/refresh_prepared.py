#!/usr/bin/env python3
"""Refresh a complete common snapshot only before any native synthesis/APR execution."""
import argparse
import json
from pathlib import Path
import shutil
from execution import sha

HERE=Path(__file__).resolve().parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);p.add_argument('--reason',required=True)
    a=p.parse_args();run=a.run.resolve()
    config=json.loads((run/'configuration.json').read_text())
    if (run/'innovus-console.log').exists() or ((run/'genus-console.log').exists() and not config.get('synthesis_reused_not_rerun')):
        p.error('Native tools already executed; prepare a separately named retry instead')
    history=run/'flow-revisions';history.mkdir(exist_ok=True)
    version=history/str(len(list(history.iterdir()))+1);version.mkdir()
    shutil.copy2(run/'configuration.json',version/'configuration.json')
    shutil.copytree(run/'flow',version/'flow',ignore=shutil.ignore_patterns('__pycache__'))
    mapping=(run/'flow/cells_g3sc.v').read_bytes()
    shutil.copytree(HERE/'common',run/'flow',dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
    assert mapping==(run/'flow/cells_g3sc.v').read_bytes()
    path=run/'configuration.json';d=json.loads(path.read_text())
    d.setdefault('pre_execution_revisions',[]).append({'reason':a.reason,'previous_configuration_sha256':sha(version/'configuration.json')})
    for f in (run/'flow').rglob('*'):
        if f.is_file() and '__pycache__' not in f.parts:d['hashes'][str(f.relative_to(run))]=sha(f)
    path.write_text(json.dumps(d,indent=2)+'\n');print(run)


if __name__=='__main__':main()
