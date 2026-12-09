#!/usr/bin/env python3
"""Trace saved IIR activity VCDs. Read-only; never invoke an EDA tool."""
import argparse
from bisect import bisect_right
from collections import defaultdict
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import statistics

from response_times import events as checked_events

GOOD = 'VERIFIED_COMPARISON_WITH_CLAMPING_ASSUMPTION'
LABEL = 'route-typical-activity-source-copy-v1'
MODES = ['clear', 'load', 'update', 'hold']
PHASES = ['command_receive', 'branch_selection', 'branch_work', 'finish_to_output']


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class VCD:
    """Scalar/binary VCD with aliases, explicit time units and integer-ps queries."""
    def __init__(self, path):
        self.refs = {}
        self.series = defaultdict(list)
        scopes = []
        timescale = []
        collecting = False
        with path.open() as stream:
            for line in stream:
                fields = line.split()
                if not fields:
                    continue
                if fields[0] == '$timescale':
                    collecting = True
                if collecting:
                    timescale.extend(fields)
                    if '$end' in fields:
                        collecting = False
                if fields[0] == '$scope':
                    scopes.append(fields[2])
                elif fields[0] == '$upscope':
                    scopes.pop()
                elif fields[0] == '$var':
                    name = '.'.join(scopes) + '.' + fields[4] + ''.join(fields[5:-1])
                    if name in self.refs:
                        raise ValueError('Duplicate VCD reference: ' + name)
                    self.refs[name] = (int(fields[2]), fields[3])
                elif fields[0] == '$enddefinitions':
                    break
            match = re.fullmatch(r'\$timescale\s+(\d+)\s*(ps|ns)\s+\$end', ' '.join(timescale))
            if not match:
                raise ValueError('Unsupported VCD timescale')
            factor = int(match[1]) * (1000 if match[2] == 'ns' else 1)
            time = 0
            for line in stream:
                line = line.strip()
                if not line:
                    continue
                if line[0] == '#':
                    new_time = int(line[1:]) * factor
                    if new_time < time:
                        raise ValueError('Nonmonotonic VCD time')
                    time = new_time
                elif line[0].lower() in '01xz':
                    self._append(line[1:], time, line[0].lower())
                elif line[0].lower() == 'b':
                    value, code = line[1:].split()
                    self._append(code, time, value.lower())
        self.times = {code: [t for t, _ in values] for code, values in self.series.items()}
        self.first_time = min(values[0][0] for values in self.series.values())

    def _append(self, code, time, value):
        values = self.series[code]
        if not values or values[-1][1] != value:
            values.append((time, value))

    def at(self, name, time):
        width, code = self.refs[name]
        index = bisect_right(self.times[code], time) - 1
        if index < 0:
            raise ValueError('No captured value: ' + name)
        return self.series[code][index][1].rjust(width, '0')

    def edge(self, name, level, start, end):
        width, code = self.refs[name]
        if width != 1:
            raise ValueError('Expected scalar milestone')
        values = [t for i, (t, value) in enumerate(self.series[code])
                  if start < t <= end and value == level and i > 0
                  and self.series[code][i - 1][1] == ('0' if level == '1' else '1')]
        if len(values) != 1:
            raise ValueError(f'Expected one edge: {name}, {level}, {values}')
        return values[0]

    def word_events(self, zero, one, width):
        names = [f'{rail}[{bit}]' for rail in [zero, one] for bit in range(width)]
        if any(self.refs[name][0] != 1 for name in names):
            raise ValueError('Expected bitwise VCD declarations')
        times = sorted({t for name in names for t in self.times[self.refs[name][1]]})
        result = []
        for time in times:
            value = 0
            valid = True
            for bit in range(width):
                pair = self.at(f'{zero}[{bit}]', time), self.at(f'{one}[{bit}]', time)
                if pair == ('1', '1') or any(v not in ['0', '1'] for v in pair):
                    raise ValueError('Illegal/unknown boundary rails')
                valid &= pair != ('0', '0')
                value |= (pair[1] == '1') << bit
            item = value if valid else None
            if not result or result[-1][1] != item:
                result.append((time, item))
        return result


def word_arrival(series, start, end, expected):
    values = [(t, v) for t, v in series if start < t <= end and v is not None]
    if len(values) != 1 or values[0][1] != expected:
        raise ValueError('Boundary word does not match checked transaction')
    return values[0][0]


def ps(value_ns):
    return int(Decimal(str(value_ns)) * 1000)


def binding(run, evidence, path):
    suffix = str(path.relative_to(run))
    matches = [value for name, value in evidence['hashes'].items() if name.endswith('/' + suffix)]
    if matches != [sha(path)]:
        raise ValueError('Saved replay input identity changed: ' + suffix)


