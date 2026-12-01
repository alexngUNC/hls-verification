#!/usr/bin/env python3
"""Diagnostic Genus replay: count feedback buffers around cleanup and reports.

Creates a fresh, explicitly diagnostic run; never changes the production flow,
compiler sources, or accepted evidence. No APR or correctness claim is made.
"""
import argparse
import fcntl
import json
import os
from pathlib import Path
import subprocess
import sys

from execution import assert_no_native_job, execute, lock_directory, sha

HERE = Path(__file__).resolve().parent

PROBE = r'''
proc hls_feedback_probe {phase} {
    global OUT
    set instances [get_db insts]
    set loops 0
    foreach instance $instances {
        if {[string match *cdn_loop_breaker* [get_db $instance .name]]} {
            incr loops
        }
    }
    set stream [open $OUT/feedback-probe.tsv a]
    puts $stream "$phase\t[llength $instances]\t$loops"
    close $stream
    puts "HLS_FEEDBACK_PROBE $phase total=[llength $instances] loop_named=$loops"
}
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('circuit')
    parser.add_argument('backend', choices=['flaxc', 'balsa-dual-rail', 'balsa-bundled-data'])
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--explicit-cuts', action='store_true',
                        help='Experiment with explicit timing cuts instead of physical loop breakers')
    args = parser.parse_args()
    run = args.run.resolve()
    if run.exists():
        parser.error('Choose a new diagnostic directory; existing evidence is immutable')
    locks = lock_directory()
    with (locks / 'pipeline.lock').open('a+') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error('Another shared pipeline is active')
        assert_no_native_job(locks / 'native-job.json')
        command = [sys.executable, str(HERE / 'prepare.py'), args.circuit, args.backend,
                   '--run', str(run), '--purpose', 'metrics', '--utilization', '.5']
        if args.backend == 'flaxc':
            command += ['--flaxc', os.environ['FLAXC']]
        else:
            command += ['--balsa-repo', os.environ['BALSA_REPO']]
        subprocess.run(command, check=True)
        subprocess.run([sys.executable, str(HERE / 'verify.py'), str(run),
                        '--stage', 'abstract', '--cpu', str(min(os.sched_getaffinity(0)))],
                       check=True)
        (run / 'DIAGNOSTIC-ONLY.txt').write_text(
            'Instrumented synthesis experiment, not a qualified pipeline result.\n'
            'configuration.json describes preparation; flow hashes change below.\n'
            'Do not resume this directory through the production pipeline.\n')
        script = run / 'flow/genus_flex_ic.tcl'
        original_hash = sha(script)
        original = script.read_text()
        changes = [
            ('syn_opt\n', 'syn_opt\n' + PROBE + '\nhls_feedback_probe before_cleanup\n'),
            ('catch { remove_cdn_loop_breaker }',
             ('source [file join $FLX_FLOW_DIR feedback_handoff.tcl]\nhls_stabilize_feedback'
              if args.explicit_cuts else 'remove_cdn_loop_breaker') +
             '\nhls_feedback_probe after_cleanup'),
            ('report_timing -nworst 10 > $OUT/${TOP}_syn_timing.rpt',
             'report_timing -nworst 10 > $OUT/${TOP}_syn_timing.rpt\n'
             'hls_feedback_probe after_report_timing'),
            ('# ---------------- handoff to Innovus ----------------',
             'hls_feedback_probe after_all_reports\n'
             'write_hdl > $OUT/${TOP}_diagnostic_before_second_cleanup.v\n'
             'hls_feedback_probe after_first_export\n'
             'remove_cdn_loop_breaker\n'
             'hls_feedback_probe after_second_cleanup\n'
             '# ---------------- handoff to Innovus ----------------'),
            ('write_sdc                  > $OUT/${TOP}_syn.sdc',
             'hls_feedback_probe after_second_export\n'
             'write_sdc                  > $OUT/${TOP}_syn.sdc\n'
             'hls_feedback_probe after_sdc_export'),
            ('write_sdf -timescale ns    > $OUT/${TOP}_syn.sdf',
             'write_sdf -timescale ns    > $OUT/${TOP}_syn.sdf\n'
             'hls_feedback_probe after_sdf_export'),
        ]
        for old, new in changes:
            if original.count(old) != 1:
                raise ValueError('Probe anchor is not unique: ' + old)
            original = original.replace(old, new)
        script.write_text(original)
        (run / 'probe-provenance.json').write_text(json.dumps({
            'scope': 'DIAGNOSTIC_ONLY_NOT_FUNCTIONALLY_VERIFIED',
            'original_script_sha256': original_hash,
            'instrumented_script_sha256': sha(script),
            'probe_script_sha256': sha(Path(__file__)),
            'configuration_sha256': sha(run / 'configuration.json'),
            'cpus': 1,
            'explicit_feedback_cuts': args.explicit_cuts,
        }, indent=2) + '\n')
        os.environ['FLX_CPUS'] = '1'
        result = execute(['genus', '-batch', '-files', 'genus-entry.tcl'], run,
                         run / 'probe-console.log', [min(os.sched_getaffinity(0))],
                         300, max_file_bytes=None, physical_lease=locks / 'native-job.json')
        if result['exit_code']:
            raise SystemExit(result['exit_code'])
        print((run / 'out/feedback-probe.tsv').read_text(), end='')
        print('Diagnostic only: no functional or physical improvement claim.')


if __name__ == '__main__':
    main()
