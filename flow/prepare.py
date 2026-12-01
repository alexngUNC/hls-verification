#!/usr/bin/env python3
"""Fresh shared FlexIC runs with backend mappings, never saved instance ECOs."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

HERE = Path(__file__).resolve().parent
VERIFY = Path(os.environ.get('HLS_VERIFY_ROOT', HERE.parent)).resolve()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bound():
    os.sched_setaffinity(0, {min(os.sched_getaffinity(0))})
    os.nice(15)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    registry = json.loads((HERE / 'designs.json').read_text())
    p.add_argument('circuit', choices=sorted(registry))
    p.add_argument('backend', choices=['flaxc', 'balsa-bundled-data', 'balsa-dual-rail'])
    p.add_argument('--run', type=Path, required=True)
    p.add_argument('--balsa-repo', type=Path)
    p.add_argument('--flaxc', type=Path)
    p.add_argument('--utilization',type=float,default=.70,help='Recorded initial core utilization, 0.10 through 0.85')
    p.add_argument('--purpose', choices=['strict', 'metrics'], default='strict')
    p.add_argument('--feedback-policy', choices=['legacy', 'explicit-cuts'], default='legacy')
    p.add_argument('--flaxc-source', type=Path, help='Named source experiment with the same top/contract/oracle')
    p.add_argument('--balsa-source', type=Path, help='Named Balsa source experiment with the same top/contract/oracle')
    p.add_argument('--flaxc-eval-style', choices=['dr','dims'], default='dr')
    p.add_argument('--placement-policy', choices=['hierarchy-guides','ungrouped'], default='hierarchy-guides')
    p.add_argument('--load-policy', choices=['incremental','rebuild-final','reconcile-final'], default='incremental')
    a = p.parse_args()
    if not .10 <= a.utilization <= .85:p.error('Utilization must be 0.10 through 0.85')
    if a.backend!='flaxc' and not a.balsa_repo:p.error('--balsa-repo is required for Balsa')
    if a.flaxc_source and a.backend!='flaxc':p.error('--flaxc-source requires the flaxc backend')
    if a.balsa_source and a.backend=='flaxc':p.error('--balsa-source requires a Balsa backend')
    design = registry[a.circuit]
    run = a.run.resolve()
    if run.exists():
        p.error('Choose a new run directory; existing evidence is immutable')
    run.mkdir(parents=True)
    inputs = run / 'input'
    inputs.mkdir()
    shutil.copytree(HERE / 'common', run / 'flow', ignore=shutil.ignore_patterns('__pycache__'))
    changes, unused, commands = {}, [], []
    if a.backend == 'flaxc':
        if not a.flaxc:
            p.error('--flaxc must name the built compiler')
        source = a.flaxc_source.resolve() if a.flaxc_source else VERIFY / design['flaxc_source']
        top = design['flaxc_top']
        commands = [[str(a.flaxc.resolve()), str(inputs / source.name), '--eval-style', a.flaxc_eval_style, '-o', str(inputs)]]
        mapping = HERE / 'backends/flaxc/cells_g3sc.v'
        feedback = 'c_fb/A2 l_fb/A2'
    else:
        repo = a.balsa_repo.resolve()
        source = a.balsa_source.resolve() if a.balsa_source else (repo if design['balsa_source_root'] == 'balsa' else VERIFY) / design['balsa_source']
        name = source.stem
        tech = 'example/dual_b' if a.backend == 'balsa-dual-rail' else 'example/four_b_rb/mux=gates'
        for tool in ('balsa-c', 'balsa-netlist'):
            if not shutil.which(tool):
                p.error('Missing ' + tool + '; source the private toolchain environment')
        commands = [['balsa-c', '-b', source.name], ['balsa-netlist', '--simulation-initialise', '-X', tech, '-n', 'verilog', name + '.breeze']]
        top = design['balsa_top']
        mapping = HERE / 'backends/balsa/cells_g3sc.v'
        feedback = 'c_fb/A2 n_fb/A2 storage_gate/A2'
    shutil.copy2(source, inputs / source.name)
    with (run / 'compiler.log').open('w') as f:
        for command in commands:
            subprocess.run(command, cwd=inputs, stdout=f, stderr=subprocess.STDOUT,
                           check=True, timeout=120, preexec_fn=bound)
    if a.backend != 'flaxc':
        raw_top = design['balsa_raw_top']
        original = (inputs / (source.stem + '.v')).read_text()
        spec = importlib.util.spec_from_file_location('balsa_target', HERE / 'backends/balsa/target.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        raw, changes = mod.adapt(original, reset_storage=True,
                                acknowledgement_delays=16 if a.backend == 'balsa-bundled-data' else 0)
        body = raw.split('module ' + raw_top + ' (')[1].split('endmodule')[0]
        ports = re.findall(r'\b\w+\b', body.split(');', 1)[0])
        reset_ports = {'initialise', 'target_reset'}
        if not reset_ports.intersection(ports):
            unused.append('rst')  # wrapper adds an explicitly unused compatibility port
        declarations = re.findall(r'^  (?:input|output) .*?;', body, re.M)
        wrapper = '\nmodule ' + top + ' (' + ','.join(['rst'] + [v for v in ports if v not in reset_ports]) + ');\n  input rst;\n'
        wrapper += '\n'.join(line for line in declarations if not any(' ' + pin + ';' in line for pin in reset_ports)) + '\n'
        wrapper += raw_top + ' raw(' + ','.join('.' + v + '(' + ('rst' if v in reset_ports else v) + ')' for v in ports) + ');\nendmodule\n'
        (inputs / (top + '.v')).write_text(raw + wrapper)
        abstract_wrapper = wrapper
        if 'target_reset' in ports:
            abstract_wrapper = abstract_wrapper.replace(', .target_reset(rst)', '')
            abstract_wrapper = abstract_wrapper.replace(',.target_reset(rst)', '')
        (inputs / 'abstract.v').write_text(original + abstract_wrapper)
        model_root = Path(subprocess.check_output(['balsa-config', '-d'], text=True).strip())
        shutil.copy2(model_root / 'share/tech/example/example-cells.v', inputs / 'abstract-cells.v')
        internal = set(re.findall(r'^module (\w+)', raw, re.M))
        provided = set(re.findall(r'^module (\w+)', mapping.read_text(), re.M))
        used = set(re.findall(r'^\s+(\w+)\s+\w+\s*\(', raw, re.M))
        missing = used - internal - provided - {'if', 'case', 'for', 'while', 'module'}
        if missing:
            raise ValueError('Missing primitive mappings: ' + repr(sorted(missing)))
    shutil.copy2(mapping, run / 'flow/cells_g3sc.v')
    if not (inputs / (top + '.v')).is_file():
        raise ValueError('Compiler did not emit expected top netlist')
    (run / 'design.json').write_text(json.dumps(design, indent=2) + '\n')
    shutil.copy2(VERIFY / design['vectors'], run / 'vectors.json')
    need_delay = int(bool(changes.get('delayed_variable_modules')))
    for tool, script in [('genus', 'genus_flex_ic.tcl'), ('innovus', 'innovus_pnr_new.tcl')]:
        entry = ['set ::env(HLS_UTILIZATION) '+str(a.utilization), 'set ::env(FLX_TOP) {' + top + '}', 'set ::env(FLX_DIR) [file join [pwd] input]',
                 'set ::env(HLS_PURPOSE) {' + a.purpose + '}', 'set ::env(HLS_FEEDBACK_PINS) {' + feedback + '}',
                 'set ::env(HLS_REQUIRE_DELAYS) ' + str(need_delay),
                 'set ::env(HLS_FEEDBACK_POLICY) {' + a.feedback_policy + '}',
                 'set ::env(HLS_PLACEMENT_POLICY) {' + a.placement_policy + '}',
                 'set ::env(HLS_LOAD_POLICY) {' + a.load_policy + '}',
                 'set ::env(HLS_UNUSED_INPUTS) {' + ' '.join(unused) + '}',
                 'if {[catch {source [file join [pwd] flow ' + script + ']} detail]} {',
                 ' puts stderr "HLS_STAGE_FAILED: $detail"', ' exit 1', '}',
                 'puts "HLS_STAGE_COMPLETED_FOR_REQUESTED_PURPOSE"', 'exit 0']
        (run / (tool + '-entry.tcl')).write_text('\n'.join(entry) + '\n')
    files = [x for x in sorted(run.rglob('*')) if x.is_file()]
    config = {'status': 'PREPARED_NOT_VERIFIED', 'circuit': a.circuit, 'backend': a.backend, 'top': top,
              'purpose': a.purpose, 'initial_utilization':a.utilization, 'compile_commands': commands, 'source_sha256': sha(source), 'preparer_sha256': sha(Path(__file__)),
              'optional_espresso_available': shutil.which('espresso') is not None,
              'feedback_policy': a.feedback_policy,
              'source_override': str(source) if a.flaxc_source or a.balsa_source else None,
              'flaxc_eval_style': a.flaxc_eval_style if a.backend=='flaxc' else None,
              'placement_policy': a.placement_policy,
              'load_policy': a.load_policy,
              'target_changes': changes, 'source_proven_unused_wrapper_inputs': unused,
              'instance_specific_repair_lists': [],
              'hashes': {str(x.relative_to(run)): sha(x) for x in files}}
    (run / 'configuration.json').write_text(json.dumps(config, indent=2) + '\n')
    print(run)


if __name__ == '__main__':
    main()