def milestones(backend, mode):
    if backend == 'flaxc':
        p = 'tb.dut.raw.i_p.'
        return {
            'receive_active': p + 'n88', 'command_ack': 'tb.dut.raw.C_a',
            'condition_start': p + 'n154', 'selector_ack': p + 'n195',
            'branch_start': p + ['n203', 'n220', 'n269', 'n533'][mode],
            'last_write_ack': p + ['n219', 'n268', 'n532', 'n533'][mode],
            'branch_merge_ack': p + 'n537', 'send_start': p + 'n538',
            'sum_start': p + 'n271', 'sum_ack': p + 'n478', 'update_start': p + 'n479',
        }
    p = 'tb.dut.raw.raw.'
    return {
        'receive_active': 'tb.dut.raw.C_0r', 'command_ack': p + 'c25_a',
        'condition_start': p + 'c23_r',
        'branch_start': p + ['c6_r', 'c9_r', 'c20_r', 'I8.int0_0n[3]'][mode],
        'last_write_ack': p + ['c6_a', 'c8_a', 'c11_a', 'I8.int0_0n[3]'][mode],
        'branch_merge_ack': p + 'I8.inp_0a', 'send_start': p + 'c5_r',
        'sum_start': p + 'c19_r', 'sum_ack': p + 'c18_a', 'update_start': p + 'c12_r',
    }


