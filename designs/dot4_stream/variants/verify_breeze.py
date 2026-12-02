#!/usr/bin/env python3
"""Exhaustive byte multiplier and full-frame Breeze checks, one bounded CPU.

Uses the actual expression function from the named variant. The exhaustive
oracle uses repeated addition, not the partial-product expression under test.
Artifacts are written only to a fresh caller-selected directory.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time


HERE = Path(__file__).resolve().parent


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bounded():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    os.nice(15)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--timeout', type=int, default=60)
    a = p.parse_args()
    if not 1 <= a.timeout <= 180:
        p.error('Timeout must be between 1 and 180 seconds')
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = HERE / 'unrolled-multiply.balsa'
    vectors = HERE.parent / 'vectors.json'
    shutil.copy2(source, out / 'dot_stream.balsa')
    (out / 'multiplier_test.balsa').write_text('''import [dot_stream]
import [balsa.sim.sim]
type Operands is record a : Byte; b : Byte end
procedure multiplier_unit (input C : Operands; output Y : Product) is
  variable request : Operands
begin
  loop C -> request; Y <- Multiply(request.a,request.b) end
end
procedure balsa_top is
  channel C : Operands
  channel Y : Product
  variable x, y : 9 bits
  variable actual, expected : Product
  variable failed, stopped : bit
begin
  multiplier_unit(C,Y) ||
  begin
    failed := 0; x := 0;
    loop while x < 256 then
      y := 0; expected := 0;
      loop while y < 256 then
        C <- Operands {(x as Byte),(y as Byte)};
        Y -> actual;
        if actual /= expected then failed := 1 end;
        expected := (expected + (x as Product) as Product);
        y := (y + 1 as 9 bits)
      end;
      x := (x + 1 as 9 bits)
    end;
    if failed = 0 then stopped := BalsaSimulationStop () else halt end
  end
end
''')
    rows = json.loads(vectors.read_text())
    lines = ['import [dot_stream]', 'import [balsa.sim.sim]',
             'procedure balsa_top is', ' channel A,B : Byte',
             ' channel D : Sum', ' variable actual : Sum',
             ' variable failed, stopped : bit', 'begin',
             ' dot_stream(A,B,D) ||', ' begin', ' failed := 0;']
    for row in rows:
        assert len(row['a']) == len(row['b']) == 4
        expected = sum(x*y for x,y in zip(row['a'], row['b']))
        assert expected == row['expected']
        for x,y in zip(row['a'], row['b']):
            lines.append(f' begin A <- {x} || B <- {y} end;')
        lines.extend([' D -> actual;',
                      f' if actual /= {expected} then failed := 1 end;'])
    lines.extend([' if failed = 0 then stopped := BalsaSimulationStop () else halt end',
                  ' end', 'end'])
    (out / 'frame_test.balsa').write_text('\n'.join(lines)+'\n')
    evidence = {'source_sha256': sha(source), 'vectors_sha256': sha(vectors),
                'scope': 'Breeze functional only; no physical/timing qualification',
                'cases': [], 'status': 'INCOMPLETE'}
    def save():
        (out / 'evidence.json').write_text(json.dumps(evidence, indent=2)+'\n')
    def run(command, log):
        start = time.monotonic()
        with (out / log).open('w') as stream:
            result = subprocess.run(['timeout', '--signal=TERM', '--kill-after=5s',
                                     str(a.timeout)+'s', *command], cwd=out,
                                    stdout=stream, stderr=subprocess.STDOUT,
                                    preexec_fn=bounded, timeout=a.timeout+10)
        if result.returncode:
            raise RuntimeError(f'{command[0]} exited {result.returncode}; see {out / log}')
        return time.monotonic()-start
    save()
    for name in ['dot_stream', 'multiplier_test', 'frame_test']:
        run(['balsa-c', '-b', name+'.balsa'], name+'-compile.log')
    for name, count in [('multiplier_test', 65536), ('frame_test', len(rows))]:
        seconds = run(['breeze-sim', '--stop-at-time=1000000000000', name], name+'.log')
        if 'BalsaSimulationStop called' not in (out / (name+'.log')).read_text():
            raise RuntimeError('Missing successful self-check stop marker: '+name)
        evidence['cases'].append({'name': name, 'transactions': count,
                                  'status': 'PASS', 'elapsed_wall_seconds': seconds})
        save()
        print(f'PASS {name}: {count} transactions ({seconds:.2f}s)', flush=True)
    evidence['status'] = 'PASS'
    save()


if __name__ == '__main__':
    main()
