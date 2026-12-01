#!/usr/bin/env python3
"""Authorize removal of manifest-owned dummy loads, never functional logic."""
import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from minimum_load import libraries


def removable(manifest, physical_pins, ports, corners, prefixes=('FLX_MINLOAD_import_',)):
    if not prefixes or any(not p.startswith('FLX_MINLOAD_') for p in prefixes):
        raise ValueError('Invalid owned-load namespace')
    by_instance, by_net = defaultdict(list), defaultdict(list)
    for row in physical_pins:
        by_instance[row['instance']].append(row)
        if row['net']:
            by_net[row['net']].append(row)
    planned = {r['instance']: r for r in manifest}
    if len(planned) != len(manifest):
        raise ValueError('Duplicate owned load in manifest')
    owned = {n for n in by_instance if n.startswith('FLX_MINLOAD_')}
    if owned != set(planned):
        raise ValueError('Owned load set differs from import manifest')
    primary = {r['net'] for r in ports if r['net']}
    for name, load in planned.items():
        if not any(name.startswith(p) for p in prefixes) or not load['cell'].startswith('INV_'):
            raise ValueError('Not an import-owned inverter: '+name)
        rows = by_instance[name]
        if {r['cell'] for r in rows} != {load['cell']}:
            raise ValueError('Owned cell type changed: '+name)
        expected = None
        for pins, _ in corners:
            directions = {pin: rec['direction'] for (cell, pin), rec in pins.items() if cell == load['cell']}
            if expected is not None and expected != directions:
                raise ValueError('Corner pin directions differ: '+name)
            expected = directions
        if not expected or list(expected.values()).count('input') != 1 or list(expected.values()).count('output') != 1:
            raise ValueError('Expected a single-input single-output load: '+name)
        actual = {r['pin']: r for r in rows}
        if len(actual) != len(rows) or set(actual) != set(expected) or expected.get(load['pin']) != 'input':
            raise ValueError('Owned pin graph differs from cell: '+name)
        if not actual[load['pin']]['net']:
            raise ValueError('Owned load input disconnected: '+name)
        for pin, direction in expected.items():
            if direction != 'output':
                continue
            net = actual[pin]['net']
            if net and (net in primary or len(by_net[net]) != 1):
                raise ValueError('Owned load output has a consumer/port: '+name)
    return [planned[name] for name in sorted(planned)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('manifest', 'pins', 'ports', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--library', action='append', type=Path, required=True)
    a = p.parse_args()
    def rows(path):
        with path.open() as f:
            return list(csv.DictReader(f, delimiter='\t'))
    loads = removable(rows(a.manifest), rows(a.pins), rows(a.ports), libraries(a.library))
    with a.output.with_suffix('.tsv').open('w') as f:
        w = csv.DictWriter(f, fieldnames=['instance', 'cell', 'pin', 'net'], delimiter='\t')
        w.writeheader(); w.writerows(loads)
    files = [a.manifest, a.pins, a.ports, a.output.with_suffix('.tsv'), Path(__file__)] + a.library
    a.output.write_text(json.dumps({'status': 'VALIDATED_REMOVAL_PLAN_NOT_PHYSICAL_PASS',
        'count': len(loads), 'hashes': {str(p.resolve()): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}, indent=2)+'\n')
    print('HLS_LOAD_REMOVAL_VALIDATED', len(loads))


if __name__ == '__main__':
    main()