def trace_run(row, run):
    work = run / 'verification' / LABEL
    evidence = json.loads((work / 'evidence.json').read_text())
    power = json.loads((run / 'power-source-copy-v1/evidence.json').read_text())
    config = json.loads((run / 'configuration.json').read_text())
    if sha(run / 'configuration.json') != row['hashes']['configuration']:
        raise ValueError('Qualified configuration changed')
    if sha(run / 'power-source-copy-v1/evidence.json') != row['hashes']['power']:
        raise ValueError('Qualified power evidence changed')
    if sha(work / 'evidence.json') != power['activity_evidence_sha256']:
        raise ValueError('Activity certificate is not bound to selected power result')
    if evidence['status'] != 'PASS' or evidence['actual'] != evidence['expected'] or evidence['diagnostic_only']:
        raise ValueError('Not a complete passing saved replay')
    if not evidence['sdf_enabled'] or evidence['corner'] != 'typical' or evidence['stage'] != 'route':
        raise ValueError('Not routed typical evidence')
    if evidence['path_annotation_percent'] != 100 or evidence['timing_violations']:
        raise ValueError('Saved timing replay failed')
    if sha(work / 'activity.vcd') != evidence['activity_sha256']:
        raise ValueError('Activity waveform identity changed')
    if sha(work / 'vectors.hex') != row['hashes']['activity_vectors']:
        raise ValueError('Not selected activity fixture')
    netlist = run / 'out' / (config['top'] + '_gen3_pnr.v')
    source = run / 'input' / ('AverageTop.v' if row['backend'] == 'flaxc' else 'BalsaAverage.v')
    for path in [netlist, run / 'out/corners/typical.sdf', work / 'bench.sv', work / 'adapter.sv',
                 work / 'vectors.hex', work / 'activity-source.json', run / 'vectors.json']:
        binding(run, evidence, path)
    if sha(netlist) != row['netlist_sha256']:
        raise ValueError('Not selected routed netlist')
    fixture = json.loads((work / 'activity-source.json').read_text())
    saved_events = checked_events(work / 'console.log', evidence['expected'])
    if len(fixture) != len(saved_events):
        raise ValueError('Activity fixture/log size differs')
    vcd = VCD(work / 'activity.vcd')
    balsa = row['backend'] != 'flaxc'
    input_words = vcd.word_events('tb.dut.raw.' + ('C_0a0d' if balsa else 'C_f'),
                                 'tb.dut.raw.' + ('C_0a1d' if balsa else 'C_t'), 10)
    output_words = vcd.word_events('tb.dut.raw.' + ('Y_0r0d' if balsa else 'Y_f'),
                                  'tb.dut.raw.' + ('Y_0r1d' if balsa else 'Y_t'), 8)
    result = []
    state = 0
    warmup = evidence['activity_warmup_transactions']
    for index, (vector, event) in enumerate(zip(fixture, saved_events)):
        command = vector['command']
        mode, sample = command >> 8, command & 255
        state = [0, sample, (state + sample) // 2, state][mode]
        if vector['expected'] != state or vector['expected'] != evidence['expected'][index]:
            raise ValueError('Independent IIR oracle disagrees')
        if index < warmup:
            continue
        _, start_ns, valid_ns, end_ns = event
        start, valid, end = map(ps, [start_ns, valid_ns, end_ns])
        if start < vcd.first_time:
            raise ValueError('Transaction predates waveform capture')
        signals = milestones(row['backend'], mode)
        active = {k: v for k, v in signals.items()
                  if mode == 2 or k not in ['sum_start', 'sum_ack', 'update_start']}
        times = {name: vcd.edge(signal, '1', start, valid) for name, signal in active.items()}
        times['input_valid'] = word_arrival(input_words, start, valid, command)
        if word_arrival(output_words, start, valid, vector['expected']) != valid:
            raise ValueError('VCD output-valid time differs from EVENT log')
        times.update(start=start, output_valid=valid)
        times['command_ack_fall'] = vcd.edge(signals['command_ack'], '0', times['command_ack'], end)
        times['branch_merge_ack_fall'] = vcd.edge(signals['branch_merge_ack'], '0', times['branch_merge_ack'], end)
        if not balsa:
            times['selector_ack_fall'] = vcd.edge(signals['selector_ack'], '0', times['selector_ack'], valid)
            if not (times['command_ack_fall'] < times['condition_start'] and
                    times['selector_ack_fall'] < times['branch_start']):
                raise ValueError('FlaxC sequential full-handshake ordering differs')
        ordered = [start, times['input_valid'], times['command_ack'], times['condition_start'],
                   times['branch_start'], times['last_write_ack'], times['branch_merge_ack'],
                   times['send_start'], valid]
        if ordered != sorted(ordered):
            raise ValueError('Milestones do not form the expected dependent path')
        points = [start, times['command_ack'], times['branch_start'], times['last_write_ack'], valid]
        phases = {name: (points[i + 1] - points[i]) / 1e6 for i, name in enumerate(PHASES)}
        response = (valid - start) / 1e6
        if abs(sum(phases.values()) - response) > 1e-9:
            raise ValueError('Phase budget does not close')
        result.append({'backend': row['backend'], 'profile': row['profile'], 'transaction': index + 1,
                       'mode': MODES[mode], 'command': command, 'expected': state,
                       'start_ns': start_ns, 'valid_ns': valid_ns, 'response_us': response,
                       'milestones_us': {k: (t - start) / 1e6 for k, t in times.items()},
                       'phases_us': phases, 'signals': active,
                       'condition_before_command_ack_fall': times['condition_start'] < times['command_ack_fall'],
                       'send_before_branch_ack_fall': times['send_start'] < times['branch_merge_ack_fall']})
        if index in [4, 6]:
            stop = max(valid, times['branch_merge_ack_fall']) + 1000000
            traces = []
            for key in ['receive_active', 'command_ack', 'condition_start', 'selector_ack',
                        'branch_start', 'last_write_ack', 'branch_merge_ack', 'send_start']:
                if key not in active:
                    continue
                name = active[key]
                _, code = vcd.refs[name]
                samples = [(start, vcd.at(name, start))] + [
                    (t, v) for t, v in vcd.series[code] if start < t <= stop]
                if any(value not in ['0', '1'] for _, value in samples):
                    raise ValueError('Unknown traced control signal')
                traces.append({'label': key, 'signal': name,
                               'samples': [[(t - start) / 1e6, int(value)] for t, value in samples]})
            for key, values in [('input_valid', input_words), ('output_valid', output_words)]:
                at_start = next(v for t, v in reversed(values) if t <= start)
                samples = [(start, at_start)] + [(t, v) for t, v in values if start < t <= stop]
                traces.append({'label': key, 'signal': 'all boundary bits valid',
                               'samples': [[(t - start) / 1e6, int(value is not None)] for t, value in samples]})
            result[-1]['waveform'] = {'end_us': (stop - start) / 1e6, 'traces': traces}
    if len(result) != 64:
        raise ValueError('Expected 64 measured transactions')
    for mode in MODES:
        if sum(r['mode'] == mode for r in result) != 16:
            raise ValueError('Expected balanced command coverage')
    full_fixture = json.loads((run / 'vectors.json').read_text())
    full_work = run / 'verification/route-typical'
    full_evidence = json.loads((full_work / 'evidence.json').read_text())
    if (full_evidence['status'] != 'PASS' or full_evidence['actual'] != full_evidence['expected']
            or full_evidence['path_annotation_percent'] != 100 or full_evidence['timing_violations']):
        raise ValueError('Full-fixture certificate failed')
    for path in [netlist, run / 'out/corners/typical.sdf', full_work / 'bench.sv',
                 full_work / 'adapter.sv', full_work / 'vectors.hex']:
        binding(run, full_evidence, path)
    if sha(full_work / 'vectors.hex') != row['hashes']['full_vectors']:
        raise ValueError('Full fixture identity differs')
    full_events = checked_events(run / 'verification/route-typical/console.log',
                                 [v['expected'] for v in full_fixture])
    full_summary = {}
    for mode, label in enumerate(MODES):
        values = [(ev[2] - ev[1]) / 1000 for ev, vector in zip(full_events, full_fixture)
                  if vector['command'] >> 8 == mode]
        full_summary[label] = {'count': len(values), 'median_response_us': statistics.median(values)}
    artifacts = {'configuration': run / 'configuration.json', 'power_evidence': run / 'power-source-copy-v1/evidence.json',
                 'activity_evidence': work / 'evidence.json', 'waveform': work / 'activity.vcd',
                 'activity_log': work / 'console.log', 'generated_structure': source, 'routed_netlist': netlist,
                 'sdf': run / 'out/corners/typical.sdf', 'bench': work / 'bench.sv', 'adapter': work / 'adapter.sv',
                 'activity_fixture': work / 'activity-source.json', 'full_log': full_work / 'console.log',
                 'full_evidence': full_work / 'evidence.json', 'full_fixture': run / 'vectors.json'}
    provenance = {'backend': row['backend'], 'profile': row['profile'], 'run_relative': row['run_relative'],
                  'activity_label': LABEL, 'warmup': warmup, 'measured': len(result),
                  'clamp_warning_messages': evidence['clamp_warning_messages'],
                  'files': {k: {'file': str(p.relative_to(run)), 'sha256': sha(p)} for k, p in artifacts.items()}}
    return result, provenance, full_summary


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('comparison', type=Path)
    p.add_argument('--artifact-root', type=Path, action='append', required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        p.error('Choose a fresh output directory')
    selected = json.loads(a.comparison.read_text())
    rows = []; provenance = []; full = {}
    for backend in ['balsa-dual-rail', 'flaxc']:
        candidates = [r for r in selected['rows'] if r['design'] == 'iir8' and r['backend'] == backend]
        if len(candidates) != 1 or candidates[0]['status'] != GOOD:
            raise ValueError('Missing qualified selected IIR row')
        row = candidates[0]
        if row['profile'] != ('direct-fields' if backend == 'flaxc' else 'preset'):
            raise ValueError('Unexpected IIR source profile')
        roots = [root / row['run_relative'] for root in a.artifact_root
                 if (root / row['run_relative'] / 'configuration.json').is_file()]
        if len(roots) != 1:
            raise ValueError('Missing or ambiguous saved run')
        traced, evidence, summary = trace_run(row, roots[0])
        rows.extend(traced); provenance.append(evidence); full[backend] = summary
    by = {(r['backend'], r['transaction']): r for r in rows}
    for i in range(5, 69):
        lhs, rhs = by['balsa-dual-rail', i], by['flaxc', i]
        if (lhs['command'], lhs['expected']) != (rhs['command'], rhs['expected']):
            raise ValueError('Unpaired workload')
    summaries = []
    for backend in ['balsa-dual-rail', 'flaxc']:
        for mode in MODES:
            group = [r for r in rows if r['backend'] == backend and r['mode'] == mode]
            summaries.append({'backend': backend, 'mode': mode, 'count': len(group),
                              'mean_response_us': statistics.mean(r['response_us'] for r in group),
                              'median_response_us': statistics.median(r['response_us'] for r in group),
                              **{name + '_mean_us': statistics.mean(r['phases_us'][name] for r in group)
                                 for name in PHASES}})
    data = {'scope': 'Read-only saved typical routed IIR activity-waveform trace, 64 matched operations after four warmups. Not a full-fixture critical-path or counterfactual compiler experiment; clamped SDF accepted.',
            'producer_sha256': sha(Path(__file__)), 'comparison_sha256': sha(a.comparison),
            'time_units': 'us relative to transaction start', 'rows': rows, 'summary': summaries,
            'full_fixture_by_mode': full, 'provenance': provenance}
    a.output.mkdir(parents=True)
    (a.output / 'comparison-input.json').write_bytes(a.comparison.read_bytes())
    (a.output / 'results.json').write_text(json.dumps(data, indent=2) + '\n')
    with (a.output / 'summary.csv').open('w') as f:
        writer = csv.DictWriter(f, list(summaries[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(summaries)
    print('Traced', len(rows), 'checked transactions from existing VCDs')


if __name__ == '__main__':
    main()
