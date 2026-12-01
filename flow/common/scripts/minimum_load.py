#!/usr/bin/env python3
"""Plan real loads from a physical pin graph and explicit corner libraries.

No instance allowlists, saved repairs, wire capacitance guesses, or nominal
average pin capacitances are used. This is a conservative pre-route rule;
post-route electrical checks and functional replay are still required.
"""
import argparse
import csv
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path


def groups(text, kind):
    for match in re.finditer(r'\b' + kind + r'\s*\(([^)]*)\)\s*\{', text):
        depth, end = 1, match.end()
        quoted = False
        escaped = False
        while depth and end < len(text):
            char = text[end]
            if char == '"' and not escaped:
                quoted = not quoted
            if not quoted:
                depth += (char == '{') - (char == '}')
            escaped = char == '\\' and not escaped
            end += 1
        if depth:
            raise ValueError('Unterminated Liberty group: ' + match[1])
        yield match[1].strip(' "'), text[match.end():end-1]


def libraries(paths):
    corners = []
    for path in paths:
        text = path.read_text()
        if not re.search(r'time_unit\s*:\s*"1ns"', text):
            raise ValueError('Expected ns library: ' + str(path))
        if not re.search(r'capacitive_load_unit\s*\(\s*1\s*,\s*pf\s*\)', text):
            raise ValueError('Expected pF library: ' + str(path))
        pins, areas = {}, {}
        for cell, body in groups(text, 'cell'):
            area = re.search(r'\barea\s*:\s*([\d.eE+-]+)', body)
            if area:
                areas[cell] = float(area[1])
            for pin, content in groups(body, 'pin'):
                direction = re.search(r'\bdirection\s*:\s*(\w+)', content)
                if not direction or direction[1] not in ('input', 'output'):
                    continue
                record = {'direction': direction[1]}
                if direction[1] == 'input':
                    ranges = [re.search(edge + r'_capacitance_range\s*\(([^)]+)\)', content)
                              for edge in ('rise', 'fall')]
                    if not all(ranges):
                        raise ValueError('Missing input capacitance range: ' + cell + '/' + pin)
                    record['floor'] = min(float(n) for r in ranges for n in r[1].split(','))
                    record['ceiling'] = max(float(n) for r in ranges for n in r[1].split(','))
                else:
                    constant = re.search(r'\bfunction\s*:\s*"([01])"', content)
                    for kind in ('min', 'max'):
                        limit = re.search(r'\b' + kind + r'_capacitance\s*:\s*([\d.eE+-]+)', content)
                        if limit is None and not constant:
                            raise ValueError('Missing output capacitance limit: ' + cell + '/' + pin)
                        record[kind] = float(limit[1]) if limit else (0.0 if kind == 'min' else float('inf'))
                pins[cell, pin] = record
        corners.append((pins, areas))
    return corners


def plan(corners, physical_pins, ports, driver, external_load):
    nets = defaultdict(lambda: {'receivers': [], 'drivers': [], 'external_load': 0.0})
    for row in physical_pins:
        if not row['net']:
            continue
        key = row['cell'], row['pin']
        records = [pins[key] for pins, _ in corners]  # unknown cell/pin fails closed
        if len({r['direction'] for r in records}) != 1:
            raise ValueError('Corner pin directions differ: ' + str(key))
        nets[row['net']]['receivers' if records[0]['direction'] == 'input' else 'drivers'].append(key)
    for row in ports:
        net = nets[row['net']]
        if row['is_input'] == '1':
            net['drivers'].append((driver, 'Y'))
        if row['is_output'] == '1':
            net['external_load'] += external_load
    candidates = sorted(key for key, pin in corners[0][0].items()
                        if key[0].startswith('INV_') and pin['direction'] == 'input')
    changes, skipped = [], []
    for name, net in sorted(nets.items()):
        if not net['drivers']:
            continue
        if not net['receivers'] and net['external_load'] == 0:
            skipped.append(name)
            continue
        if len(net['drivers']) != 1:
            raise ValueError('Multiple drivers on ' + name)
        source = net['drivers'][0]
        observations = []
        for pins, _ in corners:
            observations.append({
                'minimum_pf': pins[source]['min'], 'maximum_pf': pins[source]['max'],
                'receiver_floor_pf': sum(pins[key]['floor'] for key in net['receivers']) + net['external_load'],
                'receiver_ceiling_pf': sum(pins[key]['ceiling'] for key in net['receivers']) + net['external_load'],
            })
        if all(o['receiver_floor_pf'] + 1e-12 >= o['minimum_pf'] for o in observations):
            continue
        choices = []
        for key in candidates:
            if all(o['receiver_floor_pf'] + pins[key]['floor'] + 1e-12 >= o['minimum_pf']
                   and o['receiver_ceiling_pf'] + pins[key]['ceiling'] <= o['maximum_pf'] + 1e-12
                   for (pins, _), o in zip(corners, observations)):
                # Minimize worst-corner input capacitance, then area/name.
                choices.append((max(pins[key]['ceiling'] for pins, _ in corners),
                                max(areas[key[0]] for _, areas in corners), key))
        if not choices:
            raise ValueError('No single load satisfies all corner capacitance bounds: ' + name)
        ceiling, area, (cell, pin) = min(choices)
        changes.append({'instance': 'FLX_MINLOAD_%06d' % len(changes), 'net': name,
                        'cell': cell, 'pin': pin, 'area_um2': area,
                        'added_ceiling_pf': ceiling, 'corners_before': observations})
    return {'status': 'PLAN_ONLY_NOT_TIMING_QUALIFIED', 'loads': changes,
            'unloaded_nets_skipped': skipped, 'wire_capacitance_assumed_pf': 0,
            'policy': 'One smallest-capacitance feasible real inverter input per underloaded net; all supplied corners; max-cap bound enforced; slew not predicted'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--library', action='append', type=Path, required=True)
    p.add_argument('--pins', type=Path, required=True)
    p.add_argument('--ports', type=Path, required=True)
    p.add_argument('--driver', required=True)
    p.add_argument('--output-load-pf', type=float, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--instance-prefix', default='FLX_MINLOAD_')
    a = p.parse_args()
    if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', a.instance_prefix):
        p.error('Invalid load instance prefix')
    def rows(path):
        with path.open() as f:
            return list(csv.DictReader(f, delimiter='\t'))
    corners = libraries(a.library)
    result = plan(corners, rows(a.pins), rows(a.ports), a.driver, a.output_load_pf)
    for index, load in enumerate(result['loads']):
        load['instance'] = a.instance_prefix + '%06d' % index
    result['hashes'] = {str(path.resolve()): hashlib.sha256(path.read_bytes()).hexdigest()
                        for path in a.library + [a.pins, a.ports, Path(__file__)]}
    a.output.write_text(json.dumps(result, indent=2) + '\n')
    with a.output.with_suffix('.tsv').open('w') as f:
        w = csv.DictWriter(f, fieldnames=['instance', 'cell', 'pin', 'net'], delimiter='\t', extrasaction='ignore')
        w.writeheader()
        w.writerows(result['loads'])
    with a.output.with_name('output-pins.tcl').open('w') as f:
        f.write('set flx_outputs [dict create]\n')
        for (cell, pin), record in sorted(corners[0][0].items()):
            if record['direction'] == 'output':
                if not re.fullmatch(r'\w+', cell) or not re.fullmatch(r'\w+', pin):
                    raise ValueError('Unsupported Tcl library identifier')
                f.write('dict lappend flx_outputs {%s} {%s}\n' % (cell, pin))
    print('FLX_MINLOAD_PLANNED', len(result['loads']))


if __name__ == '__main__':
    main()
