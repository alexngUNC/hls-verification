#!/usr/bin/env python3
"""Build pinned compilers locally, one job/core at low priority; never sudo."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'flow'))
from execution import sha


def run(command,cwd,log,env=None):
    print('+ '+' '.join(map(str,command)),flush=True)
    with log.open('a') as f:
        subprocess.run(list(map(str,command)),cwd=cwd,env=env,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=1200)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--compiler',choices=['balsa','flaxc','all'],default='all')
    a=p.parse_args()
    os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});os.nice(15)
    pins=json.loads((ROOT/'toolchains.lock.json').read_text())
    build=ROOT/'build';build.mkdir(exist_ok=True)
    chosen=['balsa','flaxc'] if a.compiler=='all' else [a.compiler]
    for compiler in chosen:
        name='async-hls' if compiler=='flaxc' else 'balsa';source=ROOT/'third_party'/name
        actual=subprocess.check_output(['git','-C',str(source),'rev-parse','HEAD'],text=True).strip()
        if actual!=pins[name]['commit']:raise ValueError('Source pin mismatch: '+name)
        if subprocess.check_output(['git','-C',str(source),'status','--porcelain','--untracked-files=no'],text=True).strip():
            raise ValueError('Compiler source has tracked modifications: '+name)
        log=build/(compiler+'-build.log')
        if compiler=='flaxc':
            run(['cmake','-S',source/'flaxc','-B',build/'flaxc','-DCMAKE_BUILD_TYPE=Release'],ROOT,log)
            run(['cmake','--build',build/'flaxc','--target','flaxc','--parallel','1'],ROOT,log)
            executable=build/'flaxc/flaxc'
        else:
            subprocess.run(['pkg-config','--exists','gtk+-2.0'],check=True)
            # Balsa's configure writes generated source files. Build an archive
            # copy, keeping the compiler submodule clean and relocatable.
            work=build/'balsa-source'
            if not work.exists():
                work.mkdir()
                archive=build/'balsa-source.tar'
                run(['git','archive','--format=tar','--output',archive,'HEAD'],source,log)
                run(['tar','-xf',archive,'-C',work],ROOT,log)
                (work/'.source-commit').write_text(actual+'\n')
            if not (work/'.source-commit').exists() or (work/'.source-commit').read_text().strip()!=actual:
                raise ValueError('Generated Balsa source does not match the pin; remove build/balsa-source before rebuilding')
            patches=pins[name].get('patches',[])
            marker=work/'.verification-patches.json'
            if marker.exists() and json.loads(marker.read_text())!=patches:
                raise ValueError('Balsa patch set changed; remove build/balsa-source before rebuilding')
            if not marker.exists():
                for item in patches:
                    patch=ROOT/item['path']
                    if sha(patch)!=item['sha256']:raise ValueError('Patch hash mismatch: '+item['path'])
                    run(['patch','--batch','--forward','-p1','-i',patch],work,log)
                marker.write_text(json.dumps(patches,indent=2)+'\n')
            env=dict(os.environ,CFLAGS=os.environ.get('CFLAGS','-O2 -g -std=gnu17'))
            run([work/'configure','--prefix='+str(build/'balsa')],work,log,env)
            run(['make','-j1'],work,log,env)
            run(['make','install'],work,log,env)
            executable=build/'balsa/bin/balsa-c'
        receipt={'compiler':compiler,'source_commit':actual,'executable_sha256':sha(executable),'jobs':1,
                 'patches':pins[name].get('patches',[]),
                 'note':'Machine-local build receipt; generated paths/binaries are ignored.'}
        (build/(compiler+'-receipt.json')).write_text(json.dumps(receipt,indent=2)+'\n')
        print('Built '+compiler+'; log: '+str(log),flush=True)


if __name__=='__main__':
    try:main()
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        print('Setup failed: '+str(exc)+'. Check build/*-build.log and docs/SETUP.md.',file=sys.stderr);raise SystemExit(1)
